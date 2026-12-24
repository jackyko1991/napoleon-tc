"""Add Chinese glyphs, rendered from an outline font, to a shipped CUF font.

The original Latin bitmaps, header and kerning table stay as they are; Chinese
glyphs are appended and the whole font is lowered to stay clear of the clip line. Each bitmap is em-1 px wide so the side bearings are part
of the bitmap: published parsers disagree on whether the engine advances by the
stored advance or by width + 1, and this makes both give one em.
"""
import unicodedata
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

import cuf

ZWSP = "\u200b"
TALL = "國鷹讀圖書龍爭戰"  # full-height characters used to find the ink top


def em_size(metrics: list[int]) -> int:
    """Chinese body size in px. metrics[2] is the nominal size; below 12 px is unreadable."""
    return max(metrics[2], 12)


def em_top(metrics: list[int], em: int) -> int:
    """Rows of the em box above the baseline, centring it on the Latin capitals."""
    return (metrics[1] + em + 1) // 2


def render(face: ImageFont.FreeTypeFont, char: str, em: int, top: int) -> cuf.Glyph:
    pad = 4
    canvas = Image.new("L", (em + 2 * pad, em + 2 * pad))
    # Chiron's em box runs from 0.88 em above to 0.12 em below its baseline.
    ImageDraw.Draw(canvas).text((pad, pad + round(em * 0.88)), char, fill=255, font=face, anchor="ls")
    box = canvas.getbbox()
    if box is None:  # e.g. the ideographic space
        return cuf.Glyph(0, em, em - 1, 1, bytes(em - 1))
    left = min(pad, box[0])
    right = max(left + em - 1, box[2])
    y0, y1 = box[1], box[3]
    bitmap = canvas.crop((left, y0, right, y1))
    return cuf.Glyph(top - (y0 - pad), right - left + 1, right - left, y1 - y0, bitmap.tobytes())


def is_punctuation(char: str) -> bool:
    return unicodedata.category(char)[0] in "PZS"


@lru_cache(maxsize=None)
def _load(ttf: Path, em: int):
    return ImageFont.truetype(str(ttf), em), frozenset(TTFont(ttf, lazy=True).getBestCmap())


# Close forms of the same character that a Japanese heading face has. Used only when the
# first font lacks the usual form, so that a heading keeps one style.
CLOSE_FORMS = dict(zip("說稅脫銳閱內產眾鄉彥絕查", "説税脱鋭閲内産衆郷彦絶査"))


def extend(font: cuf.Font, ttfs: list[Path], chars: set[str]) -> dict[str, list[str]]:
    """Add every char the font lacks, taking each from the first outline font that has it.

    Punctuation comes from the last font, so a Japanese display face does not
    bring its corner-aligned commas into Hong Kong text. Returns the characters
    each fallback supplied, by file name; "" lists those no font has.
    """
    em = em_size(font.metrics)
    top = em_top(font.metrics, em)
    fonts = [(p.name, *_load(p, em)) for p in ttfs]
    # The engine shows only metrics[1] rows above the first baseline, and changing that
    # header value has no effect (both measured in game 2026-12-23). So lower the whole
    # font, Latin included, until full-height Chinese characters fit under that line.
    clip = font.metrics[1]
    ink = max(render(face, c, em, top).top for _, face, cmap in fonts for c in TALL if ord(c) in cmap)
    shift = max(0, ink - clip)
    top -= shift
    # Keep Latin descenders inside the line box (metrics[10] rows high).
    tails = [g.top - g.height for c in "gjpqy" if (g := font.glyph(c))]
    latin_shift = min([shift] + [t - (clip - font.metrics[10]) for t in tails])
    for glyph in font.glyphs:
        if glyph.pixels:
            glyph.top -= max(0, latin_shift)
    report: dict[str, list[str]] = {}
    for char in sorted(chars):
        if ord(char) in font.charmap or ord(char) < 0x20:
            continue
        order = fonts[::-1] if is_punctuation(char) else fonts
        shape = char
        if ord(char) not in fonts[0][2] and ord(CLOSE_FORMS.get(char, char)) in fonts[0][2]:
            shape = CLOSE_FORMS[char]
        source = next((f for f in order if ord(shape) in f[2]), None)
        if source is None:
            report.setdefault("", []).append(char)
            continue
        if source is not fonts[0]:
            report.setdefault(source[0], []).append(char)
        glyph = render(source[1], shape, em, top)
        glyph.top = min(glyph.top, clip)
        font.add(char, glyph)
        font.metrics[9] = max(font.metrics[9], glyph.width)
        font.metrics[10] = max(font.metrics[10], glyph.height)
    # Chinese fills the em box, so the shipped line pitch (metrics[2] + 2 in game) is too
    # tight for body sizes. Which of these two fields sets it is still being tested.
    extra = max(0, em + 1 - font.metrics[2]) if font.metrics[2] < 18 else 0
    font.metrics[2] += extra
    font.metrics[10] += extra
    # The shipped U+200B has top 0 and still advances about 1 px in game; mark it as
    # having no bitmap, like the shipped control characters, so that it takes no space.
    font.add(ZWSP, cuf.Glyph(cuf.NO_BITMAP, 0, 0, 0))
    return report
