# -*- coding: utf-8 -*-
"""Read-only defect scanner for closer / deck copy across all 7 languages.

Catches the objective defect classes that grammar-only scanners miss:

  * nonsense slot words (seam / 缝线 / costura / 솔기 ... used as a body or
    garment attribute of the partner),
  * sentence fragments produced by adverbial-only templates
    ("Slowly, even though you want to rush." / "慢慢地，即使你想快点。"),
  * machine-translation calques ("什么时候，提到你的贴近" for "When you think
    about your closeness"), duplicated particles, leaked Hangul in Japanese,
  * second-person-plural perspective breaks inside first-person cards.

    python scripts/scan_closer_defects.py [--lang zh]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "app", "src", "main", "assets", "content")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "pt"]
DECK_ID = "deck_closer"

# (label, regex, scope) — scope "closer" or "all"
# Every rule is derived from a real corpus defect; no broad guesses.
PATTERNS = {
    "en": [
        ("nonsense_slot", r"\b(?:your\s+(?:seam|hem)|the\s+seam)\b", "all"),
        ("abstract_slot", r"\byour closeness\b", "all"),
        ("fragment_pace", r", even though you want to rush\s*$", "all"),
        ("pov_plural", r"\b(?:you two|yourselves)\b", "closer"),
        ("lower_start", r"^[a-z]", "all"),
    ],
    "zh": [
        ("nonsense_slot", r"缝线|解开衣摆|脱下衣摆", "all"),
        ("abstract_slot", r"你的贴近", "all"),
        ("mt_calque", r"什么时候，提到", "all"),
        ("fragment_pace", r"^[^，。？！]{0,12}，即使", "all"),
        ("dup_particle", r"地地|一个一个|一种一个|你的你的|的的", "all"),
        ("pov_plural", r"你们", "closer"),
    ],
    "zh_tw": [
        ("nonsense_slot", r"縫線|解開衣襬|脫下衣襬", "all"),
        ("abstract_slot", r"你的貼近", "all"),
        ("mt_calque", r"什麼時候，提到", "all"),
        ("fragment_pace", r"^[^，。？！]{0,12}，即使", "all"),
        ("dup_particle", r"地地|一個一個|一種一個|你的你的|的的", "all"),
        ("pov_plural", r"你們", "closer"),
    ],
    "ja": [
        ("nonsense_slot", r"縫い目", "all"),
        ("abstract_slot", r"あなたの密着", "all"),
        ("korean_leak", r"[가-힣]", "all"),
        ("pov_plural", r"あなた達|あなたたち", "closer"),
    ],
    "ko": [
        ("nonsense_slot", r"솔기", "all"),
        ("abstract_slot", r"네 밀착", "all"),
        ("pov_plural", r"여러분", "closer"),
    ],
    "es": [
        ("nonsense_slot", r"\b(?:tu|su)\s+(?:costura|dobladillo)\b", "all"),
        ("abstract_slot", r"\btu intimidad\b", "all"),
        ("fragment_pace", r"^[^,;:]{1,24}, aunque quieras apresurarte\s*$", "all"),
        ("pov_plural", r"\b(?:ustedes|vosotros)\b", "closer"),
    ],
    "pt": [
        ("nonsense_slot", r"\b(?:seu|sua)\s+(?:costura|barra)\b", "all"),
        ("abstract_slot", r"\b(?:seu|sua)\s+proximidade\b", "all"),
        ("fragment_pace", r"^[^,;:]{1,24}, mesmo querendo apressar\s*$", "all"),
        ("pov_plural", r"\bvocês\b", "closer"),
    ],
}


def main() -> int:
    only = None
    if "--lang" in sys.argv:
        only = sys.argv[sys.argv.index("--lang") + 1]
    total = 0
    for lang in LANGS:
        if only and lang != only:
            continue
        path = os.path.join(CONTENT, lang, "decks.json")
        if not os.path.isfile(path):
            continue
        root = json.load(open(path, encoding="utf-8"))
        counts = defaultdict(int)
        samples = defaultdict(list)
        for deck in root["decks"]:
            is_closer = deck.get("id") == DECK_ID
            for card in deck["cards"]:
                text = card.get("text", "")
                for label, pattern, scope in PATTERNS[lang]:
                    if scope == "closer" and not is_closer:
                        continue
                    if re.search(pattern, text):
                        counts[label] += 1
                        total += 1
                        if len(samples[label]) < 3:
                            samples[label].append((card["id"], text[:110]))
        if not counts:
            print(f"== {lang}: clean")
            continue
        print(f"== {lang}")
        for label, count in sorted(counts.items(), key=lambda kv: -kv[1]):
            print(f"  {count:5d}  {label}")
            for cid, text in samples[label]:
                print(f"         {cid}: {text}")
    print(f"\nTOTAL HITS: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
