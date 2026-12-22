#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derive the noun gender/number table for the Romance languages.

The hand-maintained NOUN_GENDER table had drifted: French "lacets",
"soupirs", "mains" and friends were missing, so "ton lacets" was produced
instead of "tes lacets". This rebuilds the table from two sources:

  * GENDER4 - every slot word is listed under "m" or "f" (masculine or
    feminine), which stays the source of truth for gender.
  * an explicit plural list - the Romance plural is not reliably derivable
    from the spelling alone ("bras" is singular, "mains" is plural), so the
    plural words are named once here and checked against the banks.

Every word in the banks must end up in the table, otherwise the determiner
corrector cannot fix it.
"""
import io
import re
import sys

sys.path.insert(0, ".")

PATH = "gen_v4_data.py"

# Words that are grammatically plural in each language.
PLURALS = {
    "es": ["brazos", "dedos", "hombros", "muslos", "besos", "manos", "labios",
           "orejas", "yemas", "mejillas", "pelo", "cabello", "manos"],
    "fr": ["mains", "lèvres", "épaules", "doigts", "genoux", "bras nus",
           "soupirs", "élans", "souffles", "regards", "baisers", "mouvements",
           "gestes", "frissons", "murmures", "lacets"],
    "pt": ["braços", "ombros", "dedos", "costas", "mãos", "lábios", "joelhos",
           "beijos", "abraços", "desejos", "impulsos", "cotovelos"],
}


def main():
    import gen_v4_data as v

    lines = []
    for lang in ("es", "fr", "pt"):
        gender_of = {}
        for g, words in v.GENDER4[lang].items():
            for w in words.split():
                gender_of[w] = g
        plural = set(PLURALS[lang])

        # Words actually used by the banks. Only single-noun slots matter
        # for determiner agreement; the v3 banks hold whole phrases for
        # some banks, so those are skipped.
        bank_words = set()
        for bank, slots in v.BANKS4[lang].items():
            bank_words.update(slots)
        from gen_v3_data import BANKS as BANKS3
        for bank, slots in BANKS3.get(lang, {}).items():
            bank_words.update(w for w in slots if " " not in w)

        missing = sorted(w for w in bank_words
                         if w not in gender_of and w not in v.NOUN_GENDER.get(lang, {}))
        if missing:
            print(f"  {lang}: not classified -> {missing}")

        entries = []
        for w in sorted(bank_words):
            g = gender_of.get(w)
            if g is None:
                continue
            num = "p" if w in plural else "s"
            entries.append((w, f"{g}{num}"))
        lines.append((lang, entries))

    # Render the new NOUN_GENDER block.
    out = ["NOUN_GENDER = {"]
    for lang, entries in lines:
        out.append(f'    "{lang}": {{')
        row = []
        for w, code in entries:
            row.append(f'"{w}": "{code}"')
        # Wrap at a readable width.
        cur = "        "
        for item in row:
            if len(cur) + len(item) + 1 > 76:
                out.append(cur.rstrip())
                cur = "        "
            cur += item + ", "
        if cur.strip():
            out.append(cur.rstrip().rstrip(","))
        out.append("    },")
    out.append("}")
    block = "\n".join(out)

    src = io.open(PATH, encoding="utf-8").read()
    a = src.index("NOUN_GENDER = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + block + src[b:]
    io.open(PATH, "w", encoding="utf-8").write(src)
    print("NOUN_GENDER rebuilt")


if __name__ == "__main__":
    main()
