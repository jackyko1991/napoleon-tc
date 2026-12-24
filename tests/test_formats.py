import pytest

import cuf
import loc
import packfile


def test_pack_round_trip(tmp_path):
    files = {"text\\ui.loc": b"abc", "font\\ingame_14.cuf": b"", "a.txt": b"xy"}
    path = tmp_path / "t.pack"
    path.write_bytes(packfile.build(files))
    pack = packfile.Pack(path)
    assert pack.type == packfile.MOVIE
    assert {n: pack.read(n) for n in pack.entries} == files


def test_loc_round_trip():
    entries = [loc.LocEntry("a", "拿破崙\n", 0), loc.LocEntry("b", "", 1)]
    assert loc.parse(loc.dump(entries)) == entries


def test_cuf_rejects_bad_glyphs():
    font = cuf.Font([0] * 11, {}, [])
    with pytest.raises(ValueError):
        font.add("\U00020000", cuf.Glyph(0, 0, 0, 0))
    with pytest.raises(ValueError):
        font.add("國", cuf.Glyph(0, 5, 2, 2, b"x"))
