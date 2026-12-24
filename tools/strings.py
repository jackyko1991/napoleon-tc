"""Translation batches: glossary autofill, checks and merging. Needs source_en/ (pixi run extract).

  strings.py make            write the untranslated strings to build/tr/in/NN.tsv (names: nNN.tsv)
  strings.py terms NN        glossary terms that occur in batch NN
  strings.py check NN        check build/tr/out/NN*.tsv against its batch
  strings.py merge           merge finished batches and exact glossary matches into translations/strings.tsv
  strings.py find TEXT       how an English phrase has been translated so far

A batch line is number, context, English; an answer line is number, Chinese.
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from functools import cache

import config
import tables

STORE = config.ROOT / "translations" / "strings.tsv"
WORK = config.ROOT / "build" / "tr"
GLOSSARY = config.ROOT / "glossary"
BATCH_WORDS, BATCH_NAMES = 12000, 1500

# Tables whose texts belong together, in the order in which they are batched. Other tables follow.
ORDER = """advice_levels unit_description unit_class unit_info unit_regiment units_ building_ technologies_ diplomacy_
diplomacy message_ mission_ events_ incidents dilemmas start_pos campaigns_ character_trait ancillaries_ agent_
historical_ quotes_ battle_script battles_ famous_ subtitles_ effects_ campaign_map public_order random_loc
achievements_ ui""".split()
NAMES = ("names_name", "names_forts", "names_royalty", "ship_names")

TOKEN = re.compile(r"\[\[.*?\]\]|<[^<>]*>|%[-+]?[\d.]*n%%?|%%|%[-+]?[\d.]*[a-zA-Z]|\|\||⏎|⇥")
JUNK = re.compile(r"\s*(placeholder\b.*|.*\bREPLACE_ME\b.*|DO NOT TRANSLATE.*)", re.I)
BAD = re.compile("[裡爲啓羣臺衛国学会战发门阵队艺传统举变树乡车长马鸟鱼龙黄齐齿龟说这个么们\u200b]")
HALF = re.compile(r"[\u4e00-\u9fff][,;!?]|[\u4e00-\u9fff]:(?!\w)|[\"“”‘’]")
HAN = re.compile(r"[\u4e00-\u9fff]")
CATEGORY = [  # table -> glossary categories to prefer when one English term has several translations
    (r"campaign_map_towns|settlements", ("城鎮", "首府")), (r"regions_sea", ("海域",)), (r"regions", ("地區",)),
    (r"factions", ("勢力", "叛軍")), (r"building", ("建築",)), (r"technolog", ("科技",)), (r"^unit", ("兵種",)),
    (r"ministerial", ("官職",)), (r"battles", ("戰役",)), (r"agent", ("幹員",)),
]


@cache
def terms() -> list[dict]:
    out = []
    for name in ("french.csv", "terms.csv"):
        with open(GLOSSARY / name, encoding="utf-8-sig", newline="") as fh:
            out += [{"cat": r["類別"], "en": r["英文"], "zh": r["中文"]} for r in csv.DictReader(fh)]
    return out


@cache
def lookup() -> dict[str, list[dict]]:
    out = defaultdict(list)
    for t in terms():
        out[t["en"]].append(t)
    return out


def from_glossary(key: str, text: str) -> str | None:
    """The translation of a text that is exactly one glossary term, unless it is ambiguous."""
    found = lookup().get(text.strip(), [])
    for pattern, cats in CATEGORY:
        if re.match(pattern, key):
            found = [t for t in found if t["cat"].startswith(cats)] or found
    return found[0]["zh"] if len({t["zh"] for t in found}) == 1 else None


def automatic(key: str, text: str) -> str | None:
    plain = TOKEN.sub("", text)
    if not re.search(r"[^\W\d_]{2}", plain):  # figures, symbols, single letters
        return text
    if JUNK.fullmatch(text):
        return "（未使用）"
    # A person called Paris or a ship called Vienna is not the place, so names are translated by hand.
    return None if key.startswith(NAMES) else from_glossary(key, text)


def problems(en: str, zh: str) -> list[str]:
    if not zh.strip():
        return ["empty"]
    out = []
    want, got = (Counter(TOKEN.findall(re.sub(r"\s*\|\|\s*", "||", t))) for t in (en, zh))
    if want != got:
        out.append(f"tokens differ: {dict(want - got)} missing, {dict(got - want)} extra")
    plain = TOKEN.sub("", zh)
    if bad := set(BAD.findall(plain)):
        out.append(f"variant or simplified characters: {' '.join(map(ascii, bad))} {''.join(bad)}")
    if m := HALF.search(plain):
        out.append(f"half-width or Western punctuation near {m[0]!r}")
    if not HAN.search(zh) and re.search(r"[^\W\d_]{4}", TOKEN.sub("", en)):
        out.append("no Chinese")
    return out


def source() -> dict[str, tuple[str, str]]:
    """hash -> (key, English) of every different text. A text used as a name and elsewhere counts as the latter."""
    out = {}
    for name in ("ui", "localisation"):
        for r in tables.read(config.SOURCE / f"{name}.tsv"):
            if r["text"]:
                key = r["key"] if name == "localisation" else f"ui_{r['key']}"
                if r["hash"] not in out or out[r["hash"]][0].startswith(NAMES) and not key.startswith(NAMES):
                    out[r["hash"]] = (key, r["text"])
    return out


def load_store() -> dict[str, dict]:
    return {r["hash"]: r for r in tables.read(STORE)} if STORE.exists() else {}


def rank(item: tuple) -> int:
    return next((i for i, p in enumerate(ORDER) if item[1].startswith(p)), len(ORDER))


def split(todo: list[tuple], limit: int, size) -> list[list[tuple]]:
    out, used = [[]], 0
    for item in todo:
        if used + size(item) > limit and out[-1]:
            out.append([])
            used = 0
        out[-1].append(item)
        used += size(item)
    return [b for b in out if b]


def make() -> None:
    if any((WORK / "out").glob("*.tsv")):
        sys.exit("build/tr/out has answers for the present batches: merge them, then move them away")
    store, todo, names, auto = load_store(), [], [], 0
    for h, (key, text) in source().items():
        if h in store:
            continue
        if automatic(key, text) is not None:
            auto += 1
        else:
            (names if key.startswith(NAMES) else todo).append((h, key, text))
    todo.sort(key=rank)
    names.sort(key=lambda i: re.sub(r"[^a-z_].*", "", i[1]))  # keeps each nation's names together
    batches = {f"{i:02}": b for i, b in enumerate(split(todo, BATCH_WORDS, lambda i: len(i[2].split()) + 2), 1)}
    batches |= {f"n{i:02}": b for i, b in enumerate(split(names, BATCH_NAMES, lambda i: 1), 1)}
    (WORK / "in").mkdir(parents=True, exist_ok=True)
    (WORK / "out").mkdir(exist_ok=True)
    for old in (WORK / "in").glob("*.tsv"):
        old.unlink()
    for name, batch in batches.items():
        tables.write(WORK / "in" / f"{name}.tsv", ["n", "hash", "context", "text"],
                     [(n, h, re.sub(r"\s", "", key), text) for n, (h, key, text) in enumerate(batch, 1)])
        kinds = Counter("_".join(b[1].split("_")[:2]) for b in batch)
        print(f"{name}: {len(batch)} strings, {sum(len(b[2].split()) for b in batch)} words", dict(kinds.most_common(4)))
    print(f"{len(store)} done, {auto} automatic, {len(todo)} texts and {len(names)} names to translate")


def read_in(name: str) -> dict[str, dict]:
    return {r["n"]: r for r in tables.read(WORK / "in" / f"{name}.tsv")}


def read_out(name: str) -> tuple[dict[str, str], list[str]]:
    out, bad = {}, []
    for path in sorted((WORK / "out").glob(f"{name}*.tsv")):
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").split("\n"), 1):
            number, tab, zh = line.partition("\t")
            if not line.strip():
                continue
            if not tab or not number.isdigit() or "\t" in zh:
                bad.append(f"{path.name}:{i}: expected number<TAB>translation")
            elif number in out:
                bad.append(f"{path.name}:{i}: {number} is answered twice")
            else:
                out[number] = zh.strip()
    return out, bad


def check(name: str) -> int:
    batch, (done, errors) = read_in(name), read_out(name)
    for n, row in batch.items():
        errors += [f"{n}: {p}" for p in (problems(row["text"], done[n]) if n in done else ["missing"])]
    errors += [f"{n}: no such number" for n in done if n not in batch]
    print("\n".join(errors[:60]))
    print(f"batch {name}: {len(done)}/{len(batch)} done, {len(errors)} problems")
    return len(errors)


def merge() -> None:
    store, english = load_store(), source()
    before = len(store)
    for h, (key, text) in english.items():
        if h not in store and (zh := automatic(key, text)) is not None:
            store[h] = {"hash": h, "context": key, "zh": zh}
    for path in sorted((WORK / "in").glob("*.tsv")):
        done, _ = read_out(path.stem)
        for n, row in read_in(path.stem).items():
            if n in done and not problems(row["text"], done[n]):
                store[row["hash"]] = {"hash": row["hash"], "context": row["context"], "zh": done[n]}
    tables.write(STORE, ["hash", "context", "zh"], [(r["hash"], r["context"], r["zh"]) for r in store.values()])
    print(f"{len(store)} of {len(english)} strings translated, {len(store) - before} new")


def show_terms(name: str) -> None:
    text = "\n".join(r["text"] for r in read_in(name).values()).lower()
    words, seen = set(re.findall(r"[^\W\d_]+", text)), defaultdict(dict)
    for t in terms():
        en = t["en"].lower()
        if set(re.findall(r"[^\W\d_]+", en)) <= words and re.search(rf"(?<!\w){re.escape(en)}", text):
            seen[t["cat"]][t["en"]] = t["zh"]
    for cat, pairs in seen.items():
        print(f"[{cat}] " + "; ".join(f"{e}={z}" for e, z in pairs.items()))


def find(*words: str) -> None:
    phrase, store = " ".join(words).lower(), load_store()
    rows = [(text, store[h]["zh"]) for h, (_, text) in source().items() if h in store and phrase in text.lower()]
    for en, zh in sorted(rows, key=lambda r: len(r[0]))[:15]:
        print(f"{en[:220]}\n  => {zh[:200]}")


if __name__ == "__main__":
    command, *args = sys.argv[1:] or [""]
    if command == "check":
        sys.exit(bool(check(args[0])))
    commands = {"make": make, "merge": merge, "terms": show_terms, "find": find}
    if command not in commands:
        sys.exit(__doc__)
    commands[command](*args)
