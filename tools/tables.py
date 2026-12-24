"""TSV helpers. Tabs and line breaks inside a text are written as ⇥ and ⏎."""
import csv
import hashlib
from pathlib import Path


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:12]


def flat(text: str) -> str:
    return text.replace("\r", "").replace("\n", "⏎").replace("\t", "⇥")


def unflat(text: str) -> str:
    return text.replace("⏎", "\n").replace("⇥", "\t")


def read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def write(path: Path, columns: list[str], rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in [columns, *rows]:
            if any(c in str(cell) for cell in row for c in "\t\n\r"):
                raise ValueError(f"tab or line break in {row!r}")
            fh.write("\t".join(map(str, row)) + "\n")
