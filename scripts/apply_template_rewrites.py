#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-apply every template rewrite made in this session.

Restoring gen_v4_data.py from the session transcript also restored the
original template text, so the rewrites that fixed real defects have to be
re-applied. They are collected here so the fix lives in one place and can be
re-run safely.
"""
import io
import re

PATH = "gen_v4_data.py"

REWRITES = {
    # ---- family 3 t2: "say your X out loud" needs a sayable noun ----------
    (3, 2): {
        "en": "When I bring up your {X}, what do you feel?",
        "zh": "当我提起你的{X}，你是什么感觉？",
        "zh_tw": "當我提起你的{X}，你是什麼感覺？",
        "ja": "僕があなたの{X}のことを話すと、どんな気持ち？",
        "ko": "내가 네 {X}을 꺼내서 말하면, 어떤 기분이 들어?",
        "es": "Cuando menciono tu {X}, ¿qué sientes?",
        "fr": "Quand j'évoque ton {X}, que ressens-tu ?",
        "pt": "Quando eu menciono seu {X}, o que você sente?",
    },
    # ---- family 14 t1: a weight cannot ask for more -----------------------
    (14, 1): {
        "en": "When your {X} makes you want more, what do you say?",
        "zh": "当你的{X}让你想要更多时，你会怎么说？",
        "zh_tw": "當你的{X}讓你想要更多時，你會怎麼說？",
        "ja": "あなたの{X}がもっと欲しくなったとき、何て言う？",
        "ko": "네 {X}이 더 보고 싶어질 때, 뭐라고 해?",
        "es": "Cuando tu {X} te pide más, ¿qué dices?",
        "fr": "Quand ton {X} t'en demande plus, tu dis quoi ?",
        "pt": "Quando seu {X} pede mais, o que você diz?",
    },
    # ---- family 14 t2: only feelings have a sound -------------------------
    (14, 2): {
        "en": "When you're honest about your {X}, what changes in you?",
        "zh": "当你坦诚面对自己的{X}，你会有什么变化？",
        "zh_tw": "當你坦誠面對自己的{X}，你會有什麼變化？",
        "ja": "自分の{X}について正直に言うと、何が変わる？",
        "ko": "네 {X}에 대해 솔직히 말하면, 뭐가 달라져?",
        "es": "Cuando eres sincero con tu {X}, ¿qué cambia en ti?",
        "fr": "Quand tu es sincère sur ton {X}, qu'est-ce qui change en toi ?",
        "pt": "Quando você é sincero sobre seu {X}, o que muda em você?",
    },
    # ---- family 19 t1: commanding -> invitation ---------------------------
    (19, 1): {
        "en": "While I look at your {X}, would you stay close?",
        "zh": "我看着你的{X}时，你会愿意靠近一点吗？",
        "zh_tw": "我看著你的{X}時，你會願意靠近一點嗎？",
        "ja": "僕があなたの{X}を見ている間、そばにいてくれる？",
        "ko": "내가 네 {X}을 보고 있는 동안, 가까이 있어 줄래?",
        "es": "Mientras miro tu {X}, ¿te quedarías cerca?",
        "fr": "Pendant que je regarde ton {X}, tu resterais près de moi ?",
        "pt": "Enquanto olho seu {X}, você ficaria por perto?",
    },
    # ---- family 19 t2: an abstract noun needs a gentler frame -------------
    (19, 2): {
        "en": "Let this moment be about your {X} and nothing else.",
        "zh": "让这一刻，只关于你的{X}。",
        "zh_tw": "讓這一刻，只關於你的{X}。",
        "ja": "この瞬間は、あなたの{X}のことだけにしよう。",
        "ko": "이 순간은, 네 {X}에 대해서만 하자.",
        "es": "Que este momento sea solo sobre tu {X}.",
        "fr": "Que ce moment ne soit qu'à propos de ton {X}.",
        "pt": "Que este momento seja só sobre o seu {X}.",
    },
    # ---- family 11 t0: a body part cannot want anything -------------------
    (11, 0): {
        "en": "Would you rather I be gentle with your {X}, or a little bolder?",
        "zh": "你更想要我对你的{X}轻柔一点，还是大胆一点？",
        "zh_tw": "你更想要我對你的{X}輕柔一點，還是大膽一點？",
        "ja": "あなたの{X}には、優しくした方がいい？もう少し大胆に？",
        "ko": "네 {X}에는 부드럽게 해줬으면 해, 아니면 조금 더 대담하게?",
        "es": "¿Prefieres que sea suave con tu {X}, o un poco más atrevido?",
        "fr": "Tu préfères que je sois doux avec ton {X}, ou un peu plus audacieux ?",
        "pt": "Você prefere que eu seja suave com seu {X}, ou um pouco mais ousado?",
    },
    # ---- family 1 t1: number-neutral -------------------------------------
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
    # ---- family 2 t2: number-neutral -------------------------------------
    (2, 2): {
        "en": "If I tell you how much I want your {X}, what do you say?",
        "zh": "如果我告诉你我有多想要你的{X}，你会怎么说？",
        "zh_tw": "如果我告訴你我有多想要你的{X}，你會怎麼說？",
        "ja": "僕があなたの{X}が欲しいって言ったら、何て返す？",
        "ko": "내가 네 {X}을 정말 좋아한다고 말하면, 뭐라고 해?",
        "es": "Si te digo cuánto deseo tu {X}, ¿qué respondes?",
        "fr": "Si je te dis à quel point je veux ton {X}, tu réponds quoi ?",
        "pt": "Se eu disser o quanto desejo o seu {X}, o que você responde?",
    },
    # ---- family 13 t2: gentler ------------------------------------------
    (13, 2): {
        "en": "Describe your {X} in three soft words.",
        "zh": "用三个温柔的词形容你的{X}。",
        "zh_tw": "用三個溫柔的詞形容你的{X}。",
        "ja": "あなたの{X}を三つのやさしい言葉で表して。",
        "ko": "네 {X}을 세 개의 부드러운 말로 표현해줘.",
        "es": "Describe tu {X} con tres palabras suaves.",
        "fr": "Décris ton {X} avec trois mots doux.",
        "pt": "Descreva seu {X} com três palavras suaves.",
    },
    # ---- family 12 t1: number-neutral ("X says stop") --------------------
    (12, 1): {
        "en": "Do you trust me to notice when you need {X} to slow down?",
        "zh": "你信我能察觉到你需要我的{X}慢下来吗？",
        "zh_tw": "你信我能察覺到你需要我的{X}慢下來嗎？",
        "ja": "あなたが{X}をゆっくりしてほしいとき、僕に伝わると思う？",
        "ko": "네 {X}을 천천히 해줬으면 하는 걸 내가 알아챌 수 있다고 믿어?",
        "es": "¿Confías en que notaré cuando necesites tu {X} más despacio?",
        "fr": "As-tu confiance que je capterai quand tu voudras ton {X} plus doucement ?",
        "pt": "Você confia que eu vou perceber quando precisar do seu {X} mais devagar?",
    },
    # ---- family 12 t2: gentler ------------------------------------------
    (12, 2): {
        "en": "Tell me one thing about your {X} that you feel safe sharing.",
        "zh": "告诉我一件关于你的{X}的事——是你觉得安心能说出口的那种。",
        "zh_tw": "告訴我一件關於你的{X}的事——是你覺得安心能說出口的那種。",
        "ja": "あなたの{X}について、安心して話せることを一つ教えて。",
        "ko": "네 {X}에 대해 안심하고 말할 수 있는 걸 하나 알려줘.",
        "es": "Cuéntame algo sobre tu {X} que te resulte seguro decir.",
        "fr": "Dis-moi une chose sur ton {X} que tu te sentes libre de dire.",
        "pt": "Me conte algo sobre seu {X} que você se sinta à vontade para dizer.",
    },
    # ---- family 8 t0: gentler -------------------------------------------
    (8, 0): {
        "en": "Where would you like us to go with your {X}?",
        "zh": "你想用你的{X}，把我们带到哪里？",
        "zh_tw": "你想用你的{X}，把我們帶去哪裡？",
        "ja": "あなたの{X}を持って、どこへ連れて行きたい？",
        "ko": "네 {X}을 데리고 어디로 가고 싶어?",
        "es": "¿Adónde te gustaría que llegáramos con tu {X}?",
        "fr": "Où aimerais-tu nous emmener avec ton {X} ?",
        "pt": "Para onde você gostaria de me levar com seu {X}?",
    },
    # ---- family 5 t1: gentler Chinese wording ----------------------------
    (5, 1): {
        "zh": "把『你的{X}』这个词说出口。",
        "zh_tw": "把『你的{X}』這個詞說出口。",
    },
    # ---- family 7 t0 / t1: Chinese word order ----------------------------
    (7, 0): {
        "zh": "跟我讲讲，你的{X}背后有什么故事？",
        "zh_tw": "跟我講講，你的{X}背後有什麼故事？",
    },
    (7, 1): {
        "zh": "如果我更懂你的{X}，那意味着什么？",
        "zh_tw": "如果我更懂你的{X}，那意味著什麼？",
    },
    # ---- family 15 t2: Chinese connector ---------------------------------
    (15, 2): {
        "zh": "如果这是最后一夜，你的{X}，你会想念哪一点？",
        "zh_tw": "如果這是最後一夜，你的{X}，你會想念哪一點？",
    },
    # ---- family 17 t1: Chinese wording ------------------------------------
    (17, 1): {
        "zh": "你的{X}，是不是那件你从没说出口的事？",
        "zh_tw": "你的{X}，是不是那件你從沒說出口的事？",
    },
    # ---- family 2 t1 / 15 t1 / 17 t1 / 18 t2: number-neutral (Romance) ----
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
    (17, 1): {
        "en": "Is your {X} the thing you never say out loud?",
        "zh": "你的{X}，是不是那件你从没说出口的事？",
        "zh_tw": "你的{X}，是不是那件你從沒說出口的事？",
        "ja": "あなたの{X}は、口にすることのないこと？",
        "ko": "네 {X}이 말 한 번도 한 적 없는 그거야?",
        "es": "¿Es tu {X} eso que nunca dices en voz alta?",
        "fr": "Ton {X}, est-ce ce que tu ne dis jamais ?",
        "pt": "Seu {X} é aquilo que você nunca diz em voz alta?",
    },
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
    fams = list(re.finditer(
        r'\n    \["(TRUTH|DARE|CONNECTION|DESIRE_MATCH)",', src[start:end]))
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
    for (fam, tidx), per_lang in sorted(REWRITES.items()):
        for lang, text in per_lang.items():
            src = set_in_lang(src, lang, fam, tidx, text)
            n += 1
    io.open(PATH, "w", encoding="utf-8").write(src)
    print(f"applied {n} template rewrites")


if __name__ == "__main__":
    main()
