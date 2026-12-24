import re

import build
import config
import tables

LAYOUT = tables.read(config.DATA / "layout.tsv")
STORE = tables.read(build.STORE)


def test_repository_holds_no_english():
    assert set(LAYOUT[0]) == {"file", "key", "hash", "flag"}
    assert set(STORE[0]) == {"hash", "context", "zh"}


def test_store_is_clean():
    hashes = [r["hash"] for r in STORE]
    assert len(set(hashes)) == len(hashes)
    assert set(hashes) <= {r["hash"] for r in LAYOUT}
    assert all(r["zh"] for r in STORE)
    assert not [r for r in STORE if re.search("[裡爲啓羣臺衛\u200b]", r["zh"])]


def test_missing_strings_are_reported():
    rows = [{"file": "ui", "key": k, "hash": h, "flag": "0"} for k, h in (("a", "1"), ("b", "2"), ("c", build.EMPTY))]
    files, chars, missing = build.translate(rows, {"1": "選項"}, {}, {})
    assert [r["key"] for r in missing] == ["b"]
    assert "選" in chars and list(files) == ["text\\ui.loc"]


def test_overrides_name_real_strings():
    rows = tables.read(build.OVERRIDES)
    assert {(r["file"], r["key"]) for r in rows} <= {(r["file"], r["key"]) for r in LAYOUT}
    assert all(r["zh"] for r in rows)
