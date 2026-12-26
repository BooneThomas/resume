"""Pinned, unmodified Inter v4.1 files from rsms/inter. No system font lookup."""
from hashlib import sha256
from pathlib import Path
import shutil

ROOT = Path("assets/fonts")
VERSION = "4.1"
PINS = {
    "Inter-Bold.ttf": "288316099b1e0a47a4716d159098005eef7c0066921f34e3200393dbdb01947f",
    "Inter-Bold.woff2": "fa888127b6da015b65569f0351f3b5c391ad928904951f1c20e9f8462a8d95ea",
    "Inter-Italic.ttf": "bbc051dd204b5019a1aa0bc0ae2aa8a05ab13e7a3f979fa357631dc7feb6833a",
    "Inter-Italic.woff2": "2d078cb3bc8f934740d53b39dd23b0678f2f97477e49ec785dd9d8acd8b96bfc",
    "Inter-Regular.ttf": "40d692fce188e4471e2b3cba937be967878f631ad3ebbbdcd587687c7ebe0c82",
    "Inter-Regular.woff2": "e06f6b1bc553aaea4e4668023ed0ab0a147129c3107f511bc7d03d361b0ae085",
    "Inter-SemiBold.ttf": "78a843fade9d4612a5567302fb595b56976eb5fcebf4fea5a5912d638bafcde3",
    "Inter-SemiBold.woff2": "5cb7103e4e605989afebc03d989c79201e54b21b5183db33981f70db9178a301",
    "InterDisplay-SemiBold.ttf": "0310d7a325896129730c6c8cf9a6e0f81ee258bedf77b1ff059b2a7b75f74e02",
    "InterDisplay-SemiBold.woff2": "d9f63a82b826fb0117c92715c3a52a2d2247bc321bc39341420bf52d91e8277a",
    "LICENSE.txt": "262481e844521b326f5ecd053e59b98c8b2da78c8ee1bdbb6e8174305e54935a",
}
PRINT = tuple(name for name in PINS if name.endswith(".ttf"))
WEB = tuple(name for name in PINS if name.endswith(".woff2"))


def valid(name):
    path = ROOT / name
    return path.is_file() and sha256(path.read_bytes()).hexdigest() == PINS[name]


def copy_files(names, target):
    target.mkdir(parents=True, exist_ok=True)
    for name in (*names, "LICENSE.txt"):
        if not valid(name):
            raise ValueError(f"Inter {VERSION}: {ROOT / name} ontbreekt of heeft een verkeerde SHA-256")
        shutil.copyfile(ROOT / name, target / name)
