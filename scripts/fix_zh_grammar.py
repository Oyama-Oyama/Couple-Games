#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix Chinese / Traditional-Chinese templates that read ungrammatically.

Reading every generated question surfaced defects the tag system cannot
express:

  "你更想要我对你呼吸轻柔一点"  -> missing 的 before a noun phrase
  "把你的目光这个词说出口"      -> clumsy "X 这个词" construction
  "如果这是最后一夜，你的低语你会想念什么" -> stacked 的, no connector
  "你想带着你的回答，把我们带去哪里"      -> "带着回答" does not fit

Chinese needs a 的 before a noun phrase, so templates that put a slot
directly after a preposition are rewritten with 的.
"""
import io
import re

PATH = "gen_v4_data.py"

# (family, template) -> {lang: new template}
REWRITES = {
    # "对你X轻柔一点" -> "对你的X轻柔一点"
    (11, 0): {
        "zh": "你更想要我对你的{X}轻柔一点，还是大胆一点？",
        "zh_tw": "你更想要我對你的{X}輕柔一點，還是大膽一點？",
    },
    # "把你的X这个词说出口" -> "说出'你的X'这个词"
    (5, 1): {
        "zh": "把『你的{X}』这个词说出口。",
        "zh_tw": "把『你的{X}』這個詞說出口。",
    },
    # "如果这是最后一夜，你的X你会想念什么" -> 加连接，句子通顺
    (15, 2): {
        "zh": "如果这是最后一夜，你的{X}，你会想念哪一点？",
        "zh_tw": "如果這是最後一夜，你的{X}，你會想念哪一點？",
    },
    # "你想带着你的X，把我们带去哪里" -> "你想用你的X把我们带去哪里"
    (8, 0): {
        "zh": "你想用你的{X}，把我们带到哪里？",
        "zh_tw": "你想用你的{X}，把我們帶到哪裡？",
    },
    # "告诉我一件关于你的X、你觉得安心能说出口的事" -> 顺一下语序
    (12, 2): {
        "zh": "告诉我一件关于你的{X}的事——是你觉得安心能说出口的那种。",
        "zh_tw": "告訴我一件關於你的{X}的事——是你覺得安心能說出口的那種。",
    },
    # "跟我讲讲你的X背后的故事" -> 动词性槽位需要更顺的语序
    (7, 0): {
        "zh": "跟我讲讲，你的{X}背后有什么故事？",
        "zh_tw": "跟我講講，你的{X}背後有什麼故事？",
    },
    # "你的X，是不是你从没说出口的那件事" -> 加助词更自然
    (17, 1): {
        "zh": "你的{X}，是不是那件你从没说出口的事？",
        "zh_tw": "你的{X}，是不是那件你從沒說出口的事？",
    },
    # "如果我更懂你的X，那意味着什么" -> 动词性槽位语序
    (7, 1): {
        "zh": "如果我更懂你的{X}，那意味着什么？",
        "zh_tw": "如果我更懂你的{X}，那意味著什麼？",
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
            print(f"  {lang} fam{fam} t{tidx}: {text}")
    io.open(PATH, "w", encoding="utf-8").write(src)
    print(f"applied {n} rewrites")


if __name__ == "__main__":
    main()
