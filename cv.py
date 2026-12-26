"""Run from any directory. Doctor works before pip install."""
import argparse
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from src import fonts


def environment():
    os.chdir(Path(__file__).resolve().parent)
    bins = [Path(".tools/TinyTeX/bin/windows"), Path(".tools/poppler-26.09.0/Library/bin")]
    os.environ["PATH"] = os.pathsep.join([str(p.resolve()) for p in bins if p.exists()]
                                         + [os.environ["PATH"]])


def versions():
    result = {"python": platform.python_version()}
    for line in Path("requirements.lock").read_text().splitlines():
        name, pin = line.split("==")
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = None
    for tool in ("lualatex", "pdftotext", "pdffonts", "pdfinfo", "pdftoppm"):
        flag = "--version" if tool == "lualatex" else "-v"
        result[tool] = None
        if shutil.which(tool):
            p = subprocess.run([tool, flag], capture_output=True, timeout=15)
            if not p.returncode:
                result[tool] = (p.stdout or p.stderr).decode(errors="replace").splitlines()[0]
    for f in ("fontspec.sty", "geometry.sty", "enumitem.sty",
              "needspace.sty", "hyperref.sty", "lualatex.fmt"):
        result[f] = bool(shutil.which("kpsewhich") and not subprocess.run(
            ["kpsewhich", "-engine=luahbtex", f], capture_output=True, timeout=15).returncode)
    result["Inter"] = fonts.VERSION
    for name in fonts.PINS:
        result[str(fonts.ROOT / name)] = fonts.valid(name)
    return result


COMMANDS = {
    "doctor": "Controleer Python, TeX Live, lettertypen en Poppler.",
    "demo": "Bouw en controleer de fictieve demo.",
    "status": "Toon lokale toestand en open punten.",
    "begin": "Bewaar beginsituatie voor een bewerking.",
    "apply": "Neem review/edit.yaml over als de beginsituatie nog klopt.",
    "end": "Archiveer de beginsituatie zonder goedkeuring.",
    "validate": "Valideer persoonlijke YAML.",
    "build": "Maak een gecontroleerd concept.",
    "check": "Bouw, vergelijk en controleer alle concepten.",
    "diff": "Vergelijk met het laatste akkoord of het begin.",
    "approve": "Bevestig visuele controle en expliciet akkoord op de exacte versie.",
    "release": "Bewaar de goedgekeurde volledige PDF in dist.",
    "public": "Schrijf de goedgekeurde publieke selectie lokaal naar README en docs.",
    "verify": "Vergelijk de publieke bestanden met het akkoord.",
}


def main():
    environment()
    parser = argparse.ArgumentParser(description="Lokaal cv-beheer")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in COMMANDS.items():
        cmd = commands.add_parser(name, help=description, description=description)
        if name in ("approve", "release", "public"):
            cmd.add_argument("code")
        if name == "approve":
            cmd.add_argument("--note", help="Motivering voor aanvaarde waarschuwingen")
        if name == "diff":
            cmd.add_argument("--since-start", action="store_true")
            cmd.add_argument("--allow", action="append")
            cmd.add_argument("--reverse", action="store_true")
            cmd.add_argument("--history", help="Mapnaam onder review/history")
    if len(sys.argv) == 1:
        parser.print_help()
        return 0
    args = parser.parse_args()
    if args.command == "doctor":
        tools = versions()
        for key, value in tools.items():
            print(key, value or "ONTBREEKT")
        if not all(tools.values()) or sys.version_info < (3, 11):
            print("Controleer assets/fonts op ontbrekende of afwijkende bestanden. Gebruik Python 3.11+, pip install -r requirements.lock en setup.ps1. Zie docs/guide.md")
            return 1
        return 0
    from src.workflow import execute
    execute(args, versions)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, ImportError, subprocess.SubprocessError) as error:
        print(f"Fout: {error}. Zie ook python cv.py doctor", file=sys.stderr)
        sys.exit(1)
