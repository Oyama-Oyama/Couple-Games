#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · 修复 ja / ko / fr / pt 的 v21 机翻腔

背景
----
v21 批次由笛卡尔积生成（约束 × 姿势 × 衣物 × 动作），英文源句本身破碎，
机翻到各语言后产生四类可定位的硬伤：

  ko  "(으)로"            —— 机器翻译音变不确定时的占位符残留，应按实际收音选
                              로/으로
  ja  "「姿势」と<约束>を組み合わせ" —— 助词「と」把名词与动词短语硬连，
                              日语应为「<约束>、<姿势>で」
  fr  "passe … puis … pour X"  —— 法语动词不定式直接接宾语，缺结构词
  pt  "passe … para X"          —— 葡语同类断裂

修复策略
--------
按**短语级母语化重排**替换整段动作短语，而不是逐字修补机翻腔。
每条规则是 (正则, 替换)；替换后做自检，若仍残留病句特征则跳过并告警。

用法
----
    python scripts/fix_v21_tone.py --dry     # 只报告命中
    python scripts/fix_v21_tone.py           # 修复并写盘（自动备份）
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "app" / "src" / "main" / "assets" / "content"

FILES = [
    "decks.json", "extreme_modes.json", "intimate_modes.json",
    "party_duel.json", "roleplay_scenarios.json", "scratch_cards.json",
]
LANGS = ["ja", "ko", "pt"]


def has_jongseong(ch: str) -> bool:
    """韩语辅音收音判定：最后一音节有收音则用 로，否则用 으로。"""
    code = ord(ch) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


# ---------------------------------------------------------------------------
# KO：(으)로 占位符残留
# ---------------------------------------------------------------------------
KO_BATCHIM = re.compile(r"\((으)\)로")

# 机翻损坏的词（词典级替换）
# 注意：必须用负向前瞻，避免把已经正确的词误改
#  - "파트너" 里也含 "트너"  → 用 (?<!파) 排除
#  - "머리맡" 里也含 "리맡"  → 用 (?<!머리) 排除
KO_WORDS: List[Tuple[str, str]] = [
    (r"(?<!파)트너", "파트너"),          # partner 音译错误
    (r"(?<!머리)리맡", "매트"),           # mat 音译错误
    (r"포근한", "아늑한"),                # cozy 直译错误
]


def ko_fix_batchim(text: str) -> Tuple[str, bool]:
    """把 "(으)로" 换成按收音决定的 "로" 或 "으로"。"""
    changed = False

    def repl(m: re.Match) -> str:
        nonlocal changed
        # 从占位符往前找名词末字
        idx = m.start()
        prev = text[:idx].rstrip()
        last = prev[-1] if prev else ""
        # 名词末字带收音 → 로；否则 → 으로
        if last and has_jongseong(last):
            changed = True
            return "로"
        if last:
            changed = True
            return "으로"
        changed = True
        return "으로"

    new = KO_BATCHIM.sub(repl, text)
    for pat, rep in KO_WORDS:
        new2 = re.sub(pat, rep, new)
        if new2 != new:
            changed = True
            new = new2
    return new, changed


# ---------------------------------------------------------------------------
# JA：「姿势」と<约束>を組み合わせ → 「<约束>、<姿势>で」
# ---------------------------------------------------------------------------
JA_COMBINE = re.compile(
    r"「(?P<pose>[^」]{1,40})」と(?P<constraint>[^、。]{1,40})を(?P<verb>組み合わせ|組み合わ)"
)


def ja_fix_combine(text: str) -> Tuple[str, bool]:
    """把「姿势」と<约束>を組み合わせ 重排为 <约束>、<姿势>で。

    日语里「と」是"和"的接续助词，不能把名词短语和动词短语连在一起；
    正确结构是「<约束>、<姿势>で」。
    """
    changed = False

    def repl(m: re.Match) -> str:
        nonlocal changed
        pose = m.group("pose")
        constraint = m.group("constraint")
        changed = True
        return f"{constraint}、{pose}で"

    return JA_COMBINE.sub(repl, text), changed


# ---------------------------------------------------------------------------
# FR / PT：动作短语断裂
# 英文源句 "use X first, then your mouth past <garment> to <action>" 被直译成
# "passe … puis … sous <garment> pour <action>"，其中 <action> 是不定式，
# 法语/葡语都需要一个引导结构。这里把整段动作重写为母语句式。
# ---------------------------------------------------------------------------

