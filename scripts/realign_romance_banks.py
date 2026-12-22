#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-align the es/fr/pt slot banks to the canonical en/zh/ja/ko concept order.

Why this is the root fix
------------------------
The es/fr/pt banks were authored with a different concept order than
en/zh/ja/ko. To keep each language's banks disjoint, REPLACEMENTS then
renamed colliding words per language - and because each language collided on
different words, the concepts drifted further apart:

    body_you[0]  en neck    zh 脖颈   es cuello   fr cou     pt pescoço
    body_you[1]  en wrist   zh 手腕   es hombro   fr poignet pt pulso

en/zh/ja/ko agree; es/fr/pt name something else at the same index. Every
index-based tag (STATE, DIALOGUE, WORD_STATE) is therefore wrong for
es/fr/pt, and any new dimension has to be spelled out per language - which
is how the "your warmth" / "your worry" defects crept in.

Re-aligning the three Romance banks to the canonical order fixes this once:
index i then means the same concept in all eight languages, so the tag
tables become global and new dimensions can be declared once.

Each word list below is one concept per index, matching en/zh/ja/ko. The
script verifies that no word repeats across banks inside a language.
"""
import io

PATH = "gen_v4_data.py"

ALIGNED = {
    "body_you": {
        "es": ["cuello", "muñeca", "hombro", "mandíbula", "clavícula",
               "oreja", "mejilla", "sien", "mano", "garganta", "rodilla",
               "tobillo"],
        "fr": ["cou", "poignet de main", "épaule", "mâchoire", "clavicule",
               "oreille", "joue", "tempe", "main", "gorge", "genou",
               "cheville"],
        "pt": ["pescoço", "pulso", "ombro", "queixo", "clavícula",
               "orelha", "bochecha", "têmpora", "mão", "garganta", "joelho",
               "tornozelo"],
    },
    "body_me": {
        "es": ["manos", "boca", "pecho", "brazos", "nuca", "hombros",
               "dedos", "labio inferior", "cintura", "espalda", "cabello",
               "muslos"],
        "fr": ["mains", "bouche", "poitrine", "bras", "nuque", "épaules",
               "doigts", "lèvre inférieure", "taille", "dos", "cheveux",
               "genoux"],
        "pt": ["mãos", "boca", "peito", "braços", "nuca", "ombros",
               "dedos", "lábio inferior", "cintura", "costas", "cabelo",
               "coxas"],
    },
    "touch": {
        "es": ["beso", "toque", "mordisco", "caricia", "abrazo", "susurro",
               "mirada", "roce", "trazo", "presión", "roce lento", "agarre"],
        "fr": ["baiser", "contact", "morsure", "caresse", "étreinte",
               "murmure", "coup d'œil", "effleurement", "trace", "pression",
               "caresse lente", "prise"],
        "pt": ["beijo", "toque", "mordida", "carícia", "abraço", "sussurro",
               "olhar", "roçar", "traço", "pressão", "roçar devagar",
               "segurar"],
    },
    "feeling": {
        "es": ["escalofrío", "rubor", "suspiro", "calor", "aliento", "latido",
               "ansia", "silencio", "temblor", "sonrojo", "jadeo", "dolor"],
        "fr": ["frisson", "rougeur", "soupir", "chaleur", "souffle", "pouls",
               "envie", "silence", "tremblement", "vertige", "gémissement",
               "courbature"],
        "pt": ["arrepio", "rubor", "suspiro", "calor", "fôlego", "batida",
               "vontade", "silêncio", "tremor", "calor sobe", "sufoco",
               "dores"],
    },
    "word": {
        "es": ["secreto", "anhelo de un deseo", "confesión", "fantasía",
               "promesa", "temor", "deseo", "recuerdo", "verdad", "añoranza",
               "pregunta", "respuesta"],
        "fr": ["secret", "vœu", "aveu", "rêve", "serment", "crainte",
               "désir", "souvenir", "vérité", "nostalgie", "question",
               "réponse"],
        "pt": ["segredo", "desejo", "confissão", "fantasia", "promessa",
               "medo", "ânsião", "memória", "verdade", "saudade",
               "pergunta", "resposta"],
    },
    "clothing": {
        "es": ["botón", "cuello de camisa", "cremallera", "cinturón", "puño de manga",
               "cinta", "encaje", "tirante", "corbata", "dobladillo",
               "costura", "broche"],
        "fr": ["bouton", "col", "fermeture éclair", "ceinture", "poignet",
               "ruban", "dentelle", "bretelle", "cravate", "ourlet",
               "couture", "attache"],
        "pt": ["botão", "gola", "zíper", "cinto", "punho de manga",
               "fita", "lace", "alça", "gravata", "barra", "costura",
               "fecho"],
    },
    "crave": {
        # 0 contact, 1 presence, 2 voice, 3 eyes, 4 skin, 5 nearness,
        # 6 surrender, 7 closeness, 8 tenderness, 9 lips, 10 weight,
        # 11 warmth. Each language picks a word that is not used anywhere
        # else in the same language.
        "es": ["contacto", "presencia", "voz", "ojos", "piel", "cercanía",
               "rendición", "intimidad", "ternura", "labios", "peso",
               "calidez"],
        "fr": ["rapprochement", "présence", "voix", "regard", "peau",
               "proximité", "abandon", "intimité", "tendresse", "lèvres",
               "poids", "chaleur du corps"],
        "pt": ["contato", "presença", "voz", "olhos", "pele", "proximidade",
               "rendição", "intimidade", "ternura", "lábios", "peso",
               "calor do corpo"],
    },
}

# After realignment the banks are disjoint per language, so only the few
# same-body-part repeats need renaming.
REPLACEMENTS = '''REPLACEMENTS = {
    # The slot banks are aligned across languages now, so a word may repeat
    # inside one language only where two banks name the same body part.
    "en": {
        "body_me": {"neck": "nape"},
    },
    "zh": {
        "body_me": {"颈": "后颈"},
    },
    "zh_tw": {
        "body_me": {"颈": "後頸"},
    },
    "ja": {
        "body_me": {"肩": "肩甲骨"},
    },
    "ko": {
        "body_me": {"목": "목덜미", "어깨": "어깨뼈"},
    },
}
'''


def check():
    """Every word must be unique inside a language."""
    ok = True
    for lang in ("es", "fr", "pt"):
        seen = {}
        for bank, perlang in ALIGNED.items():
            for w in perlang[lang]:
                seen.setdefault(w, []).append(bank)
        dup = {w: b for w, b in seen.items() if len(b) > 1}
        if dup:
            ok = False
            print(f"  {lang}: repeated word -> {dup}")
        else:
            print(f"  {lang}: no repeats")
    return ok


def main():
    if not check():
        raise SystemExit("resolve the repeated words first")

    src = io.open(PATH, encoding="utf-8").read()

    for lang in ("es", "fr", "pt"):
        anchor = f'BANKS4["{lang}"] = {{'
        a = src.index(anchor)
        b = src.index("\n}", a)
        block = src[a:b]
        for bank, perlang in ALIGNED.items():
            words = perlang[lang]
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

    a = src.index("REPLACEMENTS = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + REPLACEMENTS + src[b:]

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("banks realigned")


if __name__ == "__main__":
    main()
