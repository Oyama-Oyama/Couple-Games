#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rewrite TEMPLATE_TAGS so the word bank is split into two roles.

The `word` bank holds two different kinds of noun:
  * inner states you carry - a secret, a wish, a longing  (WORD_STATE)
  * conversational acts  - a question, an answer         (DIALOGUE)

"How should I take care of your X?" needs the first; "say the word for your
X out loud" needs the second. The old single WORD tag let "your question"
land in both, producing questions like "how should I take care of your
question?".
"""
import io
import re

PATH = "gen_v4_data.py"

NEW_TAGS = '''TEMPLATE_TAGS = {
    0:  (["BODY_YOU", "GARMENT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"]),
    1:  (["BODY_ME"],
         ["ACT", "FEEL", "WORD_STATE", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT"]),
    2:  (["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"]),
    3:  (["ACT", "FEEL", "WORD_STATE", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"],
         ["WORD_STATE", "FEEL", "CRAVE"]),
    4:  (["BODY_YOU", "GARMENT"],
         ["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "GARMENT", "ACT", "CRAVE"]),
    5:  (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "CRAVE"]),
    6:  (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["ACT", "FEEL", "WORD_STATE", "CRAVE", "BODY_YOU"],
         ["ACT", "FEEL", "WORD_STATE", "CRAVE", "BODY_YOU"]),
    7:  (["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"]),
    8:  (["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT", "BODY_YOU"]),
    9:  (["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"]),
    10: (["BODY_YOU", "GARMENT", "ACT", "CRAVE"],
         ["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"]),
    11: (["ACT", "FEEL", "CRAVE"],
         ["BODY_YOU", "ACT", "GARMENT", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"]),
    12: (["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT", "BODY_YOU"]),
    13: (["BODY_YOU", "GARMENT", "ACT"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT"],
         ["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"]),
    14: (["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE"],
         ["CRAVE", "FEEL", "ACT"],
         ["FEEL", "ACT", "CRAVE"]),
    15: (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "ACT", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "ACT", "CRAVE", "BODY_YOU"]),
    16: (["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"]),
    17: (["BODY_YOU", "ACT", "GARMENT", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"]),
    18: (["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT", "BODY_YOU"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"]),
    19: (["BODY_YOU", "ACT", "FEEL", "WORD_STATE", "GARMENT", "CRAVE"],
         ["BODY_YOU", "ACT", "FEEL", "GARMENT", "CRAVE"],
         ["WORD_STATE", "DIALOGUE", "FEEL", "CRAVE", "ACT"]),
}
'''


def main():
    src = io.open(PATH, encoding="utf-8").read()
    a = src.index("TEMPLATE_TAGS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + NEW_TAGS + src[b:]
    io.open(PATH, "w", encoding="utf-8").write(src)
    print("TEMPLATE_TAGS rewritten")


if __name__ == "__main__":
    main()
