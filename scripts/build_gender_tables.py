#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Romance gender/number table from the slot banks themselves.

The table used to be hand-maintained, which meant it drifted: words added to
a bank later were never classified, and "ton lacets" came out instead of
"tes lacets". Deriving the table from the banks removes that class of bug -
a word cannot be missing from the table, because the table is built from
the words.

Gender comes from the curated lists below; everything else is derived.
"""
import io
import sys

sys.path.insert(0, ".")

PATH = "gen_v4_data.py"

# Masculine / feminine words per language, spelled exactly as they appear in
# the banks. A word not listed here is reported by the script.
MASCULINE = {
    "es": """cuello muñeca hombro mandíbula clavícula oreja mejilla sien mano garganta
        rodilla tobillo pecho brazos nuca hombros dedos cintura espalda cabello
        muslos beso toque mordisco caricia abrazo susurro mirada roce trazo
        presión agarre escalofrío rubor suspiro aliento latido temblor sonrojo
        jadeo dolor botón cremallera cinturón cinta encaje tirante corbata
        dobladillo costura broche secreto confesión fantasía promesa temor
        deseo recuerdo verdad añoranza pregunta respuesta contacto presencia voz
        ojos piel cercanía rendición intimidad ternura peso calidez calor ansia
        silencio anhelo lento manga camisa cuello puño manos""",
    "fr": """cou poignet épaule mâchoire clavicule oreille joue tempe main gorge
        genou cheville mains poitrine bras nuque épaules doigts taille dos
        cheveux genoux baiser contact morsure caresse étreinte murmure coup
        d'œil effleurement trace pression prise frisson rougeur soupir souffle
        pouls tremblement vertige gémissement courbature bouton fermeture
        éclair ceinture ruban dentelle bretelle cravate ourlet couture attache
        secret aveu rêve serment crainte désir souvenir vérité nostalgie
        question réponse rapprochement présence voix regard peau proximité
        abandon intimité tendresse poids chaleur envie silence vœu col lent
        bouche""",
    "pt": """pescoço pulso ombro queixo clavícula orelha bochecha têmpora mão
        garganta joelho tornozelo peito braços nuca ombros dedos cintura costas
        cabelo coxas beijo toque mordida carícia abraço sussurro olhar roçar
        traço pressão segurar arrepio rubor suspiro fôlego batida tremor
        calor sobe sufoco dores botão zíper cinta lace alça gravata barra
        costura fecho segredo confissão fantasia promessa medo ânsiao memória
        verdade saudade pergunta resposta contato presença voz olhos pele
        proximidade rendição intimidade ternura peso vontade silêncio gola
        cinto manga devagar beijo desejo fita mãos punho ânsio""",
}

FEMININE = {
    "es": "boca labios labio inferior",
    "fr": "bouche lèvre lèvre inférieure lèvres",
    "pt": "boca lábios lábio inferior",
}

PLURAL = {
    "es": "manos labios brazos hombros dedos muslos",
    "fr": "mains lèvres épaules doigts cheveux genoux",
    "pt": "mãos lábios braços ombros dedos coxas",
}


def main():
    import gen_v4_data as v

    lines = ["GENDER4 = {"]
    for lang in ("es", "fr", "pt"):
        masc = set(MASCULINE[lang].split())
        fem = set(FEMININE[lang].split())
        plur = set(PLURAL[lang].split())

        # Words the banks actually use, grouped by their gender.
        used = set()
        for bank, slots in v.BANKS4[lang].items():
            used.update(slots)

        unknown = sorted(w for w in used
                         if w not in masc and w not in fem
                         and w.split(" ")[0] not in masc
                         and w.split(" ")[0] not in fem)
        if unknown:
            print(f"  {lang}: unclassified -> {unknown}")

        def emit(words):
            """Render a word list as an implicitly-concatenated string."""
            out = []
            cur = "             "
            for w in sorted(words):
                item = f'"{w}" '
                if len(cur) + len(item) > 74:
                    out.append(cur.rstrip())
                    cur = "             "
                cur += item
            if cur.strip():
                out.append(cur.rstrip())
            return "\n".join(out)

        # Only list the words the banks use, so the table has no stale entries.
        m_words = sorted(w for w in masc
                         if w in used or w.split(" ")[0] in used)
        f_words = sorted(w for w in fem
                         if w in used or w.split(" ")[0] in used)
        lines.append(f'    "{lang}": {{')
        lines.append('        "m": ' + emit(m_words))
        lines.append('        "f": ' + emit(f_words))
        lines.append("    },")
    lines.append("}")

    # The number table follows the same derivation.
    plines = ["PLURAL4 = {"]
    for lang in ("es", "fr", "pt"):
        used = set()
        for bank, slots in v.BANKS4[lang].items():
            used.update(slots)
        words = sorted(w for w in PLURAL[lang].split() if w in used)
        cur = "        "
        items = []
        for w in words:
            item = f'"{w}", '
            if len(cur) + len(item) > 74:
                items.append(cur.rstrip())
                cur = "        "
            cur += item
        if cur.strip():
            items.append(cur.rstrip().rstrip(","))
        plines.append('    "' + lang + '": {' + " ".join(items) + "},")
    plines.append("}")

    src = io.open(PATH, encoding="utf-8").read()
    a = src.index("GENDER4 = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + "\n".join(lines) + src[b:]

    a = src.index("PLURAL4 = {")
    b = src.index("\n}\n", a) + 3
    src = src[:a] + "\n".join(plines) + src[b:]

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("GENDER4 / PLURAL4 rebuilt from the banks")


if __name__ == "__main__":
    main()
