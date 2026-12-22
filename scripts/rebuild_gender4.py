#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild GENDER4 as single-line strings and cover every bank word.

The table used implicit string concatenation across several lines:

    "m": "cuello hombro ... antebrazo "
         "labios torso ..."

Editing one of those fragments is easy to get wrong: a missing space at the
join silently welds two words together ("respuesta" + "labios"), and the
word disappears from the dictionary. Writing each group on one line removes
the failure mode, and this script also reports any bank word that still has
no gender so the table can be completed.
"""
import io
import re
import sys

sys.path.insert(0, ".")

PATH = "gen_v4_data.py"

# Words that were missing from GENDER4, with their gender.
EXTRA = {
    "es": {"m": ["confesión", "duda", "fantasía", "promesa", "verdad",
                 "pregunta", "respuesta"],
           "f": []},
    "fr": {"m": ["confession", "fantaisie", "promesse", "question", "réponse",
                 "vérité"],
           "f": ["hésitation"]},
    "pt": {"m": ["confissão", "dúvida", "fantasia", "promessa", "verdade",
                 "pergunta", "resposta"],
           "f": ["lembrança"]},
}


def main():
    import gen_v4_data as v

    lines = ["GENDER4 = {"]
    still_missing = {}
    for lang in ("es", "fr", "pt"):
        gender_of = {}
        for g, words in v.GENDER4[lang].items():
            for w in words.split():
                gender_of[w] = g
        for g, words in EXTRA[lang].items():
            for w in words:
                gender_of.setdefault(w, g)

        bank_words = set()
        for bank, slots in v.BANKS4[lang].items():
            bank_words.update(slots)
        from gen_v3_data import BANKS as BANKS3
        for bank, slots in BANKS3.get(lang, {}).items():
            bank_words.update(w for w in slots if " " not in w)

        missing = sorted(w for w in bank_words if w not in gender_of)
        if missing:
            still_missing[lang] = missing

        for g in ("m", "f"):
            words = sorted(w for w, gg in gender_of.items() if gg == g)
            lines.append(f'    "{lang}": {{')
            lines.append(f'        "{g}": "{" ".join(words)}",')
            lines.append("    },")
    lines.append("}")

    src = io.open(PATH, encoding="utf-8").read()
    a = src.index("GENDER4 = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + "\n".join(lines) + src[b:]
    io.open(PATH, "w", encoding="utf-8").write(src)

    for lang, missing in still_missing.items():
        print(f"  {lang}: still missing -> {missing}")


if __name__ == "__main__":
    main()
