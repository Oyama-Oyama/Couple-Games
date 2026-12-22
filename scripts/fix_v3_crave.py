#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix the v3 craving bank and the frames that use it.

Two problems, both visible in the combination matrix:

  "说出来：你想要你把手覆上来。"   the first craving slot was a verb phrase
                                   ("your hands on me") among possessive noun
                                   phrases, and the frame adds another "你的"
  "说出来：你想要你的嘴唇。"      the frame reads "你 + 你的X", which stacks
                                   two possessives

The bank is made uniform - every entry a possessive noun phrase - and the
frames are reworded so the slot is the thing itself, not something you
want after "你".
"""
import io

PATH = "gen_v3_data.py"

# The first craving slot was a verb phrase in every language; make it a
# possessive noun phrase like the rest of the bank.
CRAVE_FIX = {
    "en": ('your hands on me', 'your hands'),
    "zh": ('你把手覆上来', '你的手掌'),
    "zh_tw": ('你把手覆上來', '你的手掌'),
    "ja": ('君の手が触れること', '君の手'),
    "ko": ('네 손이 닿는 게', '네 손'),
    "es": ('tus manos sobre mí', 'tus manos'),
    "fr": ('tes mains sur moi', 'tes mains'),
    "pt": ('suas mãos em mim', 'suas mãos'),
}

# The "say it out loud" frames stacked a possessive inside the slot.
FAM21 = {
    "en": [
        '"Tell me out loud: {X} is what you want.",',
        '"Say it: {X} is what you want more than anything.",',
        '"Convince me you deserve {X} tonight.",',
    ],
    "zh": [
        '"说出来：{X}——这是你想要的吗？",',
        '"说清楚：{X}——你最想要哪一个？",',
        '"说服我，今晚你值得得到{X}。",',
    ],
    "zh_tw": [
        '"說出來：{X}——這是你想要的嗎？",',
        '"說清楚：{X}——你最想要哪一個？",',
        '"說服我，今晚你值得得到{X}。",',
    ],
    "ja": [
        '"声に出して言って：{X}が欲しい。",',
        '"はっきり言って：{X}が一番欲しい。",',
        '"今夜{X}に値するって、僕を説得して。",',
    ],
    "ko": [
        '"말해 봐: {X}가 너한테 소원이라는 거.",',
        '"분명히 말해: {X}가 제일 보고 싶다는 거.",',
        '"오늘 밤 {X}를 받을 자격 있다고 나를 설득해.",',
    ],
    "es": [
        '"Dilo en voz alta: {X} es lo que quieres.",',
        '"Dilo claro: {X} es lo que más quieres.",',
        '"Convénceme de que te mereces {X} esta noche.",',
    ],
    "fr": [
        '"Dis-le à voix haute : {X}, c\'est ce que tu veux.",',
        '"Dis-le clairement : {X}, c\'est ce que tu veux le plus.",',
        '"Convaincs-moi que tu mérites {X} ce soir.",',
    ],
    "pt": [
        '"Diga em voz alta: {X} é o que você quer.",',
        '"Diga com clareza: {X} é o que você mais quer.",',
        '"Convença-me de que você merece {X} hoje à noite.",',
    ],
}


def main():
    src = io.open(PATH, encoding="utf-8").read()

    # 1) Uniform craving bank.
    for lang, (old, new) in CRAVE_FIX.items():
        if old in src:
            src = src.replace(old, new, 1)
            print(f"  {lang}: {old} -> {new}")
        else:
            print(f"  {lang}: MISS {old}")

    # 2) The "say it out loud" frames. They live in the family whose bank
    #    is "crave"; find it by the bank name in the rotation entry.
    import re
    for lang, templates in FAM21.items():
        anchor = src.index(f'ROTATION["{lang}"] = [')
        # Each entry is a list literal; find the one mentioning "crave".
        pos = anchor
        found = False
        while True:
            i = src.find('"crave"', pos)
            if i == -1:
                break
            # The three templates follow the bank name on the next lines.
            j = src.index('"crave"', i)
            seg_start = src.rindex("[", 0, j)
            seg_end = src.index("]", j)
            seg = src[seg_start:seg_end]
            strings = re.findall(r'"((?:[^"\\]|\\.)*)"', seg)
            if len(strings) >= 3:
                # The last three string literals in the segment are the
                # templates.
                tmpl_strs = strings[-3:]
                new_block = ",\n         ".join(templates)
                old_block = seg[seg.rindex('"' + tmpl_strs[0]):]
                src = src[:seg.rindex('"' + tmpl_strs[0])] + new_block + src[seg.rindex('"' + tmpl_strs[0]) + len(old_block):]
                print(f"  {lang}: family rewritten")
                found = True
                break
            pos = i + 1
        if not found:
            print(f"  {lang}: could not locate the craving frames")

    io.open(PATH, "w", encoding="utf-8").write(src)
    print("v3 craving bank and frames fixed")


if __name__ == "__main__":
    main()
