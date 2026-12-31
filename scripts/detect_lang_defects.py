# -*- coding: utf-8 -*-
"""Read-only detector for language-level grammar defects in the built decks.

The patterns here are all derived from real corpus samples, not guesses.
Run:  python scripts/detect_lang_defects.py [--json]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "app", "src", "main", "assets", "content")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "pt"]

# --------------------------------------------------------------------------
# Per-language defect patterns. Each entry is (label, regex).
# --------------------------------------------------------------------------
PATTERNS = {
    "ko": [
        ("double_particle_e", r"[을를]에"),
        ("double_particle_subject", r"이이|가이|은는|는은|이은"),
        ("nominalised_verb", r"(?:것|거)[을를]\s*(?:한|해|줘|봐|했)"),
        ("nominalised_copula", r"(?:것|거)[이가]\s*(?:된|돼|된다|이라)"),
        ("noun_participle", r"[을를]\s+한\s+뒤"),
        ("double_ne", r"내\s+내"),
        ("double_eun", r"[을를]으로"),
        ("eung_deung", r"을\s*한\s*다음"),
    ],
    "pt": [
        ("infin_after_eu", r"\b(?:quando|se|se eu|ao)\s+(?:dizer|fazer|beijar|segurar|traçar|respirar|olhar|falar|chamar|pedir|afastar)\b"),
        ("infinitive_subject", r"^eu\s+(?:dizer|fazer|beijar|segurar|traçar|respirar|olhar|falar|chamar|pedir|afastar)\b"),
        ("lower_start_dare", r"^(?:dizer|beijar|olhar|fazer|segurar|traçar|respirar|chamar|pedir|afastar)\b"),
        ("contraction_wrong", r"\bda\s+o\b|\bde\s+o\b|\bà\s+o\b|\bem\s+o\b|\bda\s+a\b|\bde\s+a\b"),
        ("seu_touch_a", r"\bseu\s+(?:dizer|fazer|beijar|segurar)\b"),
    ],
    "es": [
        ("lower_start_dare", r"^(?:digas|beses|respires|recorras|tomes|me\s+apartes|me\s+pidas|dices|contienes|te\s+acercas|entreabres|te\s+pones|te\s+dejas|extiendes|dime)\b"),
        ("contraction_wrong", r"\bde\s+el\b|\ba\s+el\b"),
        ("tu_el", r"\btu\s+el\b|\btu\s+los\b"),
    ],
    "ja": [],
    "zh": [
        ("de_de", r"的[^，。！？、]{0,4}的[^，。！？、]{0,4}的[^，。！？、]{0,4}的"),
        ("le_ge", r"了[^，。！？]{0,4}了"),
        ("zhe_me", r"这每|那每"),
    ],
    "zh_tw": [
        ("de_de", r"的[^，。！？、]{0,4}的[^，。！？、]{0,4}的[^，。！？、]{0,4}的"),
        ("le_ge", r"了[^，。！？]{0,4}了"),
    ],
    "en": [
        ("double_the", r"\bthe\s+the\b"),
        ("your_your", r"\byour\s+your\b"),
    ],
}


def iter_strings(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from iter_strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_strings(value)
    elif isinstance(node, str):
        yield node


def main() -> int:
    as_json = "--json" in sys.argv
    total = 0
    summary = defaultdict(lambda: defaultdict(int))
    samples = defaultdict(list)
    for lang in LANGS:
        deck_path = os.path.join(CONTENT, lang, "decks.json")
        if not os.path.isfile(deck_path):
            continue
        data = json.loads(open(deck_path, encoding="utf-8").read())
        cards = [c for dk in data["decks"] for c in dk["cards"]]
        for label, pattern in PATTERNS.get(lang, []):
            rx = re.compile(pattern)
            for card in cards:
                if rx.search(card["text"]):
                    summary[lang][label] += 1
                    total += 1
                    if len(samples[(lang, label)]) < 3:
                        samples[(lang, label)].append((card["id"], card["text"][:110]))
    if as_json:
        print(json.dumps({
            "total": total,
            "summary": {k: dict(v) for k, v in summary.items()},
            "samples": {f"{k[0]}|{k[1]}": v for k, v in samples.items()},
        }, ensure_ascii=False, indent=2))
        return 0
    for lang in LANGS:
        if not summary.get(lang):
            continue
        print(f"== {lang}")
        for label, count in sorted(summary[lang].items(), key=lambda kv: -kv[1]):
            print(f"  {count:5d}  {label}")
            for cid, text in samples[(lang, label)]:
                print(f"         {cid}: {text}")
    print(f"\nTOTAL HITS: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
