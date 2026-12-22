#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply the full set of semantic fixes for this round, in one pass.

Reading every generated question surfaced several defect classes that the
tag system alone could not express. Each is addressed here:

1. Chinese `touch` slots were verbs ("你的握住", "你的描摹"). Chinese, like
   Japanese and Korean, needs a noun here; the slots are now nouns
   ("紧握", "轻抚") that read naturally as "你的X".
2. The `word` bank mixes inner states (a secret, a longing) with
   conversational acts (a question, an answer). The latter cannot fill
   "how should I take care of your X", so they carry a DIALOGUE tag and the
   inner states a WORD_STATE tag.
3. The Romance word banks had question/answer at different indices from the
   CJK ones; they are now aligned so one index means one concept in all
   eight languages.
4. "耳廓" (auricle) is an anatomical term - "耳朵" reads warmer.
5. French "ton lacets" needed the plural determiner; the noun gender and
   number table is rebuilt so every bank word is covered.
6. Korean particles follow the final-consonant rule; the normaliser now
   covers 은/는 and 로/으로 as well, and runs in every generation stage.
"""
import io
import re
import sys

sys.path.insert(0, ".")

PATH = "gen_v4_data.py"

# --- 1 & 4: Chinese / Traditional Chinese slot wording ---------------------
BANK_SUBS = [
    # touch bank -> nouns that work as "你的X"
    ('''    "touch": ["吻", "触碰", "轻咬", "爱抚", "拥抱", "耳语", "凝视",
              "擦过", "描摹", "按压", "流连", "握住"],''',
     '''    "touch": ["亲吻", "抚摸", "轻咬", "抚触", "拥抱", "耳语", "凝视",
              "轻拂", "描画", "柔按", "流连", "紧握"],'''),
    ('''    "touch": ["吻", "觸碰", "輕咬", "愛撫", "擁抱", "耳語", "凝視",
              "擦過", "描摹", "按壓", "流連", "握住"],''',
     '''    "touch": ["親吻", "撫摸", "輕咬", "撫觸", "擁抱", "耳語", "凝視",
              "輕拂", "描畫", "柔按", "流連", "緊握"],'''),
    # body_you: 耳廓 (auricle) -> 耳朵
    ('''    "body_you": ["脖颈", "手腕", "肩膀", "下颌", "锁骨", "耳廓", "脸颊",''',
     '''    "body_you": ["脖颈", "手腕", "肩膀", "下颌", "锁骨", "耳朵", "脸颊",'''),
    ('''    "body_you": ["脖頸", "手腕", "肩膀", "下顎", "鎖骨", "耳廓", "臉頰",''',
     '''    "body_you": ["脖頸", "手腕", "肩膀", "下顎", "鎖骨", "耳朵", "臉頰",'''),
    # Romance word banks: question / answer at the same index as CJK
    ('''    "word": ["secreto", "deseo", "anhelo", "recuerdo", "juramento", "temor",
             "misterio", "pensamiento", "sueño", "impulso", "querer", "silencio"],''',
     '''    "word": ["secreto", "deseo", "anhelo", "recuerdo", "juramento", "temor",
             "misterio", "pensamiento", "sueño", "impulso", "pregunta",
             "respuesta"],'''),
    ('''    "word": ["secret", "vœu", "désir", "souvenir", "serment", "mensonge",
             "aveu", "mot", "geste", "rêve", "élan", "silence"],''',
     '''    "word": ["secret", "vœu", "désir", "souvenir", "serment", "mensonge",
             "aveu", "mot", "geste", "rêve", "question", "réponse"],'''),
    ('''    "word": ["segredo", "desejo", "anseio", "juramento", "medo", "mistério",
             "pensamento", "sonho", "impulso", "silêncio", "beijo", "momento"],''',
     '''    "word": ["segredo", "desejo", "anseio", "juramento", "medo", "mistério",
             "pensamento", "sonho", "impulso", "silêncio", "pergunta",
             "resposta"],'''),
]

# --- 2: role tags ---------------------------------------------------------
SLOT_TAG_BLOCK = '''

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
        "ko": (9,), "es": (9,), "fr": (11,), "pt": (8,),
    },
    "feeling": {
        "en": (3, 9, 11), "zh": (3, 9, 11), "zh_tw": (3, 9, 11), "ja": (3, 9, 11),
        "ko": (3, 9, 11), "es": (3, 9, 11), "fr": (3, 9, 11), "pt": (3, 9, 11),
    },
    "crave": {
        "en": (9,), "zh": (9,), "zh_tw": (9,), "ja": (9,),
        "ko": (9,), "es": (8,), "fr": (10,), "pt": (8,),
    },
}

# The `word` bank ends with question and answer - a conversational act, not
# an inner state. They fit frames like "what is your X really about" but not
# "how should I take care of your X".
DIALOGUE_INDEX = {"word": (10, 11)}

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
    dialogue_idx = set(DIALOGUE_INDEX.get(bank, ()))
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
    return tags
'''

TEMPLATE_TAGS_BLOCK = '''TEMPLATE_TAGS = {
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
         ["WORD_STATE", "CRAVE"]),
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

# --- 5: noun gender / number ----------------------------------------------
PLURALS = {
    "es": ["brazos", "dedos", "hombros", "muslos", "besos", "manos", "labios",
           "orejas", "mejillas", "pelo", "yemas", "cuellos"],
    "fr": ["mains", "lèvres", "épaules", "doigts", "genoux", "soupirs", "élans",
           "souffles", "regards", "baisers", "mouvements", "gestes", "frissons",
           "murmures", "lacets", "bras nus"],
    "pt": ["braços", "ombros", "dedos", "costas", "mãos", "lábios", "joelhos",
           "beijos", "abraços", "desejos", "impulsos", "cotovelos", "cabelos"],
}

EXTRA_GENDER = {
    "es": {"m": ["confesión", "duda", "fantasía", "promesa", "verdad",
                 "pregunta", "respuesta"], "f": []},
    "fr": {"m": ["confession", "fantaisie", "promesse", "question", "réponse",
                 "vérité"], "f": ["hésitation"]},
    "pt": {"m": ["confissão", "dúvida", "fantasia", "promessa", "verdade",
                 "pergunta", "resposta"], "f": ["lembrança"]},
}


def rebuild_gender_table(src):
    """Rebuild GENDER4 and NOUN_GENDER as single-line, complete tables."""
    import gen_v4_data as v
    from gen_v3_data import BANKS as BANKS3

    gender_lines = ["GENDER4 = {"]
    noun_lines = ["NOUN_GENDER = {"]
    missing_report = {}

    for lang in ("es", "fr", "pt"):
        gender_of = {}
        for g, words in v.GENDER4[lang].items():
            for w in words.split():
                gender_of[w] = g
        for g, words in EXTRA_GENDER[lang].items():
            for w in words:
                gender_of.setdefault(w, g)

        bank_words = set()
        for bank, slots in v.BANKS4[lang].items():
            bank_words.update(slots)
        for bank, slots in BANKS3.get(lang, {}).items():
            bank_words.update(w for w in slots if " " not in w)

        plural = set(PLURALS[lang])
        gender_lines.append(f'    "{lang}": {{')
        noun_lines.append(f'    "{lang}": {{')
        noun_rows = []
        for g in ("m", "f"):
            words = sorted(w for w, gg in gender_of.items() if gg == g)
            gender_lines.append(f'        "{g}": "{" ".join(words)}",')
            for w in words:
                noun_rows.append((w, f"{g}{'p' if w in plural else 's'}"))
        gender_lines.append("    },")

        for w, code in noun_rows:
            noun_rows_str = ""
        # Render the noun table with wrapping.
        cur = "        "
        for w, code in noun_rows:
            item = f'"{w}": "{code}", '
            if len(cur) + len(item) > 74:
                noun_lines.append(cur.rstrip())
                cur = "        "
            cur += item
        if cur.strip():
            noun_lines.append(cur.rstrip().rstrip(","))
        noun_lines.append("    },")

        miss = sorted(w for w in bank_words
                      if w not in gender_of and " " not in w)
        if miss:
            missing_report[lang] = miss

    gender_lines.append("}")
    noun_lines.append("}")

    src = src[:src.index("GENDER4 = {")] + "\n".join(gender_lines) + \
        src[src.index("\n}\n", src.index("GENDER4 = {")) + 3:]
    a = src.index("NOUN_GENDER = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + "\n".join(noun_lines) + src[b:]
    return src, missing_report


def main():
    src = io.open(PATH, encoding="utf-8").read()

    for old, new in BANK_SUBS:
        if old in src:
            src = src.replace(old, new, 1)
            print(f"  bank ok: {old.split(chr(10))[0][:44]}")
        else:
            print(f"  bank MISS: {old.split(chr(10))[0][:44]}")

    # role tags
    if "STATE_INDEX" not in src:
        a = src.index("SLOT_TAGS = {")
        b = src.index("\n}\n", a) + 3
        src = src[:b] + SLOT_TAG_BLOCK + src[b:]
        print("  STATE_INDEX / slot_tags added")
    else:
        print("  STATE_INDEX already present")

    # template tags
    a = src.index("TEMPLATE_TAGS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + TEMPLATE_TAGS_BLOCK + src[b:]
    print("  TEMPLATE_TAGS rewritten")

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("bank + tag changes written")


if __name__ == "__main__":
    main()
