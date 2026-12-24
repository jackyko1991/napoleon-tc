"""Read and write CUF0 bitmap fonts.

Layout follows the published parsers in RPFM (rpfm_lib/src/files/font),
MrJox/warscape_community_editor (wce_ui_model/src/cuf.rs) and DenseCow's
FONT_FORMAT.md. `top` == -128 marks a glyph without a bitmap.
"""
import struct
from dataclasses import dataclass, field

HEADER = struct.Struct("<4s11hHI")
CODES = 65536
UNMAPPED = 0xFFFF
NO_BITMAP = -128


@dataclass
class Glyph:
    top: int
    advance: int
    width: int
    height: int
    pixels: bytes = b""
    zero_offset: bool = True  # shipped fonts store 0 or the running offset for empty glyphs


@dataclass
class Font:
    metrics: list[int]                      # header h[0..10]
    charmap: dict[int, int]                 # code point -> glyph index
    glyphs: list[Glyph]
    kerning: bytes = field(default=b"")     # raw block, including its 4 byte header

    def glyph(self, char: str) -> Glyph | None:
        index = self.charmap.get(ord(char))
        return None if index is None else self.glyphs[index]

    def add(self, char: str, glyph: Glyph) -> None:
        if len(char) != 1 or ord(char) >= CODES:
            raise ValueError(f"{char!r} is not a single BMP character")
        if len(glyph.pixels) != glyph.width * glyph.height:
            raise ValueError("bitmap size does not match glyph dimensions")
        if ord(char) in self.charmap:
            self.glyphs[self.charmap[ord(char)]] = glyph
        else:
            self.charmap[ord(char)] = len(self.glyphs)
            self.glyphs.append(glyph)


def parse(data: bytes) -> Font:
    magic, *metrics, count, pixel_size = HEADER.unpack_from(data)
    if magic != b"CUF0":
        raise ValueError(f"expected CUF0, found {magic!r}")
    pos = HEADER.size
    charmap = {c: g for c, g in enumerate(struct.unpack_from(f"<{CODES}H", data, pos)) if g != UNMAPPED}
    pos += CODES * 2
    dims = [struct.unpack_from("<b3B", data, pos + i * 4) for i in range(count)]
    pos += count * 4
    offsets = struct.unpack_from(f"<{count}I", data, pos)
    pos += count * 4
    pixels = data[pos:pos + pixel_size]
    glyphs = [Glyph(t, a, w, h, pixels[o:o + w * h], o == 0) for (t, a, w, h), o in zip(dims, offsets)]
    return Font(metrics, charmap, glyphs, data[pos + pixel_size:])


def dump(font: Font) -> bytes:
    if len(font.glyphs) >= UNMAPPED:
        raise ValueError("too many glyphs")
    table = [UNMAPPED] * CODES
    for code, index in font.charmap.items():
        table[code] = index
    offsets, pixels = [], bytearray()
    for g in font.glyphs:
        offsets.append(0 if g.zero_offset and not g.pixels else len(pixels))
        pixels += g.pixels
    return b"".join((
        HEADER.pack(b"CUF0", *font.metrics, len(font.glyphs), len(pixels)),
        struct.pack(f"<{CODES}H", *table),
        b"".join(struct.pack("<b3B", g.top, g.advance, g.width, g.height) for g in font.glyphs),
        struct.pack(f"<{len(offsets)}I", *offsets),
        bytes(pixels), font.kerning,
    ))
