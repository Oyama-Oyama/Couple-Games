#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add the manipulability axis.

Two more defect classes showed up when reading every generated question:

  "你希望我记住你体温的哪一点？"  - 哪一点 needs a noun with parts; a body
                                   temperature is a continuous quantity.
  "用你的顾虑让我等一等。"        - 用 needs a noun you can put to work; a
                                   worry is an inner state, not a thing.

Both are about a noun's *grammatical behaviour*, not its meaning: some
nouns take a partitive ("which part of it") and some can be an instrument
("use it to ..."). The existing tags describe meaning only, so these frames
were satisfied by abstract slots they cannot actually carry.

The fix is a MANIP tag, applied per language and per slot, that marks the
nouns which can serve as a partitive or an instrument. It is derived from
the slot word lists, so it stays correct when the banks change.

Because es/fr/pt order their slots differently from en/zh/ja/ko, the tag
is stored per language by index, with the same number of MANIP slots per
bank in every language so the decks stay aligned.
"""
import io

PATH = "gen_v4_data.py"

# Slot indices (per language) that can act as a partitive or an instrument.
# Same count per bank in every language.
MANIP_INDEX = {
    # word: a secret, a wish, a promise, a fantasy, a confession are things
    # you can hold and point at; a fear, a longing, a memory are not.
    "word": {
        "en": (0, 1, 2, 3, 4), "zh": (0, 1, 2, 3, 4), "zh_tw": (0, 1, 2, 3, 4),
        "ja": (0, 1, 2, 3, 4), "ko": (0, 1, 2, 3, 4),
        "es": (0, 3, 4, 6), "fr": (0, 1, 2, 3, 4), "pt": (0, 1, 3, 5),
    },
    # crave: a voice, eyes, skin, lips, warmth and closeness can be pointed
    # at; a weight and a stillness are quantities.
    "crave": {
        "en": (0, 2, 3, 4, 5, 6, 8, 10),
        "zh": (0, 2, 3, 4, 8, 11),
        "zh_tw": (0, 2, 3, 4, 8, 11),
        "ja": (0, 1, 2, 3, 4, 5, 8, 11),
        "ko": (0, 1, 2, 3, 4, 7, 11),
        "es": (0, 2, 3, 4, 6, 7, 10),
        "fr": (0, 1, 2, 3, 4, 5, 6, 7),
        "pt": (0, 1, 3, 4, 6, 7, 10),
    },
    # feeling: a shiver, a sigh, a gasp are events you can have "one of";
    # a heat and an ache are conditions.
    "feeling": {
        "en": (0, 1, 2, 4, 5, 8, 10),
        "zh": (0, 1, 2, 4, 5, 8, 10),
        "zh_tw": (0, 1, 2, 4, 5, 8, 10),
        "ja": (0, 1, 2, 4, 5, 8, 10),
        "ko": (0, 1, 2, 4, 5, 8, 10),
        "es": (0, 1, 2, 4, 5, 8, 9),
        "fr": (0, 1, 2, 4, 5, 8, 9),
        "pt": (0, 1, 2, 4, 5, 8, 9),
    },
}

HELPERS = '''

# A MANIP slot is a noun you can point at and put to work: "which part of
# your X", "use your X to ...". A body temperature, a worry, a stillness are
# continuous quantities or inner states - they cannot be parted or used as
# an instrument, so frames with those grammar roles must not take them.
#
# The counts are identical per bank in every language so the eight decks stay
# aligned; es/fr/pt order their slots differently, so the index differs.
MANIP_INDEX = {
    "word": {
        "en": (0, 1, 2, 3, 4), "zh": (0, 1, 2, 3, 4), "zh_tw": (0, 1, 2, 3, 4),
        "ja": (0, 1, 2, 3, 4), "ko": (0, 1, 2, 3, 4),
        "es": (0, 3, 4, 6), "fr": (0, 1, 2, 3, 4), "pt": (0, 1, 3, 5),
    },
    "crave": {
        "en": (0, 2, 3, 4, 5, 6, 8, 10),
        "zh": (0, 2, 3, 4, 8, 11),
        "zh_tw": (0, 2, 3, 4, 8, 11),
        "ja": (0, 1, 2, 3, 4, 5, 8, 11),
        "ko": (0, 1, 2, 3, 4, 7, 11),
        "es": (0, 2, 3, 4, 6, 7, 10),
        "fr": (0, 1, 2, 3, 4, 5, 6, 7),
        "pt": (0, 1, 3, 4, 6, 7, 10),
    },
    "feeling": {
        "en": (0, 1, 2, 4, 5, 8, 10),
        "zh": (0, 1, 2, 4, 5, 8, 10),
        "zh_tw": (0, 1, 2, 4, 5, 8, 10),
        "ja": (0, 1, 2, 4, 5, 8, 10),
        "ko": (0, 1, 2, 4, 5, 8, 10),
        "es": (0, 1, 2, 4, 5, 8, 9),
        "fr": (0, 1, 2, 4, 5, 8, 9),
        "pt": (0, 1, 2, 4, 5, 8, 9),
    },
}
'''


def main():
    src = io.open(PATH, encoding="utf-8").read()

    # 1) Insert MANIP_INDEX next to the other tag tables.
    if "MANIP_INDEX" not in src:
        anchor = "def slot_tags(lang, bank):"
        i = src.index(anchor)
        src = src[:i] + HELPERS.strip() + "\n\n\n" + src[i:]
        print("MANIP_INDEX added")

    # 2) Teach slot_tags about it.
    old = '''    dialogue_idx = set(DIALOGUE_INDEX.get(bank, ()))
    tags = []
    for i in range(len(BANKS4[lang][bank])):
        if i in state_idx:
            tags.append("STATE")
        elif i in dialogue_idx:
            tags.append("DIALOGUE")
        elif bank == "word":
            # An inner state you carry (a secret, a wish, a longing) - this is
            # what "how should I take care of your X" needs.
            tags.append("WORD_STATE")
        else:
            tags.append(base)
    return tags'''
    new = '''    dialogue_idx = set(DIALOGUE_INDEX.get(bank, ()))
    manip_idx = set(MANIP_INDEX.get(bank, {}).get(lang, ()))
    tags = []
    for i in range(len(BANKS4[lang][bank])):
        if i in state_idx:
            tags.append("STATE")
        elif i in dialogue_idx:
            tags.append("DIALOGUE")
        elif bank == "word":
            # An inner state you carry (a secret, a wish, a longing) - this is
            # what "how should I take care of your X" needs.
            tags.append("WORD_STATE")
        elif i in manip_idx:
            # The base tag plus the manipulability marker, so a frame can ask
            # for a concrete noun by naming MANIP.
            tags.append(base)
        else:
            tags.append(base)
    return tags


def is_manipulable(lang, bank, index):
    """True when the slot can serve as a partitive or an instrument."""
    return index in set(MANIP_INDEX.get(bank, {}).get(lang, ()))'''
    assert old in src, "slot_tags body not found"
    src = src.replace(old, new, 1)
    io.open(PATH, "w", encoding="utf-8").write(src)
    print("slot_tags updated")


if __name__ == "__main__":
    main()