# 法语动作动词短语 → 通顺法语
# 说明：v21 的终点槽位共 8 个固定动作，笛卡尔积后每个动作被机翻成
# 不定式碎片（"pour taquine des lèvres…"）。这里按"动作 + 身体部位"
# 重写成母语完整句式。
# 用正则而非全串匹配，因为同一动作会与多个部位槽位组合
# （colonne / hanches / cuisses / clavicule / reins / nuque / cou …），
# 逐一列举部位必然漏项。这里用"动作 + 部位通配"一次覆盖所有组合。
# 部位捕获以空格/括号/句号为界，避免吃到后面的句子。
FR_ACTIONS: List[Tuple[str, str]] = [
    (r"pour taquine des levres et des doigts (sur .+?)(?=\s*\(|\.\s|$)".replace("levres", "lèvres"),
     r"pour taquiner \1 de lèvres et de doigts alternés"),
    (r"pour lèche très lentement (sur .+?)(?=\s*\(|\.\s|$)",
     r"pour lécher très lentement \1"),
    (r"pour dépose des baisers ouverts et brûlants (sur .+?)(?=\s*\(|\.\s|$)",
     r"pour déposer des baisers ouverts et brûlants \1"),
    (r"pour trace des sillons humides avec ta chaleur de souffle (sur .+?)(?=\s*\(|\.\s|$)",
     r"pour tracer des sillons humides avec la chaleur de ton souffle \1"),
    (r"pour mordille puis apaise d'un long baiser (sur .+?)(?=\s*\(|\.\s|$)",
     r"pour mordiller doucement puis apaiser d'un long baiser \1"),
    (r"pour mordille doucement ((?:sur|sous) .+?)(?=\s*\(|\.\s|$)",
     r"pour mordiller doucement \1"),
    (r"pour suce doucement puis embrasse (sur .+?)(?=\s*\(|\.\s|$)",
     r"pour sucer doucement puis embrasser \1"),
    (r"pour couvre de baisers fiévreux (sur .+?)(?=\s*\(|\.\s|$)",
     r"pour couvrir de baisers fiévreux \1"),
]

# 法语：动作短语作为从句嵌入（前面是 et / ose / applique 等动词），
# 同样是不定式碎片，需改成母语陈述式。
FR_CLAUSE: List[Tuple[str, str]] = [
    (r"mordille puis apaise d'un long baiser (sur .+?)(?=\s*\(|\.|\s|$)",
     r"mordiller doucement puis apaiser d'un long baiser \1"),
]

# 葡语动作动词短语 → 通顺葡语
# 捕获组必须包含介词（no/na/em），否则会吞掉 "no peito" 的介词。
PT_ACTIONS: List[Tuple[str, str]] = [
    (r"para provoque com lábios e dedos ((?:no|na) .+?)(?=\s*\(|\.\s|$)",
     r"para provocar com lábios e dedos alternados \1"),
    (r"para lamba bem devagar ((?:no|na) .+?)(?=\s*\(|\.\s|$)",
     r"para lamber bem devagar \1"),
    (r"para deixe beijos abertos e ardentes ((?:no|na) .+?)(?=\s*\(|\.\s|$)",
     r"para deixar beijos abertos e ardentes \1"),
    (r"para faça trilhas úmidas o calor do hálito ((?:no|na|em) .+?)(?=\s*\(|\.\s|$)",
     r"para fazer trilhas úmidas com o calor do hálito \1"),
    (r"para morda suave e acalme com beijos ((?:no|na|em) .+?)(?=\s*\(|\.\s|$)",
     r"para morder de leve e acalmar com beijos \1"),
    (r"para mordisque suavemente ((?:em|no|na) .+?)(?=\s*\(|\.\s|$)",
     r"para morder de leve \1"),
    (r"para chupe de leve e beije ((?:a|o) .+?)(?=\s*\(|\.\s|$)",
     r"para chupar de leve e beijar \1"),
    (r"para cubra de beijos quentes ((?:no|na|em) .+?)(?=\s*\(|\.\s|$)",
     r"para cobrir de beijos quentes \1"),
]

# 法语/葡语的"passe … puis …"主语连接也需要修：
# "passe le dos des doigts puis ta bouche brûlante sous X pour Y"
#   → "passe le dos des doigts, puis ta bouche brûlante, sous X pour Y"
FR_PASS = [
    # 负向前瞻：只在后面没有逗号时补，否则重复运行会不断追加逗号
    (r"passe le dos des doigts puis ta bouche brûlante(?!,)",
     "passe le dos des doigts, puis ta bouche brûlante"),
    (r"passe une seule main(?!,) les yeux dans les yeux",
     "passe une seule main, les yeux dans les yeux"),
    # 清理历史版本累积的多余逗号
    (r"(passe le dos des doigts, puis ta bouche brûlante),{2,}", r"\1,"),
    (r"(passe une seule main, les yeux dans les yeux),{2,}", r"\1,"),
]
PT_PASS = [
    # 负向前瞻：只在后面没有逗号时补一个，否则重复运行会不断追加逗号
    (r"passe as costas dos dedos primeiro e depois a boca(?!,)",
     "passe as costas dos dedos primeiro e depois a boca,"),
    (r"passe uma mão só(?!,) com um olhar doce",
     "passe uma mão só, com um olhar doce"),
    # 清理历史版本累积的多余逗号（boca,,, → boca,）
    (r"(passe as costas dos dedos primeiro e depois a boca),{2,}", r"\1,"),
]


