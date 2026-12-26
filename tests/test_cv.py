"""Every test works in an isolated tree with the fictional demo only."""
from copy import deepcopy
from pathlib import Path
import shutil
import pytest

import cv
from src import fonts, workflow as w
from src.diff import changes, serial
from src.model import parse, validate, source, compare, reading
from src.pdf import build_pdf
from src.site import select

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(ROOT / ".tools/TinyTeX/bin/windows") + cv.os.pathsep +
                       str(ROOT / ".tools/poppler-26.09.0/Library/bin") + cv.os.pathsep + cv.os.environ["PATH"])
    target = tmp_path / "test cv é"
    target.mkdir()
    for name in w.FILES + ["tests/expected.txt", "examples/demo.yaml"]:
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    monkeypatch.chdir(target)


@pytest.fixture
def doc():
    return source(Path("examples/demo.yaml"))


@pytest.mark.parametrize("text", ["a: 1\na: 2", "x: !!python/object:test {}", "a: &a test\nb: *a"])
def test_yaml(text):
    with pytest.raises(ValueError):
        parse(text)


@pytest.mark.parametrize("key,value", [
    ("title", 2024), ("right", parse("2024-01-01")), ("unknown", "bad"), ("id", "c01"),
    ("title", "   "), ("subright", 123), ("href", "javascript:alert(1)"),
    ("href", "file:///test"), ("href", "https://x@evil.test"), ("href", "mailto:a@b.org%0A"),
    ("href", "https://bad port"), ("href", "https://test.org/%GG"), ("href", "tel:123#x"),
])
def test_bad_entry(doc, key, value):
    doc["sections"][0]["entries"][0][key] = value
    with pytest.raises(ValueError, match=key):
        validate(doc)


def test_contract(doc):
    doc["schema_version"] = 2
    with pytest.raises(ValueError, match="schema_version"):
        validate(doc)
    doc["schema_version"] = 1
    e = doc["sections"][3]["entries"][0]
    e["text"] = "woord woord"
    e["links"] = [dict(text="woord", occurrence=2, href="https://example.org")]
    validate(doc)
    e["links"] *= 2
    with pytest.raises(ValueError, match="overlap"):
        validate(doc)
    e["links"][0]["occurrence"] = 3
    with pytest.raises(ValueError, match="bereik"):
        validate(doc)


def test_order_and_scope(doc):
    new = deepcopy(doc)
    new["sections"].insert(0, {"id": "test"})
    assert [r[0] for r in changes(doc, new)] == ["sections.test"]
    new["sections"].reverse()
    assert any(r[1] == "verplaatst" for r in changes(doc, new))
    w.save(w.SOURCE, serial(doc).encode())
    w.begin()
    with pytest.raises(ValueError, match="actief"):
        w.begin()
    doc["sections"][2]["entries"][0]["bullets"].append(dict(id="b07", text="Zin."))
    w.save(w.SOURCE, serial(doc).encode())
    w.diff(w.START, allow=["e03.bullets.b07"])
    doc["sections"][3]["entries"][0]["text"] = "Anders"
    w.save(w.SOURCE, serial(doc).encode())
    with pytest.raises(ValueError, match="paden"):
        w.diff(w.START, allow=["e03.bullets.b07"])


def test_privacy(doc):
    w.save(w.CONFIG, b"contacts: [c02]")
    assert select(doc, w.CONFIG)["person"]["contacts"] == doc["person"]["contacts"][1:]
    doc["person"]["name"] = doc["person"]["contacts"][0]["text"]
    with pytest.raises(ValueError, match="Uitgesloten"):
        select(doc, w.CONFIG)
    w.save(w.CONFIG, b"contacts: [missing]")
    with pytest.raises(ValueError):
        select(doc, w.CONFIG)


def test_no_source():
    w.status()
    w.begin()
    with pytest.raises(ValueError, match="ontbreekt"):
        w.build(lambda: {})
    w.build(lambda: {"test":True}, True)
    assert not w.SOURCE.exists() and (Path("build/demo/cv.pdf")).exists()


def test_text_loss(doc):
    blocks = doc["sections"][-1]["entries"][0]["blocks"]
    blocks.extend(dict(kind="paragraph", id=f"p{i}", text="Typfout tot heden.") for i in range(2))
    text = " ".join(t for t, _ in reading(doc))
    with pytest.raises(ValueError, match="Tekst"):
        compare(doc, text[:-19], [], Path("."))


