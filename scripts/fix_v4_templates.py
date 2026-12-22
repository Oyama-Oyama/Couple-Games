#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rewrite semantically broken v4 templates in place, by (family, template)
index, across all eight languages.

Only the frames whose meaning breaks down when crossed with a legal slot are
replaced. Each new frame stays answerable: it asks about the partner, asks
for a feeling, or asks for a small action, and uses gentle rather than
commanding wording.
"""
import io
import re

PATH = "gen_v4_data.py"

# (family, template_index) -> {lang: new template}
REWRITES = {
    # "念出你的重量 / whisper / ear" — you cannot "say" a weight or a gaze.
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
    # "说到你的重量，你要怎么说'还要'" — a weight cannot ask for more.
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
    # "发出什么声音" — only feelings and actions have a sound.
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
    # "别移开视线" — commanding; make it an invitation.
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
    # "只有你的疑问最重要" — an abstract noun needs a gentler frame.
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
    # "你的X想要轻柔还是重" — a body part cannot want anything.
    (11, 0): {
        "en": "Would you rather I be gentle with your {X}, or a little bolder?",
        "zh": "你更想要我对你{X}轻柔一点，还是大胆一点？",
        "zh_tw": "你更想要我對你{X}輕柔一點，還是大膽一點？",
        "ja": "あなたの{X}には、優しくした方がいい？もう少し大胆に？",
        "ko": "네 {X}에는 부드럽게 해줬으면 해, 아니면 조금 더大胆하게?",
        "es": "¿Prefieres que sea suave con tu {X}, o un poco más atrevido?",
        "fr": "Tu préfères que je sois doux avec ton {X}, ou un peu plus audacieux ?",
        "pt": "Você prefere que eu seja suave com seu {X}, ou um pouco mais ousado?",
    },
    # "哪个X会留在你心里" — ask for a feeling or a word, not a body part.
    (1, 1): {
        "en": "After tonight, which {X} will stay with you the longest?",
        "zh": "今晚过后，哪个{X}会在你心里停留最久？",
        "zh_tw": "今晚過後，哪個{X}會在你心裡停留最久？",
        "ja": "今夜のあと、どの{X}が最も心に残る？",
        "ko": "오늘 밤 지나면 어떤 {X}이 가장 오래 남을 것 같아?",
        "es": "Después de esta noche, ¿qué {X} se quedará contigo más tiempo?",
        "fr": "Après cette nuit, quel {X} restera le plus longtemps avec toi ?",
        "pt": "Depois desta noite, qual {X} fica com você por mais tempo?",
    },
    # "你对我的X会是什么感觉" — keep it about the partner noticing you.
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
    # "你的X会发出什么声音" handled above; family13 t2 needs a friendlier frame.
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
}


def main():
    src = io.open(PATH, encoding="utf-8").read()
    applied = 0
    for (fam, tidx), per_lang in sorted(REWRITES.items()):
        for lang, new in per_lang.items():
            marker = f'CYCLES4["{lang}"]'
            start = src.index(marker)
            # Scope to this language's own block: it ends where the next
            # CYCLES4[...] entry (or the module tail) begins.
            nxt = src.find('\nCYCLES4["', start + len(marker))
            block_end = nxt if nxt != -1 else len(src)
            fam_markers = list(re.finditer(
                r'\n    \["(TRUTH|DARE|CONNECTION|DESIRE_MATCH)",',
                src[start:block_end]))
            if fam >= len(fam_markers):
                print(f"  MISS {lang} fam{fam} (only {len(fam_markers)} families)")
                continue
            fam_start = start + fam_markers[fam].start()
            fam_end = (start + fam_markers[fam + 1].start()
                       if fam + 1 < len(fam_markers) else block_end)
            block = src[fam_start:fam_end]
            # The three templates are the last string list of the family entry:
            # find the "[\n ... {X} ... ]" array that holds them.
            arr_start = block.rfind('], [')
            arr_start = arr_start + len('], [') if arr_start != -1 else 0
            arr_end = block.rfind(']]')
            arr = block[arr_start:arr_end if arr_end != -1 else len(block)]
            tpl_markers = list(re.finditer(
                r'"((?:[^"\\]|\\.)*\{X\}(?:[^"\\]|\\.)*)"', arr))
            if len(tpl_markers) != 3:
                print(f"  MISS {lang} fam{fam}: {len(tpl_markers)} templates found")
                continue
            m = tpl_markers[tidx]
            old = m.group(1)
            new_escaped = new.replace('"', '\\"')
            src = (src[:fam_start] + block[:arr_start + m.start(1)] + new_escaped
                   + block[arr_start + m.end(1):] + src[fam_end:])
            applied += 1
            print(f"  {lang} fam{fam} t{tidx}: {old[:44]!r} -> {new[:44]!r}")
    io.open(PATH, "w", encoding="utf-8").write(src)
    print(f"applied {applied} rewrites")


if __name__ == "__main__":
    main()
