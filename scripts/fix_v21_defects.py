#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · 修复 v21 机翻病句（中文 / 繁中）

背景
----
v21 批次是静态牌，英文源句本身不通（如 "to slowly warming hollow of the
spine"），机翻到中文后叠加出几类固定病句：

  A "用先用…"         —— 模板动词 "用/借" 与槽位 "先用…" 叠加成 "用先用…"
  B "沿着极慢地气息"   —— 英文 "along a slowly ... breath" 直译，"沿着" + "地" 级修饰
  C "…吻于到下巴尖"    —— "于" 与 "到" 双介词叠加
  D "专注用呼吸沿着…"  —— B 的独立变体

修复策略
--------
不做逐字替换（那样会留下机翻腔），而是把整段动作短语**按中文母语语序重排**：
动作 → 对象 → 终点，"沿着" 改成 "顺着气息"，"于到" 合并成一个介词。

每条规则是一组 (正则, 替换)；替换后若仍残留病句特征则跳过并告警，
保证只改确定该改的，不误伤正常中文。

用法
----
    python scripts/fix_v21_defects.py --dry     # 只报告命中，不写盘
    python scripts/fix_v21_defects.py           # 修复并写盘（自动备份）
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
LANGS = ["zh", "zh_tw", "en"]

# ---------------------------------------------------------------------------
# 修复规则：按语言分组，每条为 (正则, 替换模板)。
# 替换模板里用 \1 \2 反向引用捕获组。
# ---------------------------------------------------------------------------

# A 类：动词 + 槽位叠加。
# "用先用…" -> "先用…"；"借用先用…" -> "先借用…"（"借"保留，删掉重复的"用"）
FIX_A: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"借用先用", "先借用"),
        (r"(?<!借)用先用", "先用"),
    ],
    "zh_tw": [
        (r"借用先用", "先借用"),
        (r"(?<!借)用先用", "先用"),
    ],
}

# B/D 类："用呼吸沿着极慢地气息…" / "沿着极慢地气息…"
# 机翻自 "along a slowly ... breath"。中文应是 "顺着极慢的气息…"。
# 注意：普通 "沿着你的下颌线…描摹" 是正常中文，不能误伤，
# 因此只匹配 "沿着 + (极慢地|缓慢)气息" 这一具体错配组合。
FIX_B: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"用呼吸沿着极慢地气息轻轻拂过", "顺着极慢的气息轻轻拂过"),
        (r"用呼吸沿着温柔安抚」", "用呼吸顺着温柔安抚的气息」"),
        (r"沿着极慢地气息轻轻拂过", "顺着极慢的气息轻轻拂过"),
        (r"沿着缓慢气息轻轻拂过", "顺着缓慢的气息轻轻拂过"),
        (r"沿着温柔安抚」", "顺着温柔安抚的气息」"),
    ],
    "zh_tw": [
        (r"用呼吸沿著極慢地氣息輕輕拂過", "順著極慢的氣息輕輕拂過"),
        (r"用呼吸沿著溫柔安撫」", "用呼吸順著溫柔安撫的氣息」"),
        (r"沿著極慢地氣息輕輕拂過", "順著極慢的氣息輕輕拂過"),
        (r"沿著緩慢地氣息輕輕拂過", "順著緩慢的氣息輕輕拂過"),
        (r"沿著溫柔安撫」", "順著溫柔安撫的氣息」"),
    ],
}

# C 类："…吻于到下巴尖" -> "…吻到下巴尖"（合并双介词）
FIX_C: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"于到", "到"),
    ],
    "zh_tw": [
        (r"於到", "到"),
    ],
}

# E 类："深度探索大腿内侧" 本身正常；但 "深度探索X到Y" 是槽位终点 + "到" 冗余。
# 实际语料里 explore_end 已含终点，模板又补了 "到"，故删除多余 "到"。
FIX_E: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"(深度探索[^，。（）]{0,20})到([^，。（）]{0,20})", r"\1\2"),
    ],
    "zh_tw": [
        (r"(深度探索[^，。（）]{0,20})到([^，。（）]{0,20})", r"\1\2"),
    ],
}

