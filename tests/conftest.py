"""Keep synthetic test artifacts in this checkout."""
from pathlib import Path
import tempfile

folder = Path(__file__).resolve().parents[1] / "build" / "tests"
folder.mkdir(parents=True, exist_ok=True)
tempfile.tempdir = str(folder)
