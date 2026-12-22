#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add the ownability dimension (STATE) to gen_v4_data.py.

Root cause: the earlier tag system only separated broad banks. A frame such as
"If this were our last night, what about your {X} would you miss?" needs a noun
the partner *possesses* - their voice, their warmth, their skin. A bare
condition or intensity (heat, flush, aching, weight, a press) is not something
you own and miss, so those frames produced ill-formed questions such as
"your heat would you miss?".

STATE marks a slot as "a condition or intensity" rather than "something you
can possess, miss, or be given".

Alignment constraint: all eight decks must stay index-aligned (same card
count, same order). Because the `touch` and `crave` banks use a different slot
ordering in es/fr/pt than in en/zh/ja/ko, STATE is expressed as *indices*
with the same number of STATE slots per bank in every language. Each language
therefore marks its own non-ownable slot, while the counts stay identical.
"""
import io

PATH = "gen_v4_data.py"

# STATE slot indices per bank. Same count per bank in every language.
STATE_INDEX = {
    "touch": {
        "en": (9,), "zh": (9,), "zh_tw": (9,), "ja": (9,),
        "ko": (9,), "es": (9,), "fr": (11,), "pt": (9,),
    },
    "feeling": {
        "en": (3, 9, 11), "zh": (3, 9, 11), "zh_tw": (3, 9, 11), "ja": (3, 9, 11),
        "ko": (3, 9, 11), "es": (3, 9, 11), "fr": (3, 9, 11), "pt": (3, 9, 11),
    },
    "crave": {
        "en": (9,), "zh": (9,), "zh_tw": (9,), "ja": (9,),
        "ko": (9,), "es": (8,), "fr": (10,), "pt": (7,),
    },
}

NEW_TAGS = '''TEMPLATE_TAGS = {
    0:  (["BODY_YOU", "GARMENT"],
         ["BODY_YOU", "BODY_ME", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE", "STATE"],
         ["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE", "STATE"]),
    1:  (["BODY_ME"],
         ["ACT", "FEEL", "WORD", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT"]),
    2:  (["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE", "STATE"]),
    3:  (["ACT", "FEEL", "WORD", "CRAVE", "STATE"],
         ["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE", "STATE"],
         ["WORD", "FEEL", "CRAVE"]),
    4:  (["BODY_YOU", "GARMENT"],
         ["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "GARMENT", "ACT", "CRAVE"]),
    5:  (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE", "STATE"],
         ["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
    6:  (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE", "STATE"],
         ["ACT", "FEEL", "WORD", "CRAVE", "BODY_YOU"],
         ["ACT", "FEEL", "WORD", "CRAVE", "BODY_YOU"]),
    7:  (["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
    8:  (["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT", "BODY_YOU"]),
    9:  (["WORD", "FEEL", "CRAVE"],
         ["WORD", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
    10: (["BODY_YOU", "GARMENT", "ACT", "CRAVE"],
         ["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE", "STATE"]),
    11: (["ACT", "FEEL", "CRAVE", "STATE"],
         ["BODY_YOU", "ACT", "GARMENT", "CRAVE"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
    12: (["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD", "FEEL", "CRAVE", "ACT", "BODY_YOU"]),
    13: (["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE"]),
    14: (["WORD", "FEEL", "CRAVE"],
         ["CRAVE", "FEEL", "ACT", "STATE"],
         ["FEEL", "ACT", "CRAVE", "STATE"]),
    15: (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["WORD", "FEEL", "ACT", "CRAVE"],
         ["WORD", "FEEL", "ACT", "CRAVE", "BODY_YOU"]),
    16: (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"]),
    17: (["BODY_YOU", "ACT", "GARMENT", "CRAVE"],
         ["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
    18: (["WORD", "FEEL", "CRAVE", "ACT"],
         ["WORD", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
    19: (["BODY_YOU", "ACT", "FEEL", "WORD", "GARMENT", "CRAVE", "STATE"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["WORD", "FEEL", "CRAVE", "ACT"]),
}
'''

HELPERS = '''

# A STATE slot is a condition or intensity (heat, flush, aching, weight, a
# press) rather than something a partner possesses and misses. Possession
# frames ("your X would you miss?") must never take a STATE slot.
#
# STATE is stored as slot *indices* so that every language keeps the same
# number of STATE slots per bank. The banks `touch` and `crave` use a
# different slot order in es/fr/pt than in en/zh/ja/ko, so each language
# marks its own non-ownable slot while the counts stay identical and the
# eight decks remain index-aligned.
STATE_INDEX = {
    "touch": {
        "en": (9,), "zh": (9,), "zh_tw": (9,), "ja": (9,),
        "ko": (9,), "es": (9,), "fr": (11,), "pt": (9,),
    },
    "feeling": {
        "en": (3, 9, 11), "zh": (3, 9, 11), "zh_tw": (3, 9, 11), "ja": (3, 9, 11),
        "ko": (3, 9, 11), "es": (3, 9, 11), "fr": (3, 9, 11), "pt": (3, 9, 11),
    },
    "crave": {
        "en": (9,), "zh": (9,), "zh_tw": (9,), "ja": (9,),
        "ko": (9,), "es": (8,), "fr": (10,), "pt": (7,),
    },
}

BANK_BASE_TAG = {
    "body_you": "BODY_YOU",
    "body_me": "BODY_ME",
    "touch": "ACT",
    "feeling": "FEEL",
    "word": "WORD",
    "clothing": "GARMENT",
    "crave": "CRAVE",
}


def slot_tags(lang, bank):
    """Tags for one bank's slots in one language (order matches BANKS4)."""
    base = BANK_BASE_TAG[bank]
    state_idx = set(STATE_INDEX.get(bank, {}).get(lang, ()))
    return ["STATE" if i in state_idx else base
            for i in range(len(BANKS4[lang][bank]))]
'''


def main():
    src = io.open(PATH, encoding="utf-8").read()

    # 1) Replace the TEMPLATE_TAGS block.
    a = src.index("TEMPLATE_TAGS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + NEW_TAGS + src[b:]

    # 2) Append the helpers right after the SLOT_TAGS block.
    a = src.index("SLOT_TAGS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:b] + HELPERS + src[b:]

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("patched gen_v4_data.py")


if __name__ == "__main__":
    main()
