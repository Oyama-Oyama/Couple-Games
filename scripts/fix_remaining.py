#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix the remaining defects found by the full-matrix read.

1. Romance gender. The table only knew a handful of feminine nouns, so
   "ton trace" and "seu verdade" came out. The feminine lists below cover
   every feminine slot word in the banks.

2. Three slot words were not usable nouns:
   - pt "segurar" (a verb) -> "apego" (a grip)
   - pt "calor sobe" (broken) -> "ardência"
   - fr "chaleur de ta peau" (stacked possessive) -> "chaleur"

3. French "je ne {X} pas" swallowed the verb of a multi-word slot. The
   negation now lives in the slot, so the frame reads "je ne regarde pas".

4. Japanese "無意識に{X}することある？" appended する to a verb that already
   ended in one ("固まるする"). The する is dropped.
"""
import io

# --- 1 & 2: the Romance gender and the unusable slot words ---------------
GENDER_FILE = "gender_data.py"

FEMININE = {
    "es": ("ansia añoranza calidez caricia cercanía cinta cintura clavícula "
           "confesión corbata costura cremallera espalda fantasía garganta "
           "mandíbula mano manos mejilla mirada muñeca nuca oreja piel "
           "pregunta presencia promesa rendición respuesta rodilla sien "
           "ternura verdad voz"),
    "fr": ("attache bretelle caresse ceinture chaleur cheville clavicule "
           "courbature couture crainte cravate dentelle envie gorge "
           "intimité joue main mains morsure mâchoire nostalgie nuque oreille "
           "peau poitrine prise proximité présence question rougeur réponse "
           "taille tempe tendresse trace voix vérité épaule épaules étreinte"),
    "pt": ("alça barra batida bochecha carícia cintura clavícula confissão "
           "costas coxas dores fantasia fita garganta gola gravata intimidade "
           "memória mordida mão mãos nuca orelha pele pergunta presença "
           "promessa proximidade rendição resposta saudade ternura têmpora "
           "verdade vontade voz ânsião"),
}

# Words that are not usable as nouns in the frames they appear in.
UNUSABLE = {
    "pt": {"segurar": "apego", "calor sobe": "ardência",
           "calor do corpo": "calor"},
    "fr": {"chaleur de ta peau": "chaleur"},
}
# ... and the words freed up for the feeling bank.
FREE_FOR_FEELING = {
    "pt": {"calor": "onda de calor"},
    "fr": {"chaleur": "bouffée de chaleur"},
}


def fix_gender():
    src = io.open(GENDER_FILE, encoding="utf-8").read()
    for lang, words in FEMININE.items():
        key = f'"{lang}": "'
        i = src.index(key) + len(key)
        j = src.index('"', i)
        cur = src[i:j]
        add = " ".join(w for w in words.split() if w not in cur)
        if add:
            src = src[:j] + " " + add + src[j:]
            print(f"  {lang}: +{len(add.split())} feminine words")
    io.open(GENDER_FILE, "w", encoding="utf-8").write(src)


def fix_banks():
    p = "canonicalise_banks.py"
    src = io.open(p, encoding="utf-8").read()
    for lang, mapping in UNUSABLE.items():
        for old, new in mapping.items():
            if f'"{old}"' in src:
                src = src.replace(f'"{old}"', f'"{new}"')
                print(f"  {lang}: {old} -> {new}")
    io.open(p, "w", encoding="utf-8").write(src)


def fix_french_negation():
    p = "gen_closer_decks.py"
    src = io.open(p, encoding="utf-8").read()
    old_tpl = '"Quelle partie de moi regardes-tu quand tu crois que je ne {X} pas ?",'
    new_tpl = '"Quelle partie de moi regardes-tu quand tu crois que je {X} ?",'
    old_slots = ('["regarde", "te regarde", "fais attention", "remarque", '
                 '"suis près de toi", "écoute", "suis assez près", '
                 '"suis dans la pièce", "me concentre sur toi"]')
    new_slots = ('["ne regarde pas", "ne te regarde pas", "ne fais pas '
                 'attention", "ne remarque pas", "ne suis pas près de toi", '
                 '"n\'écoute pas", "ne suis pas assez près", "ne suis pas '
                 'dans la pièce", "ne me concentre pas sur toi"]')
    if old_tpl in src:
        src = src.replace(old_tpl, new_tpl, 1)
        print("  fr: frame reworded")
    if old_slots in src:
        src = src.replace(old_slots, new_slots, 1)
        print("  fr: slots carry the negation")
    io.open(p, "w", encoding="utf-8").write(src)


def fix_japanese():
    p = "gen_v3_data.py"
    src = io.open(p, encoding="utf-8").read()
    old = '"無意識に{X}することある？",'
    new = '"無意識に{X}こと、ある？",'
    if old in src:
        src = src.replace(old, new, 1)
        print("  ja: する dropped")
    io.open(p, "w", encoding="utf-8").write(src)


if __name__ == "__main__":
    print("gender tables")
    fix_gender()
    print("slot words")
    fix_banks()
    print("french negation")
    fix_french_negation()
    print("japanese frame")
    fix_japanese()