def test_long_and_special(doc):
    e = doc["sections"][0]["entries"][0]
    e["title"] = "Testopleiding voor toepassingen in " * 5 + "Informatica"
    del e["right"]
    e["subtitle"] = e["title"]
    text = r"& % $ # _ { } ~ ^ \ | C# C++ .NET ' é ë ç – -- \input{nothing} link link"
    e["paragraphs"] = [dict(id="p04", text=text, links=[
        dict(text="link", occurrence=1, href="https://example.org/a_b?a=1&b=2#x"),
        dict(text="link", occurrence=2, href="https://example.org/a%20b")])]
    url = "https://example.org/" + "sample/" * 16
    doc["person"]["contacts"].extend([dict(id="c03", text="Test 123", href="tel:+321234567"),
                                      dict(id="c04", text=url, href=url)])
    validate(doc)
    assert build_pdf(doc, Path("out"))["links"] == 5


def test_overflow_and_missing_glyph(doc):
    e = doc["sections"][1]["entries"][0]
    e["bullets"] = [dict(id=f"x{i}", text="Typfout tot heden.") for i in range(58)]
    result = build_pdf(doc, Path("long"))
    assert result["pages"] == 2 and result["warnings"]
    for i, bad in enumerate(["X"*500, "\U0001f984"]):
        e["title"] = bad
        with pytest.raises(ValueError, match="Overvolle|lualatex"):
            build_pdf(doc, Path(f"invalid{i}"))


def test_approval_and_recovery(doc, monkeypatch):
    versions = lambda: {"test": True}
    w.save(w.SOURCE, serial(doc).encode())
    w.save(w.CONFIG, b"contacts: [c02]")
    w.build(versions)
    code = w.read(w.CURRENT / "report.json")["version"][:12]
    with pytest.raises(ValueError):
        w.release(code, versions)
    with pytest.raises(ValueError):
        w.approve("000000000000", versions, None)
    w.approve(code, versions, None)
    w.release(code, versions)
    w.public_files(code, versions, True)
    original = (w.BASE / "cv.pdf").read_bytes()
    assert (Path("dist") / f"CV-{code}.pdf").read_bytes() == original
    assert "demo@example.org" not in Path("docs/index.html").read_text(encoding="utf-8")
    Path("docs/index.html").write_text("edited")
    with pytest.raises(ValueError):
        w.public_files(code, versions, False)
    w.public_files(code, versions, True)
    extra = Path("docs/fonts/extra.woff2")
    extra.write_bytes(b"unexpected")
    with pytest.raises(ValueError, match="docs/fonts"):
        w.public_files(code, versions, False)
    extra.unlink()
    w.save(w.ISSUES, w.encode([dict(id="i", description="?", location="x", blocking=True, resolution="")]))
    with pytest.raises(ValueError):
        w.release(code, versions)
    w.ISSUES.unlink()
    w.save(w.BASE / "cv.pdf", b"modified")
    with pytest.raises(ValueError):
        w.release(code, versions)
    w.save(w.BASE / "cv.pdf", original)
    old = w.SOURCE.read_bytes()
    doc["person"]["contacts"][0]["href"] = "mailto:different@example.org"
    w.save(w.SOURCE, serial(doc).encode())
    with pytest.raises(ValueError):
        w.release(code, versions)
    w.begin()
    doc["person"]["name"] = "Andere fictieve naam"
    w.save(w.SOURCE, serial(doc).encode())
    w.diff(w.START, allow=["person.name"])
    assert {r[0] for r in changes(source(w.BASE/"cv.yaml"),source())} == {"person.name","c01.href"}
    w.save(w.SOURCE, old)
    w.build(versions)
    assert original == (w.BASE / "cv.pdf").read_bytes() == (w.CURRENT / "cv.pdf").read_bytes()
    w.release(code, versions)
    monkeypatch.setenv("PATH", "")
    with pytest.raises(OSError):
        w.build(versions)
    with pytest.raises(ValueError):
        w.release(code, versions)


def test_guarded_update(doc):
    w.save(w.SOURCE, serial(doc).encode())
    w.begin()
    doc["person"]["name"] = "Tweede naam"
    w.save(Path("review/edit.yaml"), serial(doc).encode())
    old = w.SOURCE.read_bytes()
    w.save(w.SOURCE, old + b"# edit\n")
    with pytest.raises(ValueError, match="Gelijktijdige"):
        w.apply_edit()
    assert w.SOURCE.read_bytes().endswith(b"# edit\n")
    w.save(w.SOURCE, old)
    w.apply_edit()
    assert source()["person"]["name"] == "Tweede naam"


def test_import_gate(doc):
    w.save(w.SOURCE, serial(doc).encode())
    w.save(Path("CV_test.md"), b"synthetic")
    with pytest.raises(ValueError, match="import.json"):
        w.audit()
    w.save(w.ISSUES, w.encode([dict(id="i", description="?", location="x", blocking=True, resolution="")]))
    with pytest.raises(ValueError, match="Blokkerend"):
        w.audit()


