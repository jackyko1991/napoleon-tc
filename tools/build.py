"""Build dist/napoleon_tc.pack from data/, translations/ and fonts/. The game is not needed.

  build.py                 every string must be translated (releases)
  build.py --partial       report what is missing, but still build (checks on GitHub)
  build.py --fill-english  use the English in source_en/ for missing strings (local play-testing)
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import config
import cuf
import fontgen
import latin
import loc
import packfile
import tables
from linebreak import add_breaks

STORE = config.ROOT / "translations" / "strings.tsv"      # hash of the English -> Chinese
OVERRIDES = config.ROOT / "translations" / "overrides.tsv"  # file, key -> Chinese, where one wording does not fit
EMPTY = tables.text_hash("")
SERIF, SANS = "LibreBaskerville.ttf", "ChironHeiHK-M.ttf"
HEADING, BODY = "ChironSungHK-SB.ttf", "ChironHeiHK-M.ttf"
WORKERS = max(1, min(6, (os.cpu_count() or 2) // 2))


def translate(layout: list[dict], store: dict, fixed: dict, english: dict) -> tuple[dict[str, bytes], set, list]:
    files, chars, missing = defaultdict(list), set(), []
    for row in layout:
        text = "" if row["hash"] == EMPTY else fixed.get((row["file"], row["key"])) or store.get(row["hash"])
        if text is None:
            missing.append(row)
            text = english.get(row["hash"], row["key"])
        elif text:
            text = add_breaks(tables.unflat(text))
            chars |= set(text)
        files[row["file"]].append(loc.LocEntry(row["key"], text, int(row["flag"])))
    return {f"text\\{n}.loc": loc.dump(e) for n, e in files.items()}, chars - set("\n\t"), missing


def make_font(job: tuple) -> tuple[bytes, dict]:
    spec, shared, western, chinese, chars = job
    font = latin.base_font(spec, shared, [config.FONTS / f for f in western])
    report = fontgen.extend(font, [config.FONTS / f for f in chinese], set(chars))
    return cuf.dump(font), report


def build_fonts(chars: set[str]) -> dict[str, bytes]:
    data = json.loads((config.DATA / "fonts.json").read_text(encoding="utf-8"))
    jobs, wanted = {}, {}
    text = "".join(sorted(chars))
    for name, spec in data["fonts"].items():
        serif = name.startswith(("frontend_", "ingame_")) and not name.startswith("ingame_b_")
        size = int(re.search(r"\d+$", name)[0])
        job = (spec, data["shared"], (SERIF, SANS) if serif else (SANS, SERIF),
               (HEADING, BODY) if size >= 18 else (BODY, HEADING), text)
        wanted[name] = json.dumps(job[:4])  # several shipped fonts are the same font under two names
        jobs[wanted[name]] = job
    with ProcessPoolExecutor(WORKERS) as pool:
        made = dict(zip(jobs, pool.map(make_font, jobs.values())))
    if gone := {c for _, report in made.values() for c in report.get("", [])}:
        sys.exit(f"no font has these characters: {''.join(sorted(gone))}")
    print(f"{len(wanted)} fonts ({len(jobs)} different), {len(chars)} characters")
    return {f"font\\{n}.cuf": made[k][0] for n, k in wanted.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--partial", action="store_true")
    mode.add_argument("--fill-english", action="store_true")
    args = parser.parse_args()

    layout = tables.read(config.DATA / "layout.tsv")
    store = {r["hash"]: r["zh"] for r in tables.read(STORE)}
    fixed = {(r["file"], r["key"]): r["zh"] for r in tables.read(OVERRIDES)} if OVERRIDES.exists() else {}
    english = {}
    if args.fill_english:
        english = {r["hash"]: tables.unflat(r["text"]) for p in config.SOURCE.glob("*.tsv") for r in tables.read(p)}
    files, chars, missing = translate(layout, store, fixed, english)
    print(f"{len(layout) - len(missing)} of {len(layout)} strings translated")
    if missing and not (args.partial or args.fill_english):
        print(dict(Counter(r["file"] for r in missing)), "e.g.", [r["key"] for r in missing[:5]])
        sys.exit("not complete: a release needs every string")
    if args.fill_english and any(r["hash"] not in english for r in missing):
        sys.exit("source_en/ is out of date: run `pixi run extract`")

    files |= build_fonts(chars)
    for path in sorted(config.FONTS.glob("OFL-*.txt")):  # the OFL travels with the fonts
        files[f"licences\\napoleon_tc\\{path.name.lower()}"] = path.read_bytes()
    config.PACK.parent.mkdir(exist_ok=True)
    config.PACK.write_bytes(packfile.build(files))
    print(f"{config.PACK.name}: {len(files)} files, {config.PACK.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
