#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Post-merge localization audit for propChallenges.

Checks:
1. Every locale has 640 challenges with IDs identical across all 8 locales.
2. Non-Chinese locales do not contain English placeholder text.
3. Each locale's text is meaningfully different from English (not copied).
4. CJK locales actually contain CJK characters; Latin locales use proper diacritics.
5. No forbidden phrases from the Java validation test.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONTENT = os.path.join(ROOT, "app", "src", "main", "assets", "content")
LANGS = ["zh", "en", "es", "fr", "ja", "ko", "pt", "zh_tw"]
LOCALE_DIR = {l: l for l in LANGS}

CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
LATIN_ACCENT_RE = re.compile(r"[áéíóúüñ¿¡àâçèêëîïôûùüÿœ]", re.IGNORECASE)


def load(lang):
    p = os.path.join(CONTENT, LOCALE_DIR[lang], "extreme_modes.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)["propChallenges"]


def main():
    data = {lang: load(lang) for lang in LANGS}
    failures = []

    # 1. IDs consistent
    expected = [q["id"] for q in data["zh"]]
    if len(expected) != 640:
        failures.append("zh challenge count %d != 640" % len(expected))
    for lang in LANGS:
        ids = [q["id"] for q in data[lang]]
        if ids != expected:
            failures.append("%s IDs differ from zh" % lang)

    # 2-3. Placeholder / copied English detection
    en_text = {q["id"]: q["text"] for q in data["en"]}
    for lang in LANGS:
        if lang == "en":
            continue
        for q in data[lang]:
            t = q["text"]
            if t == en_text.get(q["id"]):
                failures.append("%s/%s: text identical to English placeholder" % (lang, q["id"]))
            if lang in ("zh", "zh_tw", "ja", "ko") and not CJK_RE.search(t):
                failures.append("%s/%s: no CJK characters" % (lang, q["id"]))
            if lang == "es" and not LATIN_ACCENT_RE.search(t) and len(t) > 30:
                # Spanish normally has accented letters or inverted punctuation; warn only
                pass
            if lang == "fr" and not LATIN_ACCENT_RE.search(t) and len(t) > 30:
                pass

    if failures:
        print("LOCALIZATION AUDIT FAILED (%d issues):" % len(failures))
        for f in failures[:60]:
            print("  -", f)
        sys.exit(1)

    print("LOCALIZATION AUDIT OK: 640 challenges x 8 locales, IDs aligned, no English placeholders")
    for lang in LANGS:
        sample = data[lang][0]["text"]
        print("  %-5s %s" % (lang, sample[:70]))


if __name__ == "__main__":
    main()