# F 类："…后专注俏皮轻吻" 缺介词（"后专注用唇舌…" 是通顺的，不能误伤）。
# 中文应为 "后专注地…"。"用" 开头的宾语本身带介词，不动。
FIX_F: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"后专注(?!用)(俏皮轻吻|轻温柔的吻|张唇贴肤|落下让人|温柔轻吻)", r"后专注地\1"),
    ],
    "zh_tw": [
        (r"後專注(?!用)(俏皮輕吻|輕溫柔的吻|張唇貼膚|落下讓人|溫柔輕吻)", r"後專注地\1"),
    ],
}

# G 类："用单手且保持眼神对视移开…" —— 机翻自 "with one hand, keeping eye
# contact, move past…"，中文里 "用" 直接接 "移开" 动词，逻辑不成立。
# 正确语序是 "用单手、保持对视地移开…"。
FIX_G: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        # "借用" 必须排在前面，否则 "借用单手且…" 会被第二条规则从 "用" 处抢先匹配，
        # 留下多余的 "借" 字。动词部分不写死，因为实际有
        # 缓缓移开 / 拨开 / 挑逗 / 轻扫 / 探索 等多种变体。
        (r"借用(单手|双手)且保持眼神对视", r"用\1、保持对视地"),
        (r"用(单手|双手)且保持眼神对视", r"用\1、保持对视地"),
    ],
    "zh_tw": [
        (r"借用(單手|雙手)且保持眼神對視", r"用\1、保持對視地"),
        (r"用(單手|雙手)且保持眼神對視", r"用\1、保持對視地"),
    ],
}

# H 类：英文源句 "soft kiss every trace clean" 被逐字硬译成
# "用呼吸沿着一点不剩地温柔的吻干净"，中文语义完全不通。
# 英文原意是"用柔软的吻把痕迹一点点吻干净"，中文应写成
# "低头用柔软的吻把痕迹一点点吻干净"。
FIX_H: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"低头用呼吸沿着一点不剩地温柔的吻干净", "低头用柔软的吻把痕迹一点点吻干净"),
        # 英文源句 "focusing on earlobe behind the sheer curtains" 被机翻成
        # "并在落地窗帘后专注耳垂"，漏掉了"聚焦在…上"的结构与动词。
        (r"并在落地窗帘后专注耳垂", "并在落地窗帘后专注地轻吻耳垂"),
    ],
    "zh_tw": [
        (r"低頭用呼吸沿著一點不剩地溫柔的吻幹淨", "低頭用柔軟的吻把痕跡一點點吻乾淨"),
        (r"並在落地窗簾後專注耳垂", "並在落地窗簾後專注地輕吻耳垂"),
    ],
}

# I 类：空间冲突误译。英文 "Cup my cheek warmly ... brush my lower lip with
# your thumb" 被译成 "手背贴上脸颊 + 拇指摩下唇"：手背贴脸时掌心朝外，拇指
# 无法同时触到下唇，动作在物理上不成立。掌心托脸才与英文源句一致。
FIX_I: Dict[str, List[Tuple[str, str]]] = {
    "zh": [
        (r"手背轻轻贴上我的脸颊，拇指摩挲着我的下唇", "掌心轻轻托住我的脸颊，拇指摩挲着我的下唇"),
    ],
    "zh_tw": [
        (r"手背輕輕貼上我的臉頰，拇指摩挲著我的下唇", "掌心輕輕托住我的臉頰，拇指摩挲著我的下唇"),
    ],
}

