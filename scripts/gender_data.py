#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grammatical gender and number for the Romance slot words.

Kept in its own module so that editing gen_v4_data.py cannot remove it.
Several scripts rewrite blocks in that file, and an earlier version of one
of them deleted this table by accident.

Feminine nouns are listed explicitly; everything else is masculine, which
is the right default for the slot vocabulary here.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MASCULINE = {
    "es": (
       "cuello ""muñeca ""hombro ""mandíbula ""clavícula ""oreja "
       "mejilla ""sien ""mano ""garganta ""rodilla ""tobillo ""pecho "
       "brazos ""nuca ""hombros ""dedos ""cintura ""espalda ""cabello "
       "muslos ""manos ""beso ""toque ""mordisco ""caricia ""abrazo "
       "susurro ""mirada ""roce ""trazo ""presión ""agarre "
       "escalofrío ""rubor ""suspiro ""aliento ""latido ""temblor "
       "sonrojo ""jadeo ""dolor ""botón ""cremallera ""cinturón "
       "cinta ""encaje ""tirante ""corbata ""dobladillo ""costura "
       "broche ""secreto ""confesión ""fantasía ""promesa ""temor "
       "deseo ""recuerdo ""verdad ""añoranza ""pregunta ""respuesta "
       "contacto ""presencia ""voz ""ojos ""piel ""cercanía "
       "rendición ""intimidad ""ternura ""peso ""calidez ""calor "
       "ansia ""silencio ""anhelo ""lento ""manga ""camisa ""cuello "
       "puño "
    ),
    "fr": (
       "cou ""poignet ""épaule ""mâchoire ""clavicule ""oreille ""joue "
       "tempe ""main ""gorge ""genou ""cheville ""mains ""poitrine "
       "bras ""nuque ""épaules ""doigts ""taille ""dos ""cheveux "
       "genoux ""baiser ""contact ""morsure ""caresse ""étreinte "
       "murmure ""coup ""d'œil ""effleurement ""trace ""pression "
       "prise ""frisson ""rougeur ""soupir ""souffle ""pouls "
       "tremblement ""vertige ""gémissement ""courbature ""bouton "
       "fermeture ""éclair ""ceinture ""ruban ""dentelle ""bretelle "
       "cravate ""ourlet ""couture ""attache ""secret ""aveu ""rêve "
       "serment ""crainte ""désir ""souvenir ""vérité ""nostalgie "
       "question ""réponse ""rapprochement ""présence ""voix ""regard "
       "peau ""proximité ""abandon ""intimité ""tendresse ""poids "
       "chaleur ""envie ""silence ""vœu ""col ""lent ""bouche "
    ),
    "pt": (
       "pescoço ""pulso ""ombro ""queixo ""clavícula ""orelha "
       "bochecha ""têmpora ""mão ""garganta ""joelho ""tornozelo "
       "mãos ""peito ""braços ""nuca ""ombros ""dedos ""cintura "
       "costas ""cabelo ""coxas ""beijo ""toque ""mordida ""carícia "
       "abraço ""sussurro ""olhar ""roçar ""traço ""pressão ""segurar "
       "arrepio ""rubor ""suspiro ""fôlego ""batida ""tremor ""calor ""anseio "
       "sobe ""sufoco ""dores ""botão ""zíper ""cinta ""lace ""alça "
       "gravata ""barra ""costura ""fecho ""segredo ""confissão "
       "fantasia ""promessa ""medo ""ânsiao ""memória ""verdade "
       "saudade ""pergunta ""resposta ""contato ""presença ""voz "
       "olhos ""pele ""proximidade ""rendição ""intimidade ""ternura "
       "peso ""vontade ""silêncio ""gola ""cinto ""manga ""devagar "
       "beijo ""desejo ""fita ""punho ""ânsião ""corpo "
    ),
}

FEMININE = {
    "es": (
       "ansia ""añoranza ""boca ""calidez ""caricia ""cercanía ""cinta ""ilusión "
       "cintura ""clavícula ""confesión ""corbata ""costura "
       "cremallera ""espalda ""fantasía ""garganta ""mandíbula ""mano "
       "manos ""mejilla ""mirada ""muñeca ""nuca ""oreja ""piel "
       "pregunta ""presencia ""promesa ""rendición ""respuesta "
       "rodilla ""sien ""ternura ""verdad ""voz "
    ),
    "fr": (
       "attache ""bretelle ""caresse ""ceinture ""chaleur ""cheville "
       "clavicule ""courbature ""couture ""crainte ""cravate "
       "dentelle ""envie ""gorge ""intimité ""joue ""main ""mains "
       "morsure ""mâchoire ""nostalgie ""nuque ""oreille ""peau "
       "poitrine ""prise ""proximité ""présence ""question ""rougeur "
       "réponse ""taille ""tempe ""tendresse ""trace ""voix ""vérité "
       "épaule ""épaules ""étreinte "
    ),
    "pt": (
       "alça ""barra ""batida ""boca ""bochecha ""carícia ""cintura ""dor ""lingerie "
       "clavícula ""confissão ""costas ""coxas ""dores ""fantasia "
       "fita ""garganta ""gola ""gravata ""intimidade ""memória "
       "mordida ""mão ""mãos ""nuca ""onda ""orelha ""pele ""pergunta "
       "pressão ""ardência ""presença ""promessa ""proximidade ""rendição ""resposta "
       "saudade ""ternura ""têmpora ""verdade ""vontade ""voz ""ânsião "
    ),
}

PLURAL = {
    "es": (
       "manos ""labios ""ojos ""brazos ""hombros ""dedos ""muslos "
    ),
    "fr": (
       "mains ""lèvres ""épaules ""doigts ""cheveux ""genoux "
    ),
    "pt": (
       "mãos ""lábios ""olhos ""braços ""ombros ""dedos ""coxas "
    ),
}


def build(banks):
    """Return {lang: {word: (gender, number)}} for the given slot banks."""
    out = {}
    for lang in ("es", "fr", "pt"):
        masc = set(MASCULINE[lang].split())
        fem = set(FEMININE[lang].split())
        plur = set(PLURAL[lang].split())
        table = {}
        for bank, slots in banks.get(lang, {}).items():
            for w in slots:
                head = w.split(" ")[0]
                if w in fem or head in fem:
                    g = "f"
                elif w in masc or head in masc:
                    g = "m"
                else:
                    g = "m"
                table[w] = (g, "p" if (w in plur or head in plur) else "s")
        out[lang] = table
    return out
