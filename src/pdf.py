"""Offline build and independent checks. All diagnostics stay in build/."""
import os
import re
import shutil
import subprocess
from pathlib import Path
from itertools import groupby
from xml.etree import ElementTree

from pypdf import PdfReader

from . import fonts as inter
from .latex import render
from .model import compare, normal, require, reading, restore_contacts


def run(folder, *args):
    result = subprocess.run(args, cwd=folder, capture_output=True, timeout=120,
                            env=dict(os.environ, SOURCE_DATE_EPOCH="1704067200", FORCE_SOURCE_DATE="1"))
    if result.returncode:
        (folder / "failure.log").write_bytes(result.stdout + result.stderr)
        raise ValueError(f"{args[0]} mislukt. Zie {folder / 'failure.log'}")
    return result.stdout.decode("utf-8", "replace")


def check_bounds(folder):
    # Poppler reports font boxes in PDF points. Allow half a point for rounding.
    margin = 13.5 * 72 / 25.4 - 0.5
    xml = run(folder, "pdftotext", "-bbox", "-enc", "UTF-8", "cv.pdf", "-")
    pages = ElementTree.fromstring(xml).findall(".//{*}page")
    for number, page in enumerate(pages, 1):
        right = float(page.get("width")) - margin
        bottom = float(page.get("height")) - margin
        words = page.findall("{*}word")
        require(words and all(margin <= float(w.get("xMin")) < float(w.get("xMax")) <= right
                              and margin <= float(w.get("yMin")) < float(w.get("yMax")) <= bottom
                              for w in words), f"Tekst buiten de marges of lege pagina {number} in {folder}")
    return len(pages)


def inspect(data, folder, demo=False):
    pdf = PdfReader(folder / "cv.pdf")
    metadata = pdf.metadata or {}
    for key, value in metadata.items():
        require(key in ("/Producer", "/Creator", "/CreationDate", "/ModDate", "/Trapped",
                        "/PTEX.FullBanner") or not value, f"Onverwachte PDF-metadata {key}")
        require(not re.search(r"[\\/](?:Users|home|tmp|build)[\\/]|[A-Za-z]:[\\/]", str(value), re.I),
                "Lokaal pad in metadata")
    count = len(pdf.pages)
    require(1 <= count <= 2, f"{count} pagina's in {folder}. Maximaal twee A4's toegestaan. "
            "Bespreek de inhoud en de paginaovergangen met de eigenaar.")
    info = run(folder, "pdfinfo", "-f", "1", "-l", str(count), "cv.pdf")
    require(count and re.search(rf"Pages:\s+{count}\b", info) and info.count("(A4)") == count,
            "Ongeldig paginaformaat of aantal")
    require(check_bounds(folder) == count, "Ontbrekende paginacoördinaten")
    fonts = run(folder, "pdffonts", "cv.pdf").splitlines()[2:]
    require(fonts and all(f.split()[-5] == f.split()[-3] == "yes" for f in fonts),
            "Lettertype zonder insluiting of Unicode-mapping")
    allowed = {Path(name).stem for name in inter.PRINT}
    used = {line.split()[0].split("+")[-1] for line in fonts}
    require(used <= allowed and "Inter-Bold" in used,
            f"Onverwacht of ontbrekend Inter-lettertype in {folder}: {sorted(used)}")
    urls = []
    for page in pdf.pages:
        for ref in page.get("/Annots", []):
            action = ref.get_object()["/A"]
            require(action["/S"] == "/URI", "Onverwachte PDF-actie")
            urls.append(str(action["/URI"]))
    # One wrapped anchor can create multiple adjacent annotations.
    expected = [u for _, links in reading(data) for u in links]
    groups = lambda seq: [(key, len(list(items))) for key, items in groupby(seq)]
    if urls != expected:
        a, b = groups(urls), groups(expected)
        require(len(a) == len(b) and all(x == y and m >= n for (x, m), (y, n) in zip(a, b)),
                f"PDF-linkdoelen verschillen in {folder}")
        urls = expected
    for extra, filename in [([], "text.txt"), (["-layout"], "layout.txt")]:
        run(folder, "pdftotext", "-enc", "UTF-8", *extra, "cv.pdf", filename)
    text = (folder / "text.txt").read_text(encoding="utf-8")
    pages = text.rstrip("\r\n").removesuffix("\f").split("\f")
    require(len(pages) == count and all(normal(p) for p in pages), "Lege of ontbrekende pagina")
    compare(data, text, urls, folder)
    if count == 2:
        headings = {normal(s["heading"]) for s in data["sections"] if "heading" in s}
        require(normal(pages[0].strip().splitlines()[-1]) not in headings,
                f"Losse sectiekop onderaan pagina 1 in {folder}")
    # Poppler reads original case via ActualText. Independently check the drawn capitals.
    glyphs = "\n".join(page.extract_text() for page in pdf.pages)
    expected = normal(" ".join(t for t, _ in reading(data, heading_style=str.upper)))
    require(glyphs.count("|") == text.count("|") and
            normal(restore_contacts(data, glyphs)).replace(" ", "") == expected.replace(" ", ""),
            f"Tweede tekstcontrole mislukt in {folder}")
    if demo:
        require(normal(text) == normal(Path("tests/expected.txt").read_text(encoding="utf-8")),
                "Demo wijkt af van tests/expected.txt")
    run(folder, "pdftoppm", "-png", "-r", "216", "cv.pdf", "page")
    require(len(list(folder.glob("page-*.png"))) == count, "Ontbrekend paginabeeld")
    return {"fonts": sorted(used), "pages": count, "units": len(list(reading(data))), "links": len(urls),
            "warnings": []}


def check_log(log):
    problem = re.search(r"Overfull \\[hv]box|Missing character:|^! Font .* not found|LaTeX Font Warning: Font shape",
                        log.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
    require(not problem, f"Overvolle box of ontbrekend teken. Zie {log}")


def build_pdf(data, folder, demo=False):
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("main.tex", "style.tex"):
        shutil.copyfile(Path("template") / name, folder / name)
    inter.copy_files(inter.PRINT, folder / "fonts")
    (folder / "content.tex").write_text(render(data), encoding="utf-8")
    run(folder, "lualatex", "--no-shell-escape", "-file-line-error", "-interaction=nonstopmode",
        "-halt-on-error", "-jobname=cv", "main.tex")
    check_log(folder / "cv.log")
    return inspect(data, folder, demo)
