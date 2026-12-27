from itertools import groupby
import re
from .model import ranges, visible_sections


def escape(text):
    return "".join(fr"\char{ord(c)}{{}}" if c in r"\{}$%&#_^~|" else c for c in text)


def linked(text, href=None):
    if not href:
        return escape(text)
    target = re.sub(r"([%#&_~$])", r"\\\1", href)
    visible = escape(text)
    if len(text) > 48 and " " not in text:
        visible = r"\allowbreak{}".join(escape(s) for s in re.split(r"(?<=[/.?&=])", text))
    return r"\href{" + target + "}{" + visible + "}"


def rich(b, html=False):
    from html import escape as html_escape
    text = b["text"]
    bold = len(b.get("bold", ""))
    spans = ranges(b)
    cuts = sorted({0, bold, len(text)} | {x for a, z, _ in spans for x in (a, z)})
    out = ""
    for i, j in zip(cuts, cuts[1:]):
        url = next((u for a, z, u in spans if a <= i < z), None)
        if html:
            part = html_escape(text[i:j])
            if url:
                part = f'<a href="{html_escape(url)}">{part}</a>'
            if i < bold:
                part = f"<strong>{part}</strong>"
        else:
            part = linked(text[i:j], url)
            if i < bold:
                part = r"\textbf{" + part + "}"
        out += part
    return out


def pairtext(left, right):
    return (left + " " + right).encode("utf-16be").hex() if right else ""


def render(data):
    lines = []

    def macro(name, *args):
        lines.append("\\" + name + "".join("{" + a + "}" for a in args))

    def heading(text):
        # Display capitals, preserve original casing when copied from the PDF.
        macro("Heading", escape(text.upper()), text.encode("utf-16be").hex())

    p = data["person"]
    macro("Name", escape(p["name"]))
    for b in p.get("intro", []):
        macro("Intro", rich(b))
    if "contact_heading" in p:
        heading(p["contact_heading"])
    if p["contacts"]:
        contacts = []
        for c in p["contacts"]:
            contact = linked(c["text"], c.get("href"))
            contacts.append(r"\Contact{" + contact + "}")
        macro("Contacts", r"\Separator{}".join(contacts))
    def keep_entry(start):
        body = "\n".join(lines[start:])
        del lines[start:]
        macro("KeepEntry", body)

    # When only skills and languages follow, prefer a year boundary over
    # leaving just those short sections on the last page. KeepEntry measures
    # the group, so a CV that fits on one page needs no explicit page break.
    tail = None
    sections = visible_sections(data)
    for index, section in enumerate(sections):
        start = len(lines)
        if "heading" in section:
            heading(section["heading"])
        if section["kind"] == "languages":
            macro("Block", r" \textbar{} ".join(rich(e) for e in section["entries"]))
            keep_entry(start)
            continue
        for position, e in enumerate(section["entries"]):
            if position:
                start = len(lines)
                if (section["kind"] == "projects" and e.get("right")
                        and section["entries"][position - 1].get("right") != e["right"]
                        and [s["kind"] for s in sections[index + 1:]] == ["skills", "languages"]):
                    tail = start
            if "text" in e:
                label = r"\textbf{" + escape(e["label"]) + ":} " if "label" in e else ""
                macro("Skill", label + rich(e))
                keep_entry(start)
                continue
            if "title" in e:
                if position or "heading" not in section:
                    macro("Entry")
                title = linked(e["title"], e.get("href"))
                right = escape(e.get("right", ""))
                macro("Title", title, right, pairtext(e["title"], e.get("right")))
            if "subtitle" in e:
                macro("Subtitle", linked(e["subtitle"], e.get("subtitle_href")), escape(e.get("subright", "")),
                      pairtext(e["subtitle"], e.get("subright")))
            for key in ("paragraphs", "bullets", "blocks"):
                def bullet(b):
                    return key == "bullets" or b.get("kind") == "bullet"
                for points, items in groupby(e.get(key, []), bullet):
                    if points:
                        lines.append(r"{\Body\raggedright\begin{points}")
                    for b in items:
                        body = rich(b)
                        # Avoid isolated final words without changing the source or a link.
                        if points and "links" not in b and "bold" not in b:
                            words = b["text"].rsplit(" ", 3)
                            if len(words) == 4 and len(" ".join(words[1:])) <= 44:
                                body = escape(words[0]) + " " + "~".join(map(escape, words[1:]))
                        macro("Bullet" if points else "Block", body)
                    if points:
                        lines.append(r"\end{points}}")
            keep_entry(start)
    if tail is not None:
        keep_entry(tail)
    return "\n".join(lines)
