"""Read the installed game and record what a build needs.

  source_en/<file>.tsv   English text (git-ignored: it belongs to the publisher)
  data/layout.tsv        file, key and hash of the English of every string, no text
  data/fonts.json        the measurements our fonts must match, no glyphs

The two data/ files are committed, so GitHub can build the pack without the game.
"""
import json
import re
import struct

import config
import cuf
import loc
import tables
from packfile import Pack

SKIP = ("console_", "editor_")  # developer fonts


def text_files() -> dict[str, bytes]:
    """The patch pack holds complete, newer copies of the text files in local_en.pack."""
    out = {}
    for name in ("local_en.pack", "local_en_patch.pack"):
        pack = Pack(config.game_data() / name)
        out |= {n: pack.read(n) for n in pack.entries if n.endswith(".loc")}
    return out


def font_spec(data: bytes) -> dict:
    font = cuf.parse(data)
    codes = sorted(font.charmap)
    if [font.charmap[c] for c in codes] != list(range(len(font.glyphs))):
        raise SystemExit("font glyphs are not in code order")
    blank = {c: font.glyph(chr(c)) for c in codes if not font.glyph(chr(c)).pixels}
    return {
        "metrics": font.metrics,
        "cap_height": font.glyph("H").height,
        "space": font.glyph(" ").advance,
        "pair_header": list(struct.unpack_from("<2H", font.kerning)),
        "codes": [c for c in codes if c not in blank],
        "blank": {c: [g.top, g.advance] for c, g in blank.items()},
    }


def main() -> None:
    layout = []
    for name, data in text_files().items():
        entries = loc.parse(data)
        if loc.dump(entries) != data:
            raise SystemExit(f"{name}: does not survive a round trip")
        short = name.rsplit("\\", 1)[-1].removesuffix(".loc")
        layout += [(short, e.key, tables.text_hash(e.text), e.flag) for e in entries]
        tables.write(config.SOURCE / f"{short}.tsv", ["key", "hash", "text"],
                     [(e.key, tables.text_hash(e.text), tables.flat(e.text)) for e in entries])
        print(f"{name}: {len(entries)} strings")
    tables.write(config.DATA / "layout.tsv", ["file", "key", "hash", "flag"], layout)

    pack, fonts = Pack(config.game_data() / "local_en.pack"), {}
    for name in pack.entries:
        base = re.sub(r"^font\\|\.cuf$", "", name)
        if name.endswith(".cuf") and not base.startswith(SKIP):
            fonts[base] = font_spec(pack.read(name))
    # Every font has the same characters, so store that list once.
    shared = {k: fonts["ingame_12"][k] for k in ("codes", "pair_header")}
    if any(f.pop("codes") != shared["codes"] or f.pop("pair_header") != shared["pair_header"] for f in fonts.values()):
        raise SystemExit("fonts do not share one character list")
    lines = ",\n".join(f"  {json.dumps(n)}: {json.dumps(f)}" for n, f in sorted(fonts.items()))
    (config.DATA / "fonts.json").write_text(
        f'{{"shared": {json.dumps(shared)},\n"fonts": {{\n{lines}\n}}}}\n', encoding="utf-8", newline="\n")
    print(f"{len(layout)} strings and {len(fonts)} fonts -> data/")


if __name__ == "__main__":
    main()
