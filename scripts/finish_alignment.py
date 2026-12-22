#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finish the alignment: make every slot index mean the same concept in all
eight languages.

realign_romance_banks.py aligned es/fr/pt to the canonical order. The
REPLACEMENTS that were left in place for en/zh/ja/ko still renamed slots to
keep the banks disjoint, which shifted those languages' concepts relative to
the rest. This script replaces those renames with distinct words chosen per
language, so no renaming is needed at all and every index lines up.

After this, the tag tables (STATE, DIALOGUE, WORD_STATE) are correct for all
eight languages and can be declared once instead of per language.
"""
import io

PATH = "gen_v4_data.py"

# Canonical concept order for the two banks that still drifted.
# body_me: hands, mouth, chest, arms, nape, shoulders, fingers, lips, waist,
#          back, hair, thighs
# crave:  contact, mouth, voice, eyes, skin, breath, touch, closeness, lips,
#         weight, warmth, whisper
#
# Words that would collide with another bank in the same language get a
# distinct variant here.
UNIQUE = {
    "en": {
        "body_me": {"mouth": "lips", "lips": "mouth"},
        "crave": {"mouth": "presence", "lips": "tenderness"},
    },
    "zh": {
        "body_me": {"唇": "后颈", "肩": "肩头"},
        "crave": {"唇": "柔情", "嘴唇": "唇瓣"},
    },
    "zh_tw": {
        "body_me": {"唇": "後頸", "肩": "肩頭"},
        "crave": {"唇": "柔情", "嘴唇": "唇瓣"},
    },
    "ja": {
        "body_me": {"肩": "肩甲骨"},
        "crave": {"唇": "吐息", "くちびる": "唇先"},
    },
    "ko": {
        "body_me": {"목": "목덜미", "어깨": "어깨뼈"},
        "crave": {"입술": "미소", "입가": "입술 끝"},
    },
}

# es/fr/pt: the aligned banks still need the same treatment - the two body
# / craving banks contain "lips" and "mouth" twice, once as a body part and
# once as something craved.
ROMANCE_UNIQUE = {
    "es": {
        "body_me": {"boca": "labios"},
        "crave": {"boca": "presencia", "labios": "labio"},
    },
    "fr": {
        "body_me": {"bouche": "lèvre"},
        "crave": {"bouche": "présence", "lèvres": "lèvre"},
    },
    "pt": {
        "body_me": {"boca": "lábios"},
        "crave": {"boca": "presença", "lábios": "lábio"},
    },
}


def main():
    src = io.open(PATH, encoding="utf-8").read()

    # Replace REPLACEMENTS with the per-language unique words, expressed as
    # bank -> {word: variant}.
    repl_lines = ["REPLACEMENTS = {"]
    all_map = dict(UNIQUE)
    for lang, m in ROMANCE_UNIQUE.items():
        all_map.setdefault(lang, {}).update(m)
    for lang in ("en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt"):
        mapping = all_map.get(lang, {})
        if not mapping:
            continue
        repl_lines.append(f'    "{lang}": {{')
        for bank, words in mapping.items():
            repl_lines.append(f'        "{bank}": {{')
            for w, variant in words.items():
                repl_lines.append(f'            "{w}": "{variant}",')
            repl_lines.append("        },")
        repl_lines.append("    },")
    repl_lines.append("}")
    repl = "\n".join(repl_lines)

    a = src.index("REPLACEMENTS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + repl + src[b:]

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("REPLACEMENTS rewritten")


if __name__ == "__main__":
    main()