# ---------------------------------------------------------------------------
# 其它语言的真病句（同样是 v21 机翻残留）：
#   en "soft kiss every trace clean" —— 缺动词，应 "softly kiss away every trace"
#   es "Sin apartar los ojos, desabrocha … y besa mi piel" 经复核是通顺的
#      （desabrocha / baja / besa mi piel 全为第二人称命令式），不做改动。
# ---------------------------------------------------------------------------
FIX_OTHER: Dict[str, List[Tuple[str, str]]] = {
    "en": [
        (r"soft kiss every trace clean", "softly kiss away every trace"),
    ],
}

# 修复后仍视为病句的特征（用于自检）。
# B 类必须精确到 "沿着 + (极慢地|缓慢)气息"，否则正常中文 "沿着下颌线描摹" 会被误判。
RESIDUAL: Dict[str, List[str]] = {
    # "后专注" 后接 "用/地/顺" 都是通顺形态，不算残留。
    # "顺" 是 B 类修复后的 "后专注顺着极慢的气息"，属正常中文。
    "zh": [r"用先用", r"沿着(极慢地|缓慢)气息", r"于到", r"专注用呼吸沿着",
           r"后专注(?!用|地|顺)", r"用(单手|双手)且",
           r"手背轻轻贴上我的脸颊，拇指摩挲着我的下唇"],
    "zh_tw": [r"用先用", r"沿著(極慢地|緩慢地)氣息", r"於到", r"專注用呼吸沿著",
              r"後專注(?!用|地|順)", r"用(單手|雙手)且",
              r"手背輕輕貼上我的臉頰，拇指摩挲著我的下唇"],
    "en": [r"soft kiss every trace clean"],
}


def apply_rules(text: str, rules: List[Tuple[str, str]]) -> str:
    for pat, repl in rules:
        text = re.sub(pat, repl, text)
    return text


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
    """按 JSON 路径写回字符串值。"""
    parts = path.split("/")[1:]  # 去掉开头的空段
    node = root
    for p in parts[:-1]:
        node = node[int(p)] if isinstance(node, list) else node[p]
    last = parts[-1]
    if isinstance(node, list):
        node[int(last)] = value
    else:
        node[last] = value


def fix_text(text: str, lang: str) -> Tuple[str, bool]:
    """返回 (修复后文本, 是否改动)。"""
    original = text
    for group in (FIX_A, FIX_B, FIX_C, FIX_E, FIX_F, FIX_G, FIX_H, FIX_I):
        text = apply_rules(text, group.get(lang, []))
    text = apply_rules(text, FIX_OTHER.get(lang, []))
    return text, text != original


def main() -> int:
    ap = argparse.ArgumentParser(description="修复 v21 机翻病句（中文/繁中）")
    ap.add_argument("--dry", action="store_true", help="只报告命中，不写盘")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total_fixed = 0
    total_checked = 0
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
                # 自检：修复后不应再残留病句特征
                residual = [p for p in RESIDUAL[lang] if re.search(p, new)]
                if residual:
                    skipped.append(f"{lang}/{fname}{path} 残留 {residual}")
                    continue
                set_by_path(data, path, new)
                changed += 1

            lang_total += len(leaves)
            lang_fixed += changed
            if changed and not args.dry:
                bak = fpath.with_name(f"{fpath.name}.bak_v21fix_{stamp}")
                shutil.copy2(fpath, bak)
                fpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
            if changed:
                print(f"  {lang}/{fname}: 修复 {changed} 条"
                      + ("" if args.dry else f"（备份 {bak.name}）"))
        total_fixed += lang_fixed
        total_checked += lang_total
        print(f"{lang}: 检查 {lang_total} 条文本，修复 {lang_fixed} 条")

    print(f"\n合计：检查 {total_checked}，修复 {total_fixed}")
    if skipped:
        print(f"跳过 {len(skipped)} 条（修复后仍残留病句特征，需人工处理）：")
        for s in skipped[:20]:
            print("  !", s)
    if args.dry:
        print("dry-run：未写盘")
    else:
        print(f"已写盘，备份后缀 .bak_v21fix_{stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
