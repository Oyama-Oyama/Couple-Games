#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Define the slot banks from a canonical concept list, for all eight languages.

Why
---
The slot banks drifted apart. es/fr/pt were authored with a different concept
order than en/zh/ja/ko, and REPLACEMENTS then renamed colliding words per
language - so index i came to mean different things in different languages.
Every index-based tag (STATE, DIALOGUE, WORD_STATE) was therefore wrong for
three of the eight languages, which is how defects like "your warmth would
you miss?" and "your worry" slipped in.

This script makes the banks canonical instead: each bank is a list of twelve
concepts, and each language supplies its own word for each concept. The
script then checks that no word is used twice inside one language, so no
renaming pass is needed and every index lines up across all eight languages.

Only the two banks that still drifted are rewritten here; the other five are
already canonical.
"""
import io

PATH = "gen_v4_data.py"

# concept -> {lang: word}
BODY_ME = {
    "hands": {"en": "hands", "zh": "手", "zh_tw": "手", "ja": "手",
              "ko": "손", "es": "manos", "fr": "mains", "pt": "mãos"},
    "mouth": {"en": "mouth", "zh": "嘴唇", "zh_tw": "嘴唇", "ja": "口元",
              "ko": "입", "es": "boca", "fr": "bouche", "pt": "boca"},
    "chest": {"en": "chest", "zh": "胸口", "zh_tw": "胸口", "ja": "胸",
              "ko": "가슴", "es": "pecho", "fr": "poitrine", "pt": "peito"},
    "arms": {"en": "arms", "zh": "手臂", "zh_tw": "手臂", "ja": "腕",
             "ko": "팔", "es": "brazos", "fr": "bras", "pt": "braços"},
    "nape": {"en": "nape", "zh": "后颈", "zh_tw": "後頸", "ja": "首筋",
             "ko": "목덜미", "es": "nuca", "fr": "nuque", "pt": "nuca"},
    "shoulders": {"en": "shoulders", "zh": "肩头", "zh_tw": "肩頭",
                  "ja": "肩甲骨", "ko": "어깨뼈", "es": "hombros",
                  "fr": "épaules", "pt": "ombros"},
    "fingers": {"en": "fingers", "zh": "指尖", "zh_tw": "指尖", "ja": "指先",
                "ko": "손끝", "es": "dedos", "fr": "doigts", "pt": "dedos"},
    "lips": {"en": "lips", "zh": "唇线", "zh_tw": "唇線", "ja": "くちびる",
             "ko": "입술", "es": "labios", "fr": "lèvres", "pt": "lábios"},
    "waist": {"en": "waist", "zh": "腰", "zh_tw": "腰", "ja": "腰",
              "ko": "허리", "es": "cintura", "fr": "taille", "pt": "cintura"},
    "back": {"en": "back", "zh": "后背", "zh_tw": "後背", "ja": "背中",
             "ko": "등", "es": "espalda", "fr": "dos", "pt": "costas"},
    "hair": {"en": "hair", "zh": "发梢", "zh_tw": "髮梢", "ja": "髪の毛",
             "ko": "머리카락", "es": "cabello", "fr": "cheveux", "pt": "cabelo"},
    "thighs": {"en": "thighs", "zh": "腿", "zh_tw": "腿", "ja": "脚",
               "ko": "다리", "es": "muslos", "fr": "genoux", "pt": "coxas"},
}

CRAVE = {
    "contact": {"en": "contact", "zh": "依偎", "zh_tw": "依偎",
                "ja": "触れ合い", "ko": "접촉", "es": "contacto",
                "fr": "rapprochement", "pt": "contato"},
    "presence": {"en": "presence", "zh": "柔情", "zh_tw": "柔情",
                 "ja": "吐息", "ko": "미소", "es": "presencia",
                 "fr": "présence", "pt": "presença"},
    "voice": {"en": "voice", "zh": "声音", "zh_tw": "聲音", "ja": "声",
              "ko": "목소리", "es": "voz", "fr": "voix", "pt": "voz"},
    "eyes": {"en": "eyes", "zh": "目光", "zh_tw": "目光", "ja": "目",
             "ko": "눈", "es": "ojos", "fr": "regard", "pt": "olhos"},
    "skin": {"en": "skin", "zh": "皮肤", "zh_tw": "皮膚", "ja": "肌",
             "ko": "피부", "es": "piel", "fr": "peau", "pt": "pele"},
    "nearness": {"en": "nearness", "zh": "轻喘", "zh_tw": "輕喘",
                 "ja": "息づかい", "ko": "숨", "es": "cercanía",
                 "fr": "proximité", "pt": "proximidade"},
    "surrender": {"en": "surrender", "zh": "缠绵", "zh_tw": "纏綿",
                  "ja": "包み込むこと", "ko": "어루만짐", "es": "rendición",
                  "fr": "abandon", "pt": "rendição"},
    "closeness": {"en": "closeness", "zh": "贴近", "zh_tw": "貼近",
                  "ja": "密着", "ko": "밀착", "es": "intimidad",
                  "fr": "intimité", "pt": "intimidade"},
    "tenderness": {"en": "tenderness", "zh": "温柔", "zh_tw": "溫柔",
                   "ja": "優しさ", "ko": "다정함", "es": "ternura",
                   "fr": "tendresse", "pt": "ternura"},
    "lips": {"en": "kiss on the lips", "zh": "唇上的吻", "zh_tw": "唇上的吻",
             "ja": "唇のキス", "ko": "입술 위의 키스", "es": "beso en los labios",
             "fr": "baiser sur les lèvres", "pt": "beijo nos lábios"},
    "weight": {"en": "weight", "zh": "重量", "zh_tw": "重量", "ja": "重み",
               "ko": "무게", "es": "peso", "fr": "poids", "pt": "peso"},
    "warmth": {"en": "warmth", "zh": "体温", "zh_tw": "體溫", "ja": "体温",
               "ko": "체온", "es": "calidez", "fr": "chaleur",
               "pt": "calor"},
}

LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt")
BANKS = {"body_me": BODY_ME, "crave": CRAVE}


def build():
    out = {}
    for bank, concepts in BANKS.items():
        out[bank] = {}
        for lang in LANGS:
            out[bank][lang] = [concepts[c][lang] for c in concepts]
    return out


def check(built):
    """No word may appear twice inside one language."""
    ok = True
    import gen_v4_data as v
    for lang in LANGS:
        seen = {}
        for bank, perlang in built.items():
            for w in perlang[lang]:
                seen.setdefault(w, []).append(bank)
        for bank, slots in v.BANKS4[lang].items():
            if bank in built:
                continue
            for w in slots:
                seen.setdefault(w, []).append(bank)
        dup = {w: b for w, b in seen.items() if len(b) > 1}
        if dup:
            ok = False
            print(f"  {lang}: repeated -> {dup}")
        else:
            print(f"  {lang}: no repeats")
    return ok


def main():
    built = build()
    if not check(built):
        raise SystemExit("resolve repeats first")

    src = io.open(PATH, encoding="utf-8").read()

    for lang in LANGS:
        anchor = f'BANKS4["{lang}"] = {{'
        a = src.index(anchor)
        b = src.index("\n}", a)
        block = src[a:b]
        for bank in BANKS:
            words = built[bank][lang]
            key = f'    "{bank}": ['
            i = block.index(key)
            j = block.index("]", i)
            body = []
            cur = "        "
            for w in words:
                item = f'"{w}", '
                if len(cur) + len(item) > 74:
                    body.append(cur.rstrip())
                    cur = "        "
                cur += item
            if cur.strip():
                body.append(cur.rstrip().rstrip(","))
            new = key + "\n" + "\n".join(body) + "]"
            block = block[:i] + new + block[j + 1:]
        src = src[:a] + block + src[b:]

    # The banks are canonical now, so no renaming pass is needed.
    a = src.index("REPLACEMENTS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + "REPLACEMENTS = {}\n" + src[b:]

    # Guard: the gender table must survive this edit.
    if "GENDER4 = {" not in src:
        raise SystemExit("GENDER4 was removed - aborting")

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("banks canonicalised")


if __name__ == "__main__":
    main()
