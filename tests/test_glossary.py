import csv
import re

import pytest

import config


@pytest.mark.parametrize("name", ["french.csv", "terms.csv"])
def test_glossary(name):
    with open(config.ROOT / "glossary" / name, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    english = [r["英文"] for r in rows]
    assert len(set(english)) == len(english)
    assert all(r["中文"] and r["狀態"] in {"已鎖定", "待鎖定", "請確認"} for r in rows)
    assert not [r["中文"] for r in rows if re.search("[裡爲啓羣臺衛]", r["中文"])]
