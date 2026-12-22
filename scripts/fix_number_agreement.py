#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rewrite the templates whose slot sits in subject position.

A few frames put the slot where the verb agrees with it in number:
  "quel soupirs restera"  -> needs "quels soupirs resteront"
  "which hands will stay" -> needs "which hands stay"
Rewriting them in a number-neutral way ("what will stay with you", "ce qui
restera") keeps every slot usable without tracking French, Spanish and
Portuguese number agreement on the noun.
"""
import io
import re

PATH = "gen_v4_data.py"

# (family, template) -> {lang: new template}
REWRITES = {
    # "which X will stay with you the longest" -> number-neutral
    (1, 1): {
        "en": "After tonight, what will stay with you the longest: your {X}?",
        "zh": "今晚过后，什么会在你心里停留最久：你的{X}？",
        "zh_tw": "今晚過後，什麼會在你心裡停留最久：你的{X}？",
        "ja": "今夜のあと、何が最も心に残る？——あなたの{X}？",
        "ko": "오늘 밤 지나면, 무엇이 가장 오래 남을 것 같아? 네 {X}?",
        "es": "Después de esta noche, ¿qué se quedará contigo más tiempo: tu {X}?",
        "fr": "Après cette nuit, qu'est-ce qui restera avec toi le plus longtemps : ton {X} ?",
        "pt": "Depois desta noite, o que fica com você por mais tempo: o seu {X}?",
    },
    # "tu X est-il quelque chose..." -> number-neutral
    (2, 1): {
        "en": "Is your {X} something I should ask about first?",
        "zh": "你的{X}，是不是应该先问过你？",
        "zh_tw": "你的{X}，是不是應該先問過你？",
        "ja": "あなたの{X}は、先に聞いてからがいい？",
        "ko": "네 {X}은 먼저 물어보고 나서야 하지 않을까?",
        "es": "¿Tu {X} es algo que conviene preguntar antes?",
        "fr": "Ton {X}, faut-il demander avant ?",
        "pt": "Seu {X} é algo que vale a pena perguntar antes?",
    },
    # "qué de tu X hace que..." -> number-neutral
    (15, 1): {
        "en": "What about your {X} makes this feel private?",
        "zh": "你的{X}，是什么让此刻只属于我们？",
        "zh_tw": "你的{X}，是什麼讓此刻只屬於我們？",
        "ja": "あなたの{X}のどこが、この時間を二人だけのものにする？",
        "ko": "네 {X}의 어떤 점이 이 순간을 우리만의 것으로 만들어?",
        "es": "¿Qué de tu {X} hace que esto sea solo nuestro?",
        "fr": "Qu'est-ce dans ton {X} rend ce moment rien qu'à nous ?",
        "pt": "O que no seu {X} faz este momento ser só nosso?",
    },
    # "tu X es eso que nunca dices" -> number-neutral
    (17, 1): {
        "en": "Is your {X} the thing you never say out loud?",
        "zh": "你的{X}，是不是你从没说出口的那件事？",
        "zh_tw": "你的{X}，是不是你從沒說出口的那件事？",
        "ja": "あなたの{X}は、口にすることのないこと？",
        "ko": "네 {X}이 말 한 번도 한 적 없는 그거야?",
        "es": "¿Es tu {X} eso que nunca dices en voz alta?",
        "fr": "Ton {X}, est-ce ce que tu ne dis jamais ?",
        "pt": "Seu {X} é aquilo que você nunca diz em voz alta?",
    },
    # "dime cuándo tu X se siente seguro" -> number-neutral
    (18, 2): {
        "en": "Tell me when your {X} feels safe with me.",
        "zh": "什么时候你的{X}会对我感到安心？",
        "zh_tw": "什麼時候你的{X}會對我感到安心？",
        "ja": "あなたの{X}が僕のそばで安心するのは、どんなとき？",
        "ko": "네 {X}이 내 옆에서 편안해지는 건 언제야?",
        "es": "Dime cuándo tu {X} se siente seguro conmigo.",
        "fr": "Dis-moi quand ton {X} se sent en sécurité avec moi.",
        "pt": "Me diga quando seu {X} se sente seguro comigo.",
    },
}


def set_in_lang(src, lang, fam, tidx, text):
    marker = f'CYCLES4["{lang}"]'
    start = src.index(marker)
    nxt = src.find('\nCYCLES4["', start + len(marker))
    end = nxt if nxt != -1 else len(src)
    fams = list(re.finditer(r'\n    \["(TRUTH|DARE|CONNECTION|DESIRE_MATCH)",', src[start:end]))
    fs = start + fams[fam].start()
    fe = start + fams[fam + 1].start() if fam + 1 < len(fams) else end
    block = src[fs:fe]
    arr_s = block.rfind('], [') + len('], [')
    arr_e = block.rfind(']]')
    arr = block[arr_s:arr_e]
    ms = list(re.finditer(r'"((?:[^"\\]|\\.)*\{X\}(?:[^"\\]|\\.)*)"', arr))
    if len(ms) != 3:
        raise SystemExit(f"{lang} fam{fam}: {len(ms)} templates")
    m = ms[tidx]
    esc = text.replace('"', '\\"')
    return src[:fs] + block[:arr_s + m.start(1)] + esc + block[arr_s + m.end(1):] + src[fe:]


def main():
    src = io.open(PATH, encoding="utf-8").read()
    n = 0
    for (fam, tidx), per_lang in REWRITES.items():
        for lang, text in per_lang.items():
            src = set_in_lang(src, lang, fam, tidx, text)
            n += 1
            print(f"  {lang} fam{fam} t{tidx}: {text[:52]}")
    io.open(PATH, "w", encoding="utf-8").write(src)
    print(f"applied {n} rewrites")


if __name__ == "__main__":
    main()
