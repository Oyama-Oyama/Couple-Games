#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读扫描器：全局降调替换 campaign 遗留的语法损坏。

历史脚本 gen_tone_rewrite_table.py / gen_append_table2.py 用宽泛正则把
「必须 / 给我 / TOQUE / 舌 / língua / lengua」等词整体替换成
「愿意的话就 / se quiser / 息 / o calor do hálito / el aliento」等，
在七语言 15 个内容文件里留下了大量残句、重复动词与荒谬搭配。

本扫描器只收录**逐条核验过、必然是病句**的高精度特征；正常的邀约式
「愿意的话就再近一点」「se quiser, acércate」「원한다면 언제든 멈출 수 있어」
不会被误报。用法：python scan_tone_corruption.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "content"
LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "pt")

# (label, regex) — 全部来自真实语料，零误报原则
PATTERNS: dict[str, list[tuple[str, str]]] = {
    "zh": [
        ("obey_fragment", r"愿意的话就"),
        ("breath_verb", r"(?:细细|彻底地?|缓慢|极慢地?)气息轻轻拂过|气息轻轻拂过干净"),
        ("kiss_as_verb", r"温柔的吻(?:出|净|干|到|我一下|耳后|于|小腹|大腿|腰窝|锁骨|颈侧|手腕|指尖|唇|眼皮|发际|耳垂|胸口|后背|肩|腰|膝)"),
        ("kiss_double", r"绵长绵长的吻|轻温柔的吻|温柔慢温柔的吻|慢温柔的吻|轻轻轻|轻轻轻轻|温柔轻轻握住"),
        ("along_double", r"用呼吸沿着(?:沿着|和|与|从|彻底|挑逗|和温热)"),
        ("breath_chain", r"用呼吸沿着.{0,20}温柔的吻"),
        ("hold_chain", r"轻轻握住先别动|轻轻握住不松手"),
        ("inline_escape", r"不出声试试[，。]|全程不出声试试|忍住不出声试试"),
        ("double_adj", r"面对面面对面|面对面面对面靠近|温柔温柔|慢慢慢慢"),
        ("literal_pipe", r"\|"),
    ],
    "zh_tw": [
        ("obey_fragment", r"願意的話就"),
        ("breath_verb", r"(?:細細|徹底地?|緩慢|極慢地?)氣息輕輕拂過|氣息輕輕拂過乾淨"),
        ("kiss_as_verb", r"溫柔的吻(?:出|淨|乾|到|我一下|耳後|於|小腹|大腿|腰窩|鎖骨|頸側|手腕|指尖|唇|眼皮|髮際|耳垂|胸口|後背|肩|腰|膝)"),
        ("kiss_double", r"綿長綿長的吻|輕溫柔的吻|溫柔慢溫柔的吻|慢溫柔的吻|輕輕輕|輕輕輕輕|溫柔輕輕握住"),
        ("along_double", r"用呼吸沿著(?:沿著|和|與|從|徹底|挑逗|和溫熱)"),
        ("breath_chain", r"用呼吸沿著.{0,20}溫柔的吻"),
        ("hold_chain", r"輕輕握住先別動|輕輕握住不鬆手"),
        ("inline_escape", r"不出聲試試[，。]|全程不出聲試試|忍住不出聲試試"),
        ("double_adj", r"面對面面對面|溫柔溫柔|慢慢慢慢"),
        ("literal_pipe", r"\|"),
    ],
    "ja": [
        ("breath_chain", r"息を沿わせて.{0,25}息をそっと寄せて|息をそっと寄せて.{0,12}息を沿わせて"),
        ("breath_dup", r"熱い吐息と息を沿わせて|キスと息を沿わせて|湿った息を沿わせて|息を沿わせてねっとり"),
        ("breath_verb", r"息をそっと寄せて(?:取って|とる|る仕草)|息を沿わせてじらすように"),
        ("tongue_lost", r"下唇を息む|唇を息む|息を噛"),
        ("particle_break", r"なぞってを交互に"),
    ],
    "ko": [
        ("breath_chain", r"숨결을 따라.{0,30}숨을 살짝 스치게 해|숨결과 숨결을 따라"),
        ("breath_verb", r"숨을 살짝 스치게 해(?:은|기|되|며|음|주세요로|주세요하고|주세요 번갈아|내세요)"),
        ("breath_dup", r"숨결을 따라(?: 선을|만 | 깔끔히| 부드럽게)"),
    ],
    "es": [
        ("breath_adj", r"con el aliento lenta\b"),
        ("breath_slot", r"dejar que el aliento roz\b"),
        ("obey_verb", r"si quieres (?:Pasar|pasar enseguida|Pasar al instante|cada caricia|'alterna)"),
        ("obey_inline", r"el otro si quieres con una sonrisa|ritmo e si quieres"),
    ],
    "pt": [
        ("touch_lost", r"um se quiser leve de dedos|só por se quiser|só no se quiser|só pelo se quiser"),
        ("obey_verb", r"Mantenha o se quiser|Qual se quiser|qual se quiser|se quiser cada se quiser|ou se quiser apaga|ritmo e se quiser"),
        ("breath_adj", r"(?:pela|com|por) o calor do hálito lenta|Teste da o calor|Círculos lentos o calor"),
    ],
    "en": [
        ("kiss_double", r"gentle soft kisses|light soft kisses|soft soft kiss"),
        ("caress_break", r"slow softly caress|softly caress on inner"),
        ("blindfold_title", r"Blindfold soft kiss Test"),
    ],
}


def iter_texts(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from iter_texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_texts(value)
    elif isinstance(node, str):
        yield node


def main() -> int:
    total = 0
    for lang in LANGS:
        per_lang: list[tuple[str, str, str]] = []
        allow = {
            "zh": r"两人都愿意的话就挑一样|愿意的话就探进衣物内侧贴肤执行|愿意的话就再近一点——你说停|对方愿意的话就锁定眼神|对方愿意的话就只尝试双方都愿意",
            "zh_tw": r"兩人都願意的話就挑一樣|願意的話就探進衣物內側貼膚執行|願意的話就再近一點——你說停|對方願意的話就鎖定眼神|對方願意的話就只嘗試雙方都願意",
        }.get(lang)
        for path in sorted((ROOT / lang).glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            for text in iter_texts(data):
                for label, pat in PATTERNS[lang]:
                    if label == "obey_fragment" and allow and re.search(allow, text):
                        continue
                    if re.search(pat, text):
                        per_lang.append((path.name, label, text))
                        break
        print(f"== {lang}: {len(per_lang)} hits")
        by_label: dict[str, int] = {}
        for _, label, _ in per_lang:
            by_label[label] = by_label.get(label, 0) + 1
        for label, n in sorted(by_label.items(), key=lambda x: -x[1]):
            print(f"   {n:4d}  {label}")
        for fname, label, text in per_lang[:6]:
            print(f"      [{fname}/{label}] {text[:140]}")
        total += len(per_lang)
    print(f"TOTAL HITS: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
