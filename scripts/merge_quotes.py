#!/usr/bin/env python3
"""Merge the quote collections in data/sources/ into data/quotes_merged.json for the Kindles.

Same shape as public/quotes.json: {"HH:MM": [[quote, phrase, title, author, nsfw], ...]}.
Near-duplicates are collapsed, and quotes whose time phrase plainly names a different
minute are dropped (listed in data/dropped.txt).
"""
import collections
import csv
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "sources"
# Best-edited collections first: the first copy of a duplicate is the one kept.
ORDER = ["johannesne", "srosebattles", "cdmoro", "colechang", "elegantalchemist", "kapoorankush", "extras", "captconrado"]
MAX_LEN = 700
VAGUE = re.compile(r"\b(around|about|nearly|almost|just|shortly|before|after|soon|near|towards?|not quite|past)\b(?! \w+$)|almost|nearly|around|about|just|shortly", re.I)

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
NUM = {w: i for i, w in enumerate(ONES)} | {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "quarter": 15, "half": 30}
for t in ("twenty", "thirty", "forty", "fifty"):
    for i in range(1, 10):
        NUM[f"{t} {ONES[i]}"] = NUM[t] + i
        NUM[f"{ONES[i]} and {t}"] = NUM[t] + i
N = "(" + "|".join(sorted(NUM, key=len, reverse=True)) + r"|\d{1,2})"
num = lambda s: int(s) if s.isdigit() else NUM[s]


BLOCKED = [l[len("match:"):].strip().lower() for l in (ROOT / "data" / "blocked.txt").read_text(encoding="utf-8").splitlines()
           if l.startswith("match:")]


def clean(t):
    # Fancy "mathematical" italics have no glyphs in the clock's font.
    t = re.sub("[\U0001D400-\U0001D7FF]", lambda m: unicodedata.normalize("NFKC", m[0]), t)
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\u00a0", " ")
    t = re.sub(r"\s?\[\d+\]", "", t)   # footnote marks
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r" ?\n ?", "\n", t).strip()


CUT = []


def rows(name):
    with (SRC / f"{name}.csv").open(encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f, delimiter="|", quotechar='"') if name == "kapoorankush" else (l.rstrip("\r\n").split("|") for l in f)
        for p in reader:
            if len(p) < 5 or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", p[0]):
                continue
            if name == "cdmoro":
                if not p[-1].startswith("en"):
                    continue
                t, phrase, quote, title, author, flag = p[0], p[2], p[3], p[4], p[5], p[6].lower() == "false"
            elif name == "captconrado":
                if p[5] == "guess" or float(p[6] or 0) < 4:   # machine-mined: confident ones only
                    continue
                t, phrase, quote, title, author, flag = *p[:5], False
            else:
                t, phrase, quote, title, author = p[:5]
                flag = len(p) > 5 and p[5].strip().lower() in ("nsfw", "nswf", "yes")
            quote, phrase = clean(quote), clean(phrase)
            if not quote or "\ufffd" in quote or len(quote) > MAX_LEN or phrase.lower() not in quote.lower():
                continue
            # "twenty-|two minutes past two|" is 2:22, not 2:02.
            i = quote.lower().find(phrase.lower())
            if re.search(r"\b(twenty|thirty|forty|fifty)[-\u2010-\u2015 ]$", quote[:i], re.I) or (
                    phrase[0].isdigit() and re.search(r"\d[:.]?\Z", quote[:i])):
                CUT.append(f"{t} | {quote[max(0, i - 12):i + len(phrase)]} | {clean(title)} ({name})".replace("\n", " "))
                continue
            yield t, [quote, phrase, clean(title), clean(author), int(flag)]