def test_wrapped_contacts(doc):
    doc["person"]["contacts"] = [dict(id=f"c{i}", text=f"Voorbeeldcontactnummer {i} in Teststad")
                                  for i in range(4)]
    assert build_pdf(doc, Path("wrapped"))["pages"] == 1


def test_first_font_cache():
    from src.pdf import check_log
    log = Path("test.log")
    log.write_text("luaotfload | db : Font names database not found, generating new one.")
    check_log(log)
    log.write_text("Missing character: There is no glyph")
    with pytest.raises(ValueError):
        check_log(log)


@pytest.fixture
def revision(doc):
    before = deepcopy(doc)
    before["person"]["contact_heading"] = "CONTACT"
    doc["person"]["intro"] = [dict(id="role", text="Demo Engineer")]
    doc["person"]["contacts"].extend([
        dict(id="c03", text="Network", href="https://example.org/network"),
        dict(id="c04", text="Portfolio", href="https://example.org/projects")])
    doc["sections"][-1] = dict(id="languages", kind="languages", heading="Languages", entries=[
        dict(id="lang_a", text="Test A: Native"), dict(id="lang_b", text="Test B: B2")])
    for s, heading in zip(doc["sections"], ("Education", "Experience", "Projects", "Technical Skills")):
        s["heading"] = heading
    projects = doc["sections"][2]["entries"]
    projects[0]["href"] = "https://example.org/project"
    projects.extend(dict(id=f"work{i}", title=f"Test {i}") for i in range(3))
    policy = dict(archived={k: "Archived" for k in ("s05", "e05", "p01")},
                  structure=[[s["kind"], s["heading"]] for s in doc["sections"]],
                  contacts=w.digest(w.encode(doc["person"]["contacts"])),
                  public=["c01", "c02", "c03", "c04"],
                  delta=w.digest(w.encode(list(changes(before, doc)))))
    return before, validate(doc), policy


def test_revised_import(revision):
    before, doc, policy = revision
    w.save(w.SOURCE, serial(doc).encode())
    w.save(w.CONFIG, b"contacts: [c01, c02, c03, c04]")
    w.save(w.ISSUES, b"[]")
    original = Path("CV_test.md")
    imported = Path("review/import.yaml")
    report = Path("review/import.md")
    w.save(original, b"Fictief")
    w.save(imported, serial(before).encode())
    w.save(report, b"Testcontrole")
    w.save(w.AUDIT, w.encode(dict(original=original.name, complete=True,
                                   hashes=w.hashes([original, imported, report]))))
    with pytest.raises(ValueError, match="letterlijke import"):
        w.audit()
    w.save(w.REVISION, w.encode(policy))
    w.audit()
    w.save(original, b"Changed")
    with pytest.raises(ValueError, match="Importcontrole"):
        w.audit()


@pytest.mark.parametrize("change", ["order", "missing", "extra", "text", "hidden", "heading", "phone",
                                     "location", "private", "destination", "moved"])
def test_revision_guard(revision, change):
    before, doc, policy = revision
    w.validate_revision(before, doc, policy, doc)
    edu, exp, projects, skills, langs = doc["sections"]
    contacts = doc["person"]["contacts"]
    if change == "order":
        doc["sections"].reverse()
    elif change == "missing":
        exp["entries"][0]["bullets"].clear()
    elif change == "extra":
        projects["entries"].append(dict(id="new", title="Extra"))
    elif change == "text":
        skills["entries"][0]["text"] = "Other"
    elif change == "hidden":
        doc["sections"].append(before["sections"][-1])
    elif change == "heading":
        doc["person"]["contact_heading"] = "CONTACT"
    elif change == "phone":
        contacts.append(dict(id="test", text="Test", href="tel:+12025550123"))
    elif change == "location":
        contacts[1]["text"] = "Other city"
    elif change == "destination":
        projects["entries"][0]["href"] = "https://example.org/other"
    elif change == "moved":
        exp["entries"].append(projects["entries"].pop())
    public = deepcopy(doc)
    if change == "private":
        public["person"]["contacts"].pop()
    with pytest.raises(ValueError):
        w.validate_revision(before, doc, policy, public)


