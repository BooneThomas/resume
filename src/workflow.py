"""Local review, version binding and promotion. No Git writes or network."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import re
from uuid import uuid4

from . import fonts
from .diff import changes, describe, formatting
from .model import require, source, visit, reading
from .pdf import build_pdf
from .site import prepare, select

SOURCE = Path("content/cv.yaml")
CONFIG = Path("content/public.yaml")
START = Path("review/start")
BASE = Path("review/approved")
CURRENT = Path("build/current")
ISSUES = Path("review/issues.json")
AUDIT = Path("review/import.json")
REVISION = Path("review/revision.json")
FILES = ["cv.py", "requirements.lock", "schema/cv.schema.json",
         "template/main.tex", "template/style.tex", "template/style.css"]
FILES += [(fonts.ROOT / name).as_posix() for name in fonts.PINS]


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def read(path):
    require(path.is_file(), f"{path} ontbreekt")
    return json.loads(path.read_bytes())


def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + uuid4().hex)
    tmp.write_bytes(raw)
    tmp.replace(path)


def hashes(files):
    return {str(p.as_posix()): digest(p.read_bytes()) for p in files if p.is_file()}


def inputs():
    files = [Path(p) for p in FILES] + sorted(Path("src").glob("*.py"))
    return hashes(files + [SOURCE, CONFIG, ISSUES, AUDIT, REVISION, AUDIT.with_suffix(".md"),
                           Path("review/import.yaml")])


def issues():
    rows = read(ISSUES) if ISSUES.exists() else []
    require(isinstance(rows, list), "Ongeldige lijst met importpunten")
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get("blocking"), bool)
                and all(isinstance(row.get(k), str) for k in ("id", "description", "location", "resolution")),
                "Ongeldig importpunt")
    return [r for r in rows if not r["resolution"].strip()]


def validate_revision(imported, doc, policy, selected):
    """Check a requested pre-approval revision against the immutable import."""
    def ids(tree):
        return {node["id"] for _, node in visit(tree) if "id" in node}

    archived = policy.get("archived")
    require(isinstance(archived, dict) and all(isinstance(v, str) and v.strip()
            for v in archived.values()), "Ontbrekende motivatie voor archief-ID’s")
    require(ids(imported) - ids(doc) == set(archived),
            "Onbedoeld tekstverlies of herstelde archiefinhoud")
    require("contact_heading" not in doc["person"] and len(doc["person"].get("intro", [])) == 1,
            "Onverwachte contactkop of titelregels")
    structure = [[s["kind"], s["heading"]] for s in doc["sections"] if "heading" in s]
    require(len(structure) == len(doc["sections"]) and structure == policy.get("structure"),
            "Sectievolgorde of koppen wijken af")
    contacts = doc["person"]["contacts"]
    require(digest(encode(contacts)) == policy.get("contacts")
            and [c["id"] for c in selected["person"]["contacts"]] == policy.get("public")
            and not any(url.startswith("tel:") for _, urls in reading(doc) for url in urls),
            "Contactgegevens of publieke selectie wijken af")
    if not BASE.exists():
        require(digest(encode(list(changes(imported, doc)))) == policy.get("delta"),
                "Onverwacht verschil met de aangevraagde importwijzigingen")


def audit():
    require(not any(r["blocking"] for r in issues()), "Blokkerend importpunt in review/issues.json")
    previous = read(BASE / "report.json")["inputs"] if BASE.exists() else {}
    revised = REVISION.exists() or REVISION.as_posix() in previous
    if (revised or AUDIT.exists() or any(Path().glob("CV*.md"))
            or Path("review/import.yaml").exists() or AUDIT.as_posix() in previous):
        record = read(AUDIT)
        require(ISSUES.exists() and record.get("complete") is True
                and all(digest(Path(p).read_bytes()) == record["hashes"][p]
                        for p in ("review/import.md", "review/import.yaml", record["original"])),
                "Importcontrole ontbreekt of is gewijzigd")
        if revised:
            doc = source()
            validate_revision(source(Path("review/import.yaml")), doc, read(REVISION), select(doc, CONFIG))
        elif not BASE.exists():
            require(SOURCE.read_bytes() == Path("review/import.yaml").read_bytes(),
                    "Bevestig de letterlijke import eerst apart")


def index(folder):
    files = [folder / "cv.pdf", folder / "cv.yaml", folder / "public.yaml"]
    files += list((folder / "public").rglob("*"))
    return {p.relative_to(folder).as_posix(): digest(p.read_bytes()) for p in files if p.is_file()}


def begin():
    if START.exists():
        diff(START, show_values=False)
        raise ValueError("Bewerking actief. Hervat of gebruik end")
    state = inputs()
    START.mkdir(parents=True)
    for path in (SOURCE, CONFIG):
        if path.exists():
            shutil.copyfile(path, START / path.name)
    doc = source() if SOURCE.exists() else {}
    ids = {obj["id"]: path for path, obj in visit(doc) if "id" in obj}
    save(START / "index.json", encode({"ids": ids, "units": list(reading(doc)) if doc else []}))
    save(START / "report.json", encode({"inputs": state}))
    require(inputs() == state, "Gelijktijdige wijziging tijdens begin")
    print("Beginsituatie bewaard")


def apply_edit():
    edit = Path("review/edit.yaml")
    before = read(START / "report.json")["inputs"]
    require(edit.exists(), "Bewerk eerst review/edit.yaml")
    raw = edit.read_bytes()
    from .model import parse, validate
    validate(parse(raw))
    require(inputs() == before, "Gelijktijdige wijziging sinds begin. Niets overschreven")
    save(SOURCE, raw)
    archive(edit, "applied")
    diff(START, show_values=False)


def archive(folder, group):
    dest = Path("review") / group / stamp()
    dest.parent.mkdir(parents=True, exist_ok=True)
    folder.rename(dest)
    return dest


def diff(folder, reverse=False, allow=None, show_values=True):
    if not folder.exists() and folder == BASE:
        print("Eerste versie. Nog geen goedgekeurde basis.")
        return
    old = read(folder / "report.json")["inputs"]
    now = inputs()
    left = folder / "cv.yaml"
    right = SOURCE
    if reverse:
        left, right, old, now = right, left, now, old
    a, b = [source(p) if p.exists() else {} for p in (left, right)]
    rows = list(changes(a, b))
    if old.get(SOURCE.as_posix()) != now.get(SOURCE.as_posix()) and left.exists() and right.exists():
        if not rows or formatting(left.read_bytes()) != formatting(right.read_bytes()):
            rows.append(("serialization", "commentaar/opmaak", None, None))
    for key in sorted(set(old) | set(now)):
        if key != SOURCE.as_posix() and old.get(key) != now.get(key):
            rows.append((key, "bestand", old.get(key), now.get(key)))
    describe(rows, show_values)
    if not rows:
        print("Geen verschillen.")
    if allow:
        require(all(re.fullmatch(r"[a-zA-Z0-9_./-]+", x) for x in allow)
                and all(r[0] in allow for r in rows), "Wijziging buiten toegestane paden")


def build(versions, demo=False):
    target = Path("build/demo") if demo else CURRENT
    failed = Path("build/demo.failed" if demo else "build/current.failed")
    save(failed, b"Controle onvolledig\n")
    state = {} if demo else inputs()
    doc = source(Path("examples/demo.yaml") if demo else SOURCE)
    tools = versions()
    missing = [k for k, value in tools.items() if not value]
    require(not missing, "Ontbrekende of afwijkende vereisten: " + ", ".join(missing))
    stage = Path("build") / ("candidate-" + uuid4().hex)
    full = build_pdf(doc, stage, demo)
    report = {"inputs": state, "tools": tools, "full": full}
    if not demo:
        audit()
        shutil.copyfile(SOURCE, stage / "cv.yaml")
        if CONFIG.exists():
            public = select(doc, CONFIG)
            shutil.copyfile(CONFIG, stage / "public.yaml")
            report["public"] = build_pdf(public, stage / "selected")
            prepare(public, stage / "selected", stage / "public")
            print("Publieke contact-ID’s:", [c["id"] for c in public["person"]["contacts"]])
        require(state == inputs(), "Bron of generator gewijzigd tijdens controle")
        if BASE.exists():
            old = read(BASE / "report.json")["full"]["pages"]
            if old != full["pages"]:
                print("Paginatal gewijzigd:", old, "->", full["pages"])
    report["artifacts"] = index(stage)
    report["version"] = digest(encode(report))
    save(stage / "report.json", encode(report))
    if target.exists():
        previous = target.parent / ("previous-" + uuid4().hex)
        target.rename(previous)
        try:
            stage.rename(target)
        except OSError:
            previous.rename(target)
            raise
        if not demo and (previous / "report.json").is_file() and (
                read(previous / "report.json")["version"] != report["version"]):
            archive(previous, "candidates")
        else:
            shutil.rmtree(previous)
    else:
        stage.rename(target)
    failed.unlink()
    print(target / "cv.pdf", full["pages"], "A4 |", report["version"][:12], *full["warnings"])


def verify(folder, code, versions):
    require(re.fullmatch("[a-f0-9]{12}", code or ""), "Verwacht twaalf hextekens")
    report = read(folder / "report.json")
    version = report.pop("version")
    require(version == digest(encode(report)) and version.startswith(code), "Verouderde of ongeldige code")
    report["version"] = version
    for other in [BASE, CURRENT, *Path("review/history").glob("*"), *Path("review/candidates").glob("*")]:
        if (other / "report.json").is_file():
            previous = read(other / "report.json")["version"]
            require(not previous.startswith(code) or previous == version, "Dubbelzinnige versiecode")
    require(not Path("build/current.failed").exists(), "Laatste controle mislukt")
    require(report["inputs"] == inputs() and report["tools"] == versions(), "Bron of omgeving gewijzigd")
    require(report["artifacts"] == index(folder), "Bestanden gewijzigd sinds de controle")
    require(report["inputs"]["content/cv.yaml"] == report["artifacts"]["cv.yaml"], "Afwijkende bronkopie")
    audit()
    if folder == BASE:
        approval = read(BASE / "approval.json")
        require(approval["version"] == version and approval["visual"] is True
                and approval["pdf"] == report["artifacts"]["cv.pdf"], "Akkoord ontbreekt")
    return report


def approve(code, versions, note):
    report = verify(CURRENT, code, versions)
    warnings = report["full"]["warnings"] + report.get("public", {}).get("warnings", [])
    require(not warnings or (note and note.strip()), "Motiveer meerdere pagina’s met --note")
    if BASE.exists() and read(BASE / "report.json")["version"] == report["version"]:
        verify(BASE, code, versions)
        print("Reeds goedgekeurd")
        return
    Path("review").mkdir(exist_ok=True)
    stage = Path("review") / ("pending-" + uuid4().hex)
    for name in [*report["artifacts"], "report.json"]:
        save(stage / name, (CURRENT / name).read_bytes())
    save(stage / "approval.json", encode({"version": report["version"], "visual": True,
         "pdf": report["artifacts"]["cv.pdf"], "time": stamp(), "note": note}))
    require(inputs() == report["inputs"] and index(stage) == report["artifacts"], "Gelijktijdige wijziging")
    old = archive(BASE, "history") if BASE.exists() else None
    try:
        stage.rename(BASE)
    except OSError:
        if old:
            old.rename(BASE)
        raise
    print("Lokaal goedgekeurd", code)


def release(code, versions):
    report = verify(BASE, code, versions)
    pdf = (BASE / "cv.pdf").read_bytes()
    require(digest(pdf) == report["artifacts"]["cv.pdf"], "PDF gewijzigd")
    files = {Path(f"dist/CV-{code}.pdf"): pdf, Path(f"dist/CV-{code}.json"): encode(report)}
    for path, raw in files.items():
        require(not path.exists() or path.read_bytes() == raw, "Bestaande vrijgave verschilt")
    for path, raw in files.items():
        if not path.exists():
            save(path, raw)
    print("Lokale volledige vrijgave", code)


def public_files(code, versions, write):
    report = verify(BASE, code, versions)
    require("public" in report, "Geen goedgekeurde publieke selectie")
    files = {Path(k.removeprefix("public/")): (BASE / k).read_bytes()
             for k in report["artifacts"] if k.startswith("public/")}
    for path, raw in files.items():
        require(digest(raw) == report["artifacts"]["public/" + path.as_posix()], "Publieke kopie gewijzigd")
    extras = [p for p in Path("docs/fonts").rglob("*") if p.is_file() and p not in files]
    require(not extras, "Onverwachte bestanden in docs/fonts. Controleer vóór publicatie.")
    stale = [p for p in Path("docs").glob("page-*.png") if p not in files]
    if write:
        for path, raw in files.items():
            save(path, raw)
        for path in stale:
            require(re.fullmatch(r"page-\d+\.png", path.name), "Onbekende oude preview")
            archive(path, "old-images")
    require(all(p.exists() and p.read_bytes() == b for p, b in files.items())
            and not any(p.exists() for p in stale), "Publieke uitvoer verschilt")
    print("README en docs gecontroleerd. Geen upload.")


def status():
    print("Bron:", SOURCE.exists(), "| bewerking:", START.exists(), "| akkoord:", BASE.exists())
    print("Open punten:", [r["id"] for r in issues()])
    if SOURCE.exists():
        if START.exists():
            diff(START, show_values=False)
        if BASE.exists():
            diff(BASE, show_values=False)
        else:
            print("Geen goedgekeurde basis")
    current = CURRENT / "report.json"
    ok = False
    if current.exists() and not Path("build/current.failed").exists():
        report = read(current)
        ok = inputs() == report["inputs"] and index(CURRENT) == report["artifacts"]
    print("Actuele preview:", report["version"][:12] if ok else "nee")


def execute(args, versions):
    command = args.command
    if command == "validate":
        data = source()
        if CONFIG.exists():
            select(data, CONFIG)
        audit()
        print("Geldig")
    elif command == "status":
        status()
    elif command == "begin":
        begin()
    elif command == "apply":
        apply_edit()
    elif command == "end":
        require(START.exists(), "Geen actieve bewerking")
        print(archive(START, "edits"))
    elif command in ("demo", "build", "check"):
        build(versions, command == "demo")
    elif command == "diff":
        folder = START if args.since_start else BASE
        require(not args.allow or args.since_start, "--allow vereist --since-start")
        if args.history:
            require(not args.since_start and re.fullmatch(r"\d+T\d+Z", args.history), "Ongeldige historie")
            folder = Path("review/history") / args.history
        diff(folder, args.reverse, args.allow)
    elif command == "approve":
        approve(args.code, versions, args.note)
    elif command == "release":
        release(args.code, versions)
    elif command == "public":
        public_files(args.code, versions, True)
    elif command == "verify":
        public_files(read(BASE / "report.json")["version"][:12], versions, False)
