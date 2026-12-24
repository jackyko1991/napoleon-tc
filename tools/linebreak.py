"""Insert U+200B where Chinese text may wrap (confirmed in game: the engine breaks there)."""
import re

ZWSP = "\u200b"
NO_LINE_START = frozenset("，。、！？：；…‥」』）》〉】〕—”’．・〜～％%")
NO_LINE_END = frozenset("「『（《〈【〔“‘")
# Markup and placeholders stay whole: [[url="..."]], <br />, %+n, %S, ||
TOKEN = re.compile(r"\[\[.*?\]\]|<[^<>]*>|%%|%[-+0-9.]*[a-zA-Z]|\|\||.", re.S)


def is_cjk(char: str) -> bool:
    return len(char) == 1 and (0x2E80 <= ord(char) < 0xA000 or 0xF900 <= ord(char) < 0xFB00 or 0xFF00 <= ord(char) < 0xFFF0)


def add_breaks(text: str) -> str:
    out, prev = [], ""
    for unit in TOKEN.findall(text):
        if is_cjk(prev) and is_cjk(unit) and prev not in NO_LINE_END and unit not in NO_LINE_START:
            out.append(ZWSP)
        out.append(unit)
        prev = unit
    return "".join(out)