def test_one_page_outputs(revision):
    from src.site import PDF, prepare
    from src.model import normal
    _, doc, _ = revision
    folder = Path("one")
    assert build_pdf(doc, folder)["pages"] == 1
    out = Path("preview")
    prepare(doc, folder, out)
    text = normal((folder / "text.txt").read_text(encoding="utf-8"))
    html = (out / "docs/index.html").read_text(encoding="utf-8")
    headings = [s["heading"] for s in doc["sections"]]
    assert [text.index(t) for t in headings] == sorted(text.index(t) for t in headings)
    assert "Test A: Native | Test B: B2" in text
    assert "CONTACT" not in text and "Interesses" not in html
    assert all(c["text"] in text and c["text"] in html for c in doc["person"]["contacts"])
    assert html.count("<h2>") == 5 and html.count("<h3 ") == 6
    assert (out / "docs" / PDF).read_bytes() == (folder / "cv.pdf").read_bytes()
    assert [f.name for f in (out / "docs").glob("page-*.png")] == ["page-1.png"]
    md = (out / "README.md").read_text(encoding="utf-8")
    assert md.count("![CV") == 1 and "page-2" not in md

    allowed = {"README.md", "docs/.nojekyll", "docs/index.html", "docs/style.css",
               f"docs/{PDF}", "docs/page-1.png", "docs/fonts/LICENSE.txt"}
    allowed.update("docs/fonts/" + name for name in fonts.WEB)
    assert {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()} == allowed
    for name in (*fonts.WEB, "LICENSE.txt"):
        assert (out / "docs/fonts" / name).read_bytes() == (fonts.ROOT / name).read_bytes()
    css = (out / "docs/style.css").read_text(encoding="utf-8")
    assert "font-synthesis: none" in css and "@import" not in css and "https:" not in css
    for name in fonts.WEB:
        assert css.count(f"url(fonts/{name})") == 1
    png = (out / "docs/page-1.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and png[25] == 2  # RGB, no alpha
    assert int.from_bytes(png[16:20], "big") >= 1785
    assert "Test A: Native | Test B: B2" in (folder / "text.txt").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("name", sorted(fonts.PINS))
def test_offline_assets(name):
    asset = fonts.ROOT / name
    assert fonts.valid(name) and asset.as_posix() in w.inputs()
    names = fonts.PRINT if name.endswith(".ttf") else fonts.WEB
    asset.write_bytes(b"broken")
    with pytest.raises(ValueError, match=name):
        fonts.copy_files(names, Path("dest"))
    asset.unlink()
    with pytest.raises(ValueError, match=name):
        fonts.copy_files(names, Path("dest"))


def test_inter_layout(doc):
    from pypdf import PdfReader
    project = doc["sections"][2]["entries"][0]
    project.update(title="Student Support Service (Example Cloud Platform)",
                   stack="Example Toolkit, Sample Model 1.0", right="2028",
                   href="https://example.org/support")
    doc["sections"][2]["entries"].append(dict(id="longproject", title="Very long title " * 9 + "end",
                                             stack="Python, SQL", right="2029"))
    folder = Path("typography")
    result = build_pdf(validate(doc), folder)
    assert result["pages"] == 1
    assert set(result["fonts"]) == {Path(name).stem for name in fonts.PRINT}
    lines = (folder / "text.txt").read_text(encoding="utf8").splitlines()
    assert project["title"] + " 2028" in lines
    assert project["stack"] not in " ".join(lines)
    assert "2029" in lines
    page = PdfReader(folder / "cv.pdf").pages[0]
    spans = []

    def record(text, cm, tm, font, size):
        if text.strip():
            spans.append((text.strip(), str(font["/BaseFont"]).split("+")[-1], round(size, 1), tm[5]))

    page.extract_text(visitor_text=record)
    def style(text):
        return next(s[1:] for s in spans if text in s[0])

    assert style("Voorbeeldstudent")[:2] == ("Inter-Bold", 26)
    assert style("OPLEIDING")[:2] == ("Inter-SemiBold", 11.8)
    assert style("Fictieve opleiding")[:2] == ("Inter-Italic", 10)
    assert style("Talen:")[:2] == ("Inter-SemiBold", 10)
    title, date = [style(project[key]) for key in ("title", "right")]
    assert title[:2] == ("InterDisplay-SemiBold", 11)
    assert date[:2] == ("Inter-Regular", 10)
    assert title[2] == date[2]


def test_project_stack_is_metadata(doc):
    from src.site import website
    from src.latex import render
    project = doc["sections"][2]["entries"][0]
    project["bullets"][0]["text"] = "Gebruikte Python en PostgreSQL."
    original = deepcopy(doc)
    del original["sections"][2]["entries"][0]["stack"]
    assert website(doc) == website(original)
    assert render(doc) == render(original)
    assert list(reading(doc)) == list(reading(original))
    assert project["bullets"][0]["text"] in website(doc)
    folder = Path("metadata")
    build_pdf(doc, folder)
    assert project["bullets"][0]["text"] in (folder / "text.txt").read_text(encoding="utf-8")
