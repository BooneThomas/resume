"""Produce a local representation of exactly what the owner may publish."""
from copy import deepcopy
from html import escape
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
import re
import shutil

from . import fonts
from .latex import rich
from .model import compare, parse, require, validate, reading

OWNER = "BooneThomas"
URL = "https://boonethomas.github.io/resume/"
PDF = "Thomas_Boone_CV.pdf"


def select(data, config):
    options = parse(config.read_bytes())
    require(isinstance(options, dict) and set(options) == {"contacts"}
            and isinstance(options["contacts"], list), "content/public.yaml: verwacht contacts-lijst")
    allowed = options["contacts"]
    result = deepcopy(data)
    p = result["person"]
    excluded = [c for c in p["contacts"] if c["id"] not in allowed]
    p["contacts"] = [c for c in p["contacts"] if c["id"] in allowed]
    require(len(p["contacts"]) == len(allowed), "Onbekende of dubbele publieke contact-ID")
    if not p["contacts"]:
        p.pop("contact_heading", None)
    for c in excluded:
        for text, links in reading(result):
            for value in (c["text"], c.get("href")):
                require(not value or value not in " ".join([text] + links),
                        "Uitgesloten contact komt ook elders in de publieke tekst voor")
    return validate(result)


def anchor(text, href):
    return f'<a href="{escape(href)}">{escape(text)}</a>' if href else escape(text)


def line(tag, left, right=""):
    extra = f'<span>{escape(right)}</span>' if right else ""
    return f'<{tag} class="row"><span>{left}</span>{extra}</{tag}>'


def inline_items(items):
    divider = ' <span class="divider" aria-hidden="true">|</span> '
    return '<p class="inline">' + divider.join(f'<span>{text}</span>' for text in items) + '</p>'


def website(data):
    p = data["person"]
    name = escape(p["name"])
    role = " · ".join(escape(i["text"]) for i in p.get("intro", []))
    out = [f"""<!doctype html>
<html lang="{data['language']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} | CV</title>
<meta name="description" content="{name} — {role or 'Curriculum vitae'}">
<link rel="canonical" href="{URL}">
<link rel="stylesheet" href="style.css">
</head>
<body>
<nav aria-label="CV"><a href="{PDF}" download>Download CV (PDF)</a></nav>
<main>
<header><h1>{name}</h1>"""]
    for b in p.get("intro", []):
        out.append(f'<p>{rich(b, True)}</p>')
    if p["contacts"]:
        out.append('<div class="contact">')
        if "contact_heading" in p:
            out.append(f'<h2>{escape(p["contact_heading"])}</h2>')
        out.append(inline_items(anchor(c["text"], c.get("href")) for c in p["contacts"]))
        out.append("</div>")
    out.append("</header>")
    for s in data["sections"]:
        tag = "section" if "heading" in s else "div"
        out.append(f"<{tag}>")
        if "heading" in s:
            out.append(f'<h2>{escape(s["heading"])}</h2>')
        if s["kind"] == "languages":
            out.append(inline_items(rich(e, True) for e in s["entries"]))
            out.append(f"</{tag}>")
            continue
        for e in s["entries"]:
            if "text" in e:
                label = f'<strong>{escape(e["label"])}:</strong> ' if "label" in e else ""
                out.append(f'<p>{label}{rich(e, True)}</p>')
                continue
            out.append('<div class="entry">')
            if "title" in e:
                title = anchor(e["title"], e.get("href"))
                if "stack" in e:
                    title += f' <span class="stack"><span class="divider" aria-hidden="true">|</span> <em>{escape(e["stack"])}</em></span>'
                out.append(line("h3" if tag == "section" else "h2", title, e.get("right")))
            if "subtitle" in e:
                out.append(line("p", f'<em>{anchor(e["subtitle"], e.get("subtitle_href"))}</em>', e.get("subright")))
            for k in ("paragraphs", "bullets", "blocks"):
                for points, items in groupby(e.get(k, []), lambda b: k == "bullets" or b.get("kind") == "bullet"):
                    if points:
                        out.append("<ul>")
                    for b in items:
                        t = "li" if points else "p"
                        out.append(f"<{t}>{rich(b, True)}</{t}>")
                    if points:
                        out.append("</ul>")
            out.append("</div>")
        out.append(f"</{tag}>")
    return "\n".join(out + ["</main></body></html>\n"])


class MainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.text = ""
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.active = True
        if self.active:
            if tag == "a":
                self.links.append(dict(attrs)["href"])
            if tag == "li":
                self.text += " • "
            if tag == "span" and not attrs:
                self.text += " "

    def handle_data(self, data):
        if self.active:
            self.text += data

    def handle_endtag(self, tag):
        if tag == "main":
            self.active = False
        if tag in ("p", "h1", "h2", "h3", "li"):
            self.text += " "


def readme(data, images):
    p = data["person"]
    links = [f"[Online CV]({URL})", f"[Download CV (PDF)]({URL}{PDF})"]
    for c in p["contacts"]:
        if re.match(r"https://(?:www\.)?linkedin\.com/in/", c.get("href", "")):
            links.append(f'[LinkedIn](<{c["href"]}>)')
        if c.get("href", "").rstrip("/") == f"https://github.com/{OWNER}":
            links.append(f'[GitHub]({c["href"]})')
    title = " · ".join(escape(b["text"]) for b in p.get("intro", []))
    lines = [f'<h1>{escape(p["name"])}</h1>', f"<strong>{title}</strong>", " · ".join(links)]
    lines.extend(f"[![CV · {i}/{len(images)}](docs/{img.name})](docs/{PDF})"
                 for i, img in enumerate(images, 1))
    return "\n\n".join(lines + ["<details><summary>Onderhoud</summary>",
                                  "[Installatie en beheer](docs/guide.md)", "</details>\n"])


def prepare(data, folder, target):
    docs = target / "docs"
    docs.mkdir(parents=True)
    shutil.copyfile(folder / "cv.pdf", docs / PDF)
    images = sorted(folder.glob("page-*.png"))
    for img in images:
        shutil.copyfile(img, docs / img.name)
    fonts.copy_files(fonts.WEB, docs / "fonts")
    css = Path("template/style.css").read_bytes()
    paths = re.findall(r'url\(([^)]+)\)', css.decode("utf-8"))
    require(sorted(paths) == sorted("fonts/" + name for name in fonts.WEB),
            "Controleer de lokale Inter-paden in style.css")
    (docs / "style.css").write_bytes(css)
    (docs / ".nojekyll").touch()
    html = website(data)
    parser = MainText()
    parser.feed(html)
    compare(data, parser.text, parser.links, folder)
    (docs / "index.html").write_bytes(html.encode())
    (target / "README.md").write_bytes(readme(data, images).encode())