def named_minutes(phrase):
    """Clock times a phrase plainly names, as minutes on a 12-hour dial; empty if unclear."""
    s = re.sub(r"[-\u2010-\u2015]", " ", phrase.lower()).replace("o'clock", "").replace("o\u2019clock", "")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\b(midnight|noon|midday)\b", "twelve", s)
    if re.search(r"\d/\d|third|or |in five", s):
        return set()
    if m := re.search(r"\b(\d{1,2})\s?[:.h]\s?(\d\d)\b", s):
        h, mi = int(m[1]), int(m[2])
        return {(h % 12) * 60 + mi} if h < 25 and mi < 60 else set()
    if m := re.search(rf"\b{N}(?: minutes?| mins?)?(?: and a half)? (past|after|to|before|of|till|til) {N}\b", s):
        a, b = num(m[1]), num(m[3])
        if not 1 <= b <= 24 or "half" in s and a != 30:
            return set()
        return {(b * 60 + (a if m[2] in ("past", "after") else -a)) % 720}
    return set()


AM_PM = re.compile(r"\b([ap]\.?\s?m\.?|morning|breakfast|dawn|day-?break|sunrise|forenoon|afternoon|evening|to-?night|night|midnight|noon|"
                   r"midday|dinner|supper|dusk|dark|sunset|sunshine|sun|moon|lunch\w*|luncheon|tea-?time)(?!\w)", re.I)


def either_half(q):
    """True when a quote reads just as well twelve hours away."""
    return not AM_PM.search(q[0]) and not re.search(r"\b(0\d|1[3-9]|2[0-4])\s?[:.h]?\s?\d\d\b|hours", q[1])


def main():
    by, total, dropped = collections.defaultdict(list), 0, []
    hits = collections.Counter()
    stats = {}
    for name in ORDER:
        new = 0
        for t, q in rows(name):
            total += 1
            if bad := next((b for b in BLOCKED if b in q[0].lower()), None):
                hits[bad] += 1
                continue
            toks = collections.Counter(re.findall(r"[a-z0-9]+", q[0].lower().replace("'", "").replace("\u2019", "")))
            n = sum(toks.values())
            dup = None
            for old, otoks, on in by[t]:
                if sum((toks & otoks).values()) >= 0.8 * min(n, on):   # one contains most of the other
                    dup = old
                    break
            if dup:
                dup[4] |= q[4]
                continue
            h, m = map(int, t.split(":"))
            named = named_minutes(q[1])
            if named and min(abs((x - h * 60 - m + 360) % 720 - 360) for x in named) > (10 if VAGUE.search(q[1]) else 1):
                dropped.append(f"{t} | {q[1]} | {q[2]} ({name})")
                continue
            by[t].append((q, toks, n))
            new += 1
        stats[name] = new
    out = {t: [x[0] for x in by[t]] for t in sorted(by) if by[t]}
    # Thin minutes borrow from the same clock time twelve hours away.
    own = {t: list(v) for t, v in out.items()}
    borrowed = 0
    for h in range(24):
        for m in range(60):
            t, other = f"{h:02d}:{m:02d}", f"{(h + 12) % 24:02d}:{m:02d}"
            have = own.get(t, [])
            seen = {re.sub(r"\W", "", q[0].lower())[:60] for q in have}
            extra = [q for q in own.get(other, []) if either_half(q) and re.sub(r"\W", "", q[0].lower())[:60] not in seen]
            extra = extra[:max(0, 4 - len(have))]
            if extra:
                out[t] = have + extra
                borrowed += len(extra)
    out = dict(sorted(out.items()))
    print("borrowed from twelve hours away:", borrowed)
    (ROOT / "data" / "quotes_merged.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (ROOT / "data" / "dropped.txt").write_text("\n".join(dropped + CUT) + "\n", encoding="utf-8")
    c = [len(out.get(f"{h:02d}:{m:02d}", [])) for h in range(24) for m in range(60)]
    print("new per source:", stats)
    print(f"{total} rows -> {sum(c)} quotes; {len(dropped)} dropped for a wrong time; nsfw {sum(q[4] for v in out.values() for q in v)}")
    print("block entries that matched nothing:", [b for b in BLOCKED if not hits[b]])
    print("minutes with 0/1/2/3/4+:", c.count(0), c.count(1), c.count(2), c.count(3), sum(x > 3 for x in c))


if __name__ == "__main__":
    sys.exit(main())
