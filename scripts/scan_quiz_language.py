# -*- coding: utf-8 -*-
"""Read-only language scanner for the quiz bank (couple_quiz.json).

Checks every prompt and option in every language for grammatical and
formatting defects that the deck-level scanner does not cover.

    python scripts/scan_quiz_language.py [--lang ko]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "app", "src", "main", "assets", "content")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "pt"]

# (label, regex) — all derived from real corpus samples.
# pov_plural: 题干与选项必须从用户第一人称（我们/我）出发，不得把用户
# 放到旁观者位置（你们 / vocês / ustedes / you both）。
PATTERNS = {
    "en": [
        ("double_the", r"\bthe\s+the\b"),
        ("double_space", r"  +"),
        ("space_before_punct", r"\s+[,.?!]"),
        ("no_capital", r"^[a-z]"),
        ("your_your", r"\byour\s+your\b"),
        ("of_of", r"\bof\s+of\b"),
        ("pov_plural", r"\b(?:you both|you two|yourselves)\b"),
        ("empty", r"^\s*$"),
    ],
    "zh": [
        ("double_space", r"  +"),
        ("de_de", r"的[^，。！？、]{0,4}的[^，。！？、]{0,4}的[^，。！？、]{0,4}的"),
        ("fullwidth_q", r"[?？]{2,}"),
        ("mixed_bracket", r"[（(][^)）]*[）)]"),
        ("pov_plural", r"你们"),
        ("empty", r"^\s*$"),
    ],
    "zh_tw": [
        ("double_space", r"  +"),
        ("de_de", r"的[^，。！？、]{0,4}的[^，。！？、]{0,4}的[^，。！？、]{0,4}的"),
        ("simplified_leak", r"[这说国样时后动开关间无为对们个从]"),
        ("pov_plural", r"你們"),
        ("empty", r"^\s*$"),
    ],
    "ja": [
        ("double_space", r"  +"),
        ("fullwidth_q", r"[?？]{2,}"),
        ("pov_plural", r"あなた達|あなたたち"),
        ("empty", r"^\s*$"),
    ],
    "ko": [
        ("double_space", r"  +"),
        ("space_before_punct", r"\s+[,.?!]"),
        ("juseyo", r"거[을를]\s*(?:한|해|줘)"),
        ("particle_break", r"오후을|공간을 시작|방을 시작"),
        ("pov_plural", r"여러분|당신들"),
        ("empty", r"^\s*$"),
    ],
    "es": [
        ("double_space", r"  +"),
        ("space_before_punct", r"\s+[,.?!]"),
        ("contraction_wrong", r"\bde\s+el\b|\ba\s+el\b"),
        ("tu_el", r"\btu\s+(?:el|los)\b"),
        ("pov_plural", r"\b(?:ustedes|vosotros)\b"),
        ("empty", r"^\s*$"),
    ],
    "pt": [
        ("double_space", r"  +"),
        ("space_before_punct", r"\s+[,.?!]"),
        ("contraction_wrong", r"\bda\s+o\b|\bde\s+o\b|\bem\s+o\b"),
        ("pov_plural", r"\bvocês\b"),
        ("empty", r"^\s*$"),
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
        path = os.path.join(CONTENT, lang, "couple_quiz.json")
        if not os.path.isfile(path):
            continue
        data = json.loads(open(path, encoding="utf-8").read())
        counts = defaultdict(int)
        samples = defaultdict(list)
        for q in data["questions"]:
            texts = [q.get("prompt", "")] + list(q.get("options", []))
            for text in texts:
                for label, pattern in PATTERNS.get(lang, []):
                    if re.search(pattern, text):
                        counts[label] += 1
                        total += 1
                        if len(samples[label]) < 3:
                            samples[label].append((q["id"], text[:110]))
        if not counts:
            print(f"== {lang}: clean")
            continue
        print(f"== {lang}")
        for label, count in sorted(counts.items(), key=lambda kv: -kv[1]):
            print(f"  {count:5d}  {label}")
            for qid, text in samples[label]:
                print(f"         {qid}: {text}")
    print(f"\nTOTAL HITS: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
