#!/usr/bin/env python3
"""Turn data/litclock_annotated.csv into public/quotes.json.

Output shape: {"HH:MM": [[quote, time_phrase, title, author, nsfw], ...], ...}
`quote` is plain text with "\n" for line breaks (the CSV uses <br/>).
"""
import csv
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "litclock_annotated.csv"
OUT = ROOT / "public" / "quotes.json"


def clean(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def main() -> None:
    by_minute: dict[str, list] = {}
    with SRC.open(encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="|", quoting=csv.QUOTE_NONE):
            if len(row) != 6:
                continue
            time, phrase, quote, title, author, rating = row
            nsfw = 1 if rating.strip().lower() in ("nsfw", "nswf") else 0
            by_minute.setdefault(time, []).append(
                [clean(quote), clean(phrase), clean(title), clean(author), nsfw]
            )
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(by_minute, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total = sum(len(v) for v in by_minute.values())
    print(f"{total} quotes across {len(by_minute)} minutes -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
