"""Local data contract and independent reading order."""
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit, unquote

from jsonschema import Draft202012Validator
from ruamel.yaml import YAML, YAMLError
from ruamel.yaml.tokens import AliasToken, AnchorToken, TagToken


def require(ok, message):
    if not ok:
        raise ValueError(message)


def yaml_parser():
    parser = YAML(typ="rt")
    parser.preserve_quotes = True
    parser.allow_duplicate_keys = False
    return parser


def parse(raw):
    try:
        for t in yaml_parser().scan(raw):
            require(not isinstance(t, (AliasToken, AnchorToken, TagToken)),
                    f"YAML regel {t.start_mark.line+1}: geen aliassen, ankers of tags")
        return yaml_parser().load(raw)
    except YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        line = f"regel {mark.line+1}, kolom {mark.column+1}" if mark else "bron"
        raise ValueError(f"YAML {line}: {type(exc).__name__}") from None


def uri(value, path):
    msg = path + ": onveilig of ongeldig linkdoel"
    require(re.fullmatch(r"[a-zA-Z0-9._~:/?#\[\]@!$&'()*+,=;%+-]+", value)
            and not re.search(r"%(?![0-9a-fA-F]{2})", value)
            and not re.search(r"[\x00-\x1f\x7f\\]", unquote(value)), msg)
    try:
        u = urlsplit(value)
        port = u.port
    except ValueError:
        raise ValueError(msg) from None
    if u.scheme in ("https", "http"):
        require(u.hostname and not u.username and "@" not in u.netloc and port != 0
                and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s)
                        for s in u.hostname.split(".")), msg)
    else:
        require(re.fullmatch(r"tel:\+?[0-9][0-9().-]*|mailto:[\w.+-]+@[\w-]+(?:\.[\w-]+)+", value), msg)


def ranges(item, path="text"):
    spans = []
    for i, link in enumerate(item.get("links", [])):
        hits = list(re.finditer(re.escape(link["text"]), item["text"]))
        n = link["occurrence"]
        require(isinstance(n, int) and n <= len(hits), f"{path}.links[{i}]: ontbrekend bereik")
        spans.append((*hits[n-1].span(), link["href"]))
    spans.sort()
    require(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), path + ".links: overlap")
    return spans


def visit(obj, path="$"):
    if isinstance(obj, dict):
        require(not getattr(obj, "merge", None), path + ": merge key")
        yield path, obj
        for key, value in obj.items():
            require(isinstance(key, str) and key != "<<", path + ": ongeldige sleutel")
            yield from visit(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from visit(value, f"{path}[{i}]")
    elif isinstance(obj, str):
        require(not any(unicodedata.category(c) in ("Cc", "Cf") for c in obj),
                path + ": gebruik één tekstregel of YAML >-")


def validate(data):
    require(isinstance(data, dict) and isinstance(data.get("schema_version"), int)
            and data["schema_version"] == 1, "$.schema_version: alleen versie 1 ondersteund")
    schema = json.loads(Path("schema/cv.schema.json").read_bytes())
    for err in Draft202012Validator(schema).iter_errors(data):
        extra = ""
        if err.validator == "additionalProperties":
            extra = "." + str(next(k for k in err.instance if k not in err.schema["properties"]))
        if err.validator == "required":
            extra = "." + next(k for k in err.validator_value if k not in err.instance)
        raise ValueError(f"{err.json_path}{extra}: ongeldig ({err.validator})")
    ids = set()
    for path, obj in visit(data):
        if "id" in obj:
            require(obj["id"] not in ids, path + ".id: dubbele ID")
            ids.add(obj["id"])
        if "href" in obj:
            uri(obj["href"], path + ".href")
        if "subtitle_href" in obj:
            uri(obj["subtitle_href"], path + ".subtitle_href")
        if "subright" in obj or "subtitle_href" in obj:
            require("subtitle" in obj, path + ".subright: subtitle ontbreekt")
        if "bold" in obj:
            require(obj["text"].startswith(obj["bold"]), path + ".bold: geen letterlijk voorvoegsel")
        ranges(obj, path)
    return data


def source(path=Path("content/cv.yaml")):
    require(path.is_file(), f"{path} ontbreekt. Gebruik demo of herstel je lokale back-up.")
    return validate(parse(path.read_bytes()))


def visible_sections(data):
    """Filter projects for all renderers without changing the editable source."""
    sections = []
    for section in data["sections"]:
        if section["kind"] == "projects":
            entries = [e for e in section["entries"] if e.get("visible", True)]
            if not entries:
                continue
            section = dict(section, entries=entries)
        sections.append(section)
    return sections


def reading(data, *, heading_style=str):
    """Yield visible units and URI destinations in source order."""
    def block(b, marker=""):
        yield marker + b["text"], [url for _, _, url in ranges(b)]

    p = data["person"]
    yield p["name"], []
    for b in p.get("intro", []):
        yield from block(b)
    if p.get("contact_heading"):
        yield heading_style(p["contact_heading"]), []
    for i, c in enumerate(p["contacts"]):
        yield ("| " if i else "") + c["text"], [c["href"]] if "href" in c else []
    for s in visible_sections(data):
        if "heading" in s:
            yield heading_style(s["heading"]), []
        for position, e in enumerate(s["entries"]):
            if s["kind"] == "languages":
                yield from block(e, "| " if position else "")
                continue
            if "title" in e:
                yield e["title"], [e["href"]] if "href" in e else []
            for field in ("right", "subtitle", "subright"):
                if field in e:
                    yield e[field], [e["subtitle_href"]] if field == "subtitle" and "subtitle_href" in e else []
            if "text" in e:
                yield from block(e, e["label"] + ": " if "label" in e else "")
            for key in ("paragraphs", "bullets", "blocks"):
                for b in e.get(key, []):
                    yield from block(b, "• " if key == "bullets" or b.get("kind") == "bullet" else "")


def normal(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def restore_contacts(data, text):
    # A generated contact separator disappears only at a physical line break.
    contacts = data["person"]["contacts"]
    for left, right in zip(contacts, contacts[1:]):
        pattern = re.escape(left["text"]) + r"[ \t]*\r?\n[ \t]*" + re.escape(right["text"])
        text = re.sub(pattern, lambda _: left["text"] + " | " + right["text"], text, count=1)
    return text


def compare(data, text, urls, directory):
    units = list(reading(data))
    expected = normal(" ".join(t for t, _ in units))
    # Rejoin only known, unspaced link text at an actual typeset line break.
    for field, targets in units:
        if not targets:
            continue
        for word in field.split():
            if len(word) > 48:
                chunks = re.split(r"(?<=[/.?&=])", word)
                pattern = r"(?:[ \t]*\r?\n[ \t]*)?".join(map(re.escape, chunks))
                text = re.sub(pattern, lambda _: word, text)
    text = restore_contacts(data, text)
    actual = normal(text)
    if actual != expected:
        n = next((i for i, (x, y) in enumerate(zip(expected, actual)) if x != y),
                 min(len(expected), len(actual)))
        fragment = slice(max(n-40, 0), n+100)
        report = directory / "difference.txt"
        report.write_text(f"{n}\n{expected[fragment]}\n{actual[fragment]}", encoding="utf-8")
        raise ValueError(f"Tekst of volgorde verschilt. Zie {report}")
    require(urls == [url for _, links in units for url in links],
            f"Linkdoelen of volgorde verschillen in {directory}")
