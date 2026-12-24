"""Fonts are generated from data/fonts.json, so these run without the game."""
import json

import pytest

import build
import config
import cuf
import fontgen

DATA = json.loads((config.DATA / "fonts.json").read_text(encoding="utf-8"))
TEXT = "國鷹讀一，。　Égypte"


@pytest.fixture(scope="module", params=["ingame_10", "ingame_14", "ingame_b_12", "frontend_24"])
def made(request):
    if not (config.FONTS / build.HEADING).exists():
        pytest.fail("run `pixi run fonts` first")
    spec = DATA["fonts"][request.param]
    data, report = build.make_font((spec, DATA["shared"], (build.SERIF, build.SANS), (build.BODY, build.HEADING), TEXT))
    assert "" not in report
    return spec, cuf.parse(data)


def test_every_character_has_a_glyph(made):
    assert all(made[1].glyph(c) for c in TEXT)


def test_nothing_is_clipped(made):
    font = made[1]
    drawn = [font.glyph(c) for c in "國鷹讀一gjpyH"]
    assert max(g.top for g in drawn) <= font.metrics[1]
    assert min(g.top - g.height for g in drawn) >= font.metrics[1] - font.metrics[10]


def test_capitals_match_the_shipped_height(made):
    spec, font = made
    assert spec["cap_height"] - 1 <= font.glyph("H").height <= spec["cap_height"]


def test_break_mark_takes_no_space(made):
    glyph = made[1].glyph(fontgen.ZWSP)
    assert (glyph.advance, glyph.width, glyph.height) == (0, 0, 0)


def test_spacing_table(made):
    font = made[1]
    assert len(font.kerning) == 4 + 350 * 350
    at = lambda a, b: font.kerning[4 + (ord(a) - 33) * 350 + ord(b) - 33]
    assert at("1", "8") == font.glyph("1").advance
    assert 0 < at("A", "V") <= font.glyph("A").advance


def test_figures_are_as_tall_as_capitals(made):
    font = made[1]
    assert all(font.glyph(c).height >= font.glyph("H").height - 1 for c in "0123456789")
