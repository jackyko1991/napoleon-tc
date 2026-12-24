"""Draw the Western half of a CUF font from an open font, to the size of the game's own.

Only measurements of the shipped fonts are used (data/fonts.json); no glyph is copied.
"""
import struct
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

import cuf

PAIR_FIRST = 33  # the spacing table starts at "!": table[first - 33][second - 33]


@lru_cache(maxsize=None)
def coverage(path: Path) -> frozenset:
    return frozenset(TTFont(path, lazy=True).getBestCmap())


def fit(path: Path, cap_height: int) -> ImageFont.FreeTypeFont:
    """The largest size whose capital H is not taller than the shipped one."""
    size = cap_height
    while True:
        box = ImageFont.truetype(str(path), size + 1).getbbox("H", anchor="ls")
        if -box[1] > cap_height:
            return ImageFont.truetype(str(path), size)
        size += 1


def draw(face: ImageFont.FreeTypeFont, char: str) -> cuf.Glyph:
    advance = max(1, round(face.getlength(char)))
    x0, y0, x1, y1 = (int(v) for v in face.getbbox(char, anchor="ls"))
    if x1 <= x0 or y1 <= y0:
        return cuf.Glyph(cuf.NO_BITMAP, advance, 0, 0)
    canvas = Image.new("L", (x1 - min(x0, 0) + 2, y1 - y0))
    ImageDraw.Draw(canvas).text((-min(x0, 0), -y0), char, fill=255, font=face, anchor="ls")
    box = canvas.getbbox()
    if box is None:
        return cuf.Glyph(cuf.NO_BITMAP, advance, 0, 0)
    bitmap = canvas.crop((0, box[1], box[2], box[3]))  # keep the left side bearing
    return cuf.Glyph(-y0 - box[1], min(255, max(advance, 1)), *bitmap.size, bitmap.tobytes())


def base_font(spec: dict, shared: dict, paths: list[Path]) -> cuf.Font:
    faces = [(fit(p, spec["cap_height"]), coverage(p)) for p in paths]
    blank = {int(c): v for c, v in spec["blank"].items()}
    font, drawn = cuf.Font(list(spec["metrics"]), {}, []), {}
    for code in sorted({*shared["codes"], *blank}):
        if code in blank:
            top, advance = blank[code]
            glyph = cuf.Glyph(top, advance, 0, 0)
        else:
            face = next((f for f, cmap in faces if code in cmap), None)
            if face is None:
                continue  # an odd symbol that no text uses; the build checks every used character
            glyph, drawn[code] = draw(face, chr(code)), face
        font.add(chr(code), glyph)
    count, second = shared["pair_header"]
    table = bytearray(count * count)
    for i in range(count):
        a = i + PAIR_FIRST
        plain = font.glyph(chr(a)).advance if a in font.charmap else spec["space"]
        for j in range(count):
            b = j + PAIR_FIRST
            step = plain
            if a in drawn and drawn.get(b) is drawn[a] and a < 0x180 and b < 0x180 and chr(a).isalpha() and chr(b).isalpha():
                step = round(kerned(drawn[a], chr(a), chr(b)))
            table[i * count + j] = max(0, min(255, step))
    font.kerning = struct.pack("<2H", count, second) + bytes(table)
    return font


def kerned(face: ImageFont.FreeTypeFont, a: str, b: str) -> float:
    return face.getlength(a + b) - face.getlength(b)
