"""Paths. The game folder is only needed for extract and build-local; copy local.example.toml to local.toml."""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
DATA = ROOT / "data"
SOURCE = ROOT / "source_en"
PACK = ROOT / "dist" / "napoleon_tc.pack"


def game_data() -> Path:
    with open(ROOT / "local.toml", "rb") as fh:
        return Path(tomllib.load(fh)["game_dir"]) / "data"