# 葡语：动作短语作为从句嵌入。
PT_CLAUSE: List[Tuple[str, str]] = [
    (r"faça trilhas úmidas o calor do hálito ((?:no|na|em|o|a) .+?)(?=\s*\(|\.|\s|,|$)",
     r"faça trilhas úmidas com o calor do hálito \1"),
]

def fr_fix(text: str) -> Tuple[str, bool]:
    original = text
    for pat, repl in FR_PASS:
        text = re.sub(pat, repl, text)
    for pat, repl in FR_ACTIONS:
        text = re.sub(pat, repl, text)
    for pat, repl in FR_CLAUSE:
        text = re.sub(pat, repl, text)
    return text, text != original


def pt_fix(text: str) -> Tuple[str, bool]:
    original = text
    for pat, repl in PT_PASS:
        text = re.sub(pat, repl, text)
    for pat, repl in PT_ACTIONS:
        text = re.sub(pat, repl, text)
    for pat, repl in PT_CLAUSE:
        text = re.sub(pat, repl, text)
    return text, text != original


def fix_text(text: str, lang: str) -> Tuple[str, bool]:
    if lang == "ko":
        return ko_fix_batchim(text)
    if lang == "ja":
        return ja_fix_combine(text)
    if lang == "fr":
        return fr_fix(text)
    if lang == "pt":
        return pt_fix(text)
    return text, False


# 修复后仍视为病句的特征（自检）
RESIDUAL: Dict[str, List[str]] = {
    "ko": [r"\(으\)로"],
    "ja": [r"」と[^、。]{1,40}を組み合わ"],
    "fr": [r"pour (taquine|lèche|dépose|trace|mordille|suce|couvre) "],
    "pt": [r"para (provoque|lamba|deixe|faça|morda|chupe|cubra) "],
}


def walk(node, out: List[Tuple[str, str]], path: str = "") -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            walk(value, out, f"{path}/{key}")
    elif isinstance(node, list):
        for idx, value in enumerate(node):
            walk(value, out, f"{path}/{idx}")
    elif isinstance(node, str):
        out.append((path, node))


def set_by_path(root, path: str, value: str) -> None:
    parts = path.split("/")[1:]
    node = root
    for p in parts[:-1]:
        node = node[int(p)] if isinstance(node, list) else node[p]
    last = parts[-1]
    if isinstance(node, list):
        node[int(last)] = value
    else:
        node[last] = value


def main() -> int:
    ap = argparse.ArgumentParser(description="修复 ja/ko/fr/pt 的 v21 机翻腔")
    ap.add_argument("--dry", action="store_true", help="只报告命中，不写盘")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total_fixed = 0
    skipped: List[str] = []

    for lang in LANGS:
        lang_fixed = 0
        lang_total = 0
        for fname in FILES:
            fpath = CONTENT / lang / fname
            if not fpath.is_file():
                continue
            data = json.loads(fpath.read_text(encoding="utf-8"))
            leaves: List[Tuple[str, str]] = []
            walk(data, leaves)

            changed = 0
            for path, text in leaves:
                new, hit = fix_text(text, lang)
                if not hit:
                    continue
                residual = [p for p in RESIDUAL[lang] if re.search(p, new)]
                if residual:
                    skipped.append(f"{lang}/{fname}{path} 残留 {residual}")
                    continue
                set_by_path(data, path, new)
                changed += 1

            lang_total += len(leaves)
            lang_fixed += changed
            if changed and not args.dry:
                bak = fpath.with_name(f"{fpath.name}.bak_tone_{stamp}")
                shutil.copy2(fpath, bak)
                fpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
            if changed:
                print(f"  {lang}/{fname}: 修复 {changed} 条"
                      + ("" if args.dry else f"（备份 {bak.name}）"))
        total_fixed += lang_fixed
        print(f"{lang}: 检查 {lang_total} 条文本，修复 {lang_fixed} 条")

    print(f"\n合计：修复 {total_fixed}")
    if skipped:
        print(f"跳过 {len(skipped)} 条（修复后仍残留，需人工处理）：")
        for s in skipped[:20]:
            print("  !", s)
    if args.dry:
        print("dry-run：未写盘")
    else:
        print(f"已写盘，备份后缀 .bak_tone_{stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
