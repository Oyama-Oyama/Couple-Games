#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quality audit for generated prop questions:
- Coercive / non-consensual phrasing patterns across all 8 languages
- Translationese / developer-style markers
- Duplicate or near-duplicate texts within a prop
- Cross-language identical text (placeholder detection)
"""
import json
import os
import sys
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(ROOT, "scripts", "prop_corpus")
LANGS = ["zh", "en", "es", "fr", "ja", "ko", "pt", "zh_tw"]

# Patterns that signal coercion / non-consensual or unsafe framing.
BAD_PATTERNS = {
    "en": [r"\bmust\b", r"\bforced?\b", r"\bpunish", r"\bcan't (?:move|escape)\b",
           r"\bnot allow", r"\bunconditionally\b", r"\bno choice\b", r"\bobedien"],
    "zh": [r"必须", r"强制", r"惩罚", r"不准主动", r"不许放下", r"无条件配合", r"无法逃脱", r"命令对方"],
    "zh_tw": [r"必須", r"強制", r"懲罰", r"不准主動", r"不許放下", r"無條件配合", r"無法逃脫", r"命令對方"],
    "ja": [r"しなければ", r"強制", r"罰", r"動けな", r"逃げられな", r"命令", r"絶対に"],
    "ko": [r"반드시", r"강제", r"벌칙", r"움직일 수 없", r"도망칠 수 없", r"명령"],
    "es": [r"\bdebes\b", r"\bforzad", r"\bcastigo\b", r"\bno puedes mover", r"\bobedece"],
    "fr": [r"\bdois\b", r"\bforc[ée]", r"\bpunition\b", r"\bne peux pas bouger", r"\bobéis"],
    "pt": [r"\bdeve[s]?\b", r"\bforçad", r"\bcastigo\b", r"\bnão consegue mover", r"\bobedeç"],
}

# Weak translationese markers (warn-only, not hard fail).
STILTED = {
    "en": [r"\butilize\b", r"\bcommence\b", r"\bterminate\b", r"\bproceed to\b"],
    "zh": [r"进行一个", r"执行操作", r"用户", r"道具 sensory"],
}


def main():
    failures = []
    warnings = []
    props = sorted(f[:-5] for f in os.listdir(CORPUS) if f.endswith(".json"))

    for prop in props:
        path = os.path.join(CORPUS, prop + ".json")
        with open(path, encoding="utf-8") as f:
            items = json.load(f)
        texts_by_lang = {lang: [q["texts"][lang] for q in items] for lang in LANGS}

        for lang in LANGS:
            for i, text in enumerate(texts_by_lang[lang]):
                for pat in BAD_PATTERNS[lang]:
                    if re.search(pat, text, re.IGNORECASE):
                        failures.append("%s[%02d][%s] coercion pattern /%s/: %s" % (prop, i + 1, lang, pat, text[:70]))
                for pat in STILTED.get(lang, []):
                    if re.search(pat, text, re.IGNORECASE):
                        warnings.append("%s[%02d][%s] stilted /%s/" % (prop, i + 1, lang, pat))

        # Duplicate texts inside a prop (Chinese source is canonical).
        zh = texts_by_lang["zh"]
        if len(set(zh)) != len(zh):
            failures.append("%s: duplicate Chinese texts" % prop)

        # Cross-language identical text (placeholder copy).
        en = texts_by_lang["en"]
        for lang in LANGS:
            if lang == "en" or lang == "zh":
                continue
            same = sum(1 for a, b in zip(texts_by_lang[lang], en) if a == b)
            if same > 0:
                failures.append("%s: %d texts identical to English in %s" % (prop, same, lang))

    if warnings:
        print("WARNINGS (%d):" % len(warnings))
        for w in warnings[:30]:
            print("  ?", w)

    if failures:
        print("QUALITY AUDIT FAILED (%d issues):" % len(failures))
        for f in failures[:80]:
            print("  -", f)
        sys.exit(1)

    print("QUALITY AUDIT OK: %d props reviewed, no coercion patterns or placeholders" % len(props))


if __name__ == "__main__":
    main()
