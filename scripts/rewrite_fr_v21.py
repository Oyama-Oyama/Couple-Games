#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · 法语 v21 牌逐条重写（母语化）

背景
----
v21 批次由笛卡尔积生成，句子骨架是英语直译：

    <地点>, adopte la pose « <姿势> » ; <约束> ; <动作> (45s).
    Tester « <姿势> » <地点> avec <约束>, <动作> (45s).

问题不在单个词，而在**语序**：法语里 "adopte la pose" 后不该用分号接
三个独立子句，"avec <约束>, <动作>" 也是英语的裸并列。
法语的自然写法是把这些串成一条连贯的祈使句。

修复策略
--------
不做逐词替换，而是**按槽位重组整句**：
    地点 + 姿势 + 约束 + 动作 → 一条法语祈使句，动词统一用第二人称命令式，
    约束与动作之间用 "puis" / "et" 连接成一串连贯动作。

槽位值本身已经过 fix_v21_tone.py 的母语化处理（动作动词已变位、
部位已带正确介词），所以这里只重排结构。

用法
----
    python scripts/rewrite_fr_v21.py --dry     # 只报告命中
    python scripts/rewrite_fr_v21.py           # 写盘（自动备份）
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
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "app" / "src" / "main" / "assets" / "content"

FILES = [
    "decks.json", "extreme_modes.json", "intimate_modes.json",
    "party_duel.json", "roleplay_scenarios.json", "scratch_cards.json",
]
LANG = "fr"

# ---------------------------------------------------------------------------
# 约束槽 → 法语母语从句（把名词短语改成动词短语，让整句能连贯串起来）
# 原约束是"名词短语"（les mains libres dans une position confortable…），
# 直接接在分号后像清单；改成动词短��后就能自然串联动作。
# ---------------------------------------------------------------------------
CONSTRAINT_VERB: Dict[str, str] = {
    "les mains libres dans une position confortable choisie ensemble":
        "laissez vos mains libres dans une position confortable choisie ensemble",
    "entrelace ses doigts derrière sa nuque sans défense":
        "entrelace ses doigts derrière sa nuque, sans défense",
    "laisse-le se blottir contre toi":
        "laisse-le se blottir contre toi",
    "maintiens ses deux poignets au-dessus de sa tête d'une main":
        "maintiens ses deux poignets au-dessus de sa tête, d'une main",
    "bloque doucement ses mains dans son dos":
        "bloque doucement ses mains dans son dos",
    "plaque-le doucement contre le mur par les hanches":
        "plaque-le doucement contre le mur par les hanches",
    # 模板2 里首字母大写的变体
    "Entrelace ses doigts derrière sa nuque sans défense":
        "entrelace ses doigts derrière sa nuque, sans défense",
    "Maintiens ses deux poignets au-dessus de sa tête d'une main":
        "maintiens ses deux poignets au-dessus de sa tête, d'une main",
    "Bloque doucement ses mains dans son dos":
        "bloque doucement ses mains dans son dos",
    "Plaque-le doucement contre le mur par les hanches":
        "plaque-le doucement contre le mur par les hanches",
    "Plaque-le doucement contre le mur par hanches":
        "plaque-le doucement contre le mur par les hanches",
    "laisse-le se blottir contre toi, et":  # 变体
        "laisse-le se blottir contre toi",
    # 直译槽位：Relève doucement son menton pour capter tout son regard
    "Relève doucement son menton pour capter tout son regard":
        "en lui relevant le menton pour qu'il n'ait que vous pour regard",
    "relève doucement son menton pour capter tout son regard":
        "en lui relevant le menton pour qu'il n'ait que vous pour regard",
    # 模板4/5 的大写变体
    "Maintiens ses deux poignets au-dessus de sa tête d'une main":
        "maintiens ses deux poignets au-dessus de sa tête, d'une main",
    "Bloque doucement ses mains dans son dos":
        "bloque doucement ses mains dans son dos",
    "Entrelace ses doigts derrière sa nuque sans défense":
        "entrelace ses doigts derrière sa nuque, sans défense",
    "Plaque-le doucement contre le mur par les hanches":
        "plaque-le doucement contre le mur par les hanches",
}

# 姿势槽：法语的 "pose « … »" 本身没问题，保持原样但统一引号内的大小写
def normalize_pose(pose: str) -> str:
    return pose.strip()


# ---------------------------------------------------------------------------
# 动作段 → 法语母语祈使句
# 模板2 的动作段是英语直译："en guidant le dos des doigts puis ta bouche
# brûlante près de un accessoire plus une couche vers l'intérieur des cuisses"
#   —— "puis" 裸并列、"près de un" 冠词缺失、"vers sous" 双介词。
# 这里拆成 (起始动作, 衣物, 终点) 三槽，重排成一条法语祈使句。
# ---------------------------------------------------------------------------
FR_ACTION: List[Tuple[str, str]] = [
    # "en guidant le dos des doigts puis ta bouche brûlante <衣物> vers <终点>"
    (r"en guidant le dos des doigts puis ta bouche brûlante (.+?) vers (.+)$",
     r"passez le dos des doigts, puis ta bouche brûlante \1, pour \2"),
    # "en guidant une seule main les yeux dans les yeux <衣物> vers <终点>"
    (r"en guidant une seule main les yeux dans les yeux (.+?) vers (.+)$",
     r"passez une seule main, les yeux dans les yeux, \1, pour \2"),
]

# 衣物槽：冠词修复（près de un → près d'un）
GARMENT_FIX: List[Tuple[str, str]] = [
    (r"près de un ", "près d'un "),
    (r"près de une ", "près d'une "),
    (r"près de le ", "près du "),
    (r"près de les ", "près des "),
    (r"\bde un\b", "d'un"),
    (r"\bde une\b", "d'une"),
    (r"\bde le\b", "du"),
    (r"\bde les\b", "des"),
    # "vers sous la clavicule" → "vers la clavicule"
    (r"vers sous la clavicule", "vers la clavicule"),
    (r"vers sous (?:le|la) ", "vers "),
]


def fix_garnents(text: str) -> str:
    for pat, repl in GARMENT_FIX:
        text = re.sub(pat, repl, text)
    return text


# 模板1：<地点>, adopte la pose « <姿势> » ; <约束> ; <动作> (45s).
RE_T1 = re.compile(
    r"^(?P<place>.+?),?\s*adopte la pose « (?P<pose>[^»]+) »\s*;\s*"
    r"(?P<constraint>.+?)\s*;\s*(?P<action>.+?)\s*\((?P<dur>\d+)\s*s\)\s*\.\s*"
    r"(?P<tail>.+)$"
)

# 模板4/5：<地点>, installez/installe <约束>, <动作> (NNs).
# 约束槽被首字母大写化后直接接在动词后，形成 "installez Plaque-le…"
# 这种动词与名词短语硬拼的结构。
RE_T45 = re.compile(
    r"^(?P<place>.+?), (?:installez|installe) (?P<constraint>[A-ZÉÈ].+?), "
    r"(?P<action>.+?)\s*(?:\((?P<dur>\d+)\s*s\))?\s*\.\s*$"
)

# 模板3：Directement <地点>, adopte la pose « <姿势> » ; <约束> et explore <终点> (55s).
# 约束槽里还有一个直译变体 "relève doucement son menton pour capter tout son regard"。
RE_T3 = re.compile(
    r"^Directement (?P<place>.+?), adopte la pose « (?P<pose>.+?) » ; "
    r"(?P<constraint>.+?) et (?P<action>.+?)\s*\((?P<dur>\d+)\s*s\)\s*\.\s*$"
)

# 模板2：Tester « <姿势> » <地点> avec <约束>, en guidant … (45s).
# 动作段是动名词（en guidant…），不是祈使句，句尾也没有时长括号。
RE_T2 = re.compile(
    r"^Tester « (?P<pose>[^»]+) »\s+(?P<place>.+?)\s+avec\s+"
    r"(?P<constraint>.+?),\s*(?P<action>en guidant.+?)\s*\.\s*$"
)

# 模板1 的地点常带前置成分（Au pied du lit / À un tas de coussins…）
PLACE_LEAD = re.compile(r"^(?P<lead>(?:Au|Au|À|À|Devant|Sous|Au|Entre|En|Near|Près)[^,]{0,60}?),?\s*(?P<rest>.*)$")


# ---------------------------------------------------------------------------
# 直译槽位修复
# ---------------------------------------------------------------------------
# "Relève doucement son menton pour capter tout son regard" 是英语
# "Hold their chin gently tilted up so they can only watch" 的直译，
# 被当成"约束槽"嵌入句中，于是出现 "installe Relève doucement son menton…"
# 这种把动词当名词用的荒谬结构。
# 母语表达：en lui relevant le menton pour qu'il n'ait que vous pour regard.
FR_CAPTURE = (
    "en lui relevant le menton pour qu'il n'ait que vous pour regard"
)

# 按前置词给出对应的母语衔接
CAPTURE_FIX: List[Tuple[str, str]] = [
    # "avec <直译>" / "sous <直译>" —— 约束是从句
    (r"\bavec Relève doucement son menton pour capter tout son regard\b",
     FR_CAPTURE),
    (r"\bsous Relève doucement son menton pour capter tout son regard\b",
     FR_CAPTURE),
    (r"\binstallez Relève doucement son menton pour capter tout son regard\b",
     "et " + FR_CAPTURE),
    (r"\binstalle Relève doucement son menton pour capter tout son regard\b",
     "et " + FR_CAPTURE),
    # "tenter <直译>" —— 动词后接从句
    (r"\btenter Relève doucement son menton pour capter tout son regard\b",
     "tenter " + FR_CAPTURE),
    # "en <直译>" —— 介词后接从句
    (r"\ben Relève doucement son menton pour capter tout son regard\b",
     "en " + FR_CAPTURE),
    # 裸出现（前面是逗号或空格）
    (r"(?<![a-zA-Zàâéèêëîïôûùç])Relève doucement son menton pour capter tout son regard\b",
     FR_CAPTURE),
]


def fix_capture(text: str) -> str:
    for pat, repl in CAPTURE_FIX:
        text = re.sub(pat, repl, text)
    return text



def build_t3(place: str, pose: str, constraint: str, action: str,
             dur: str, tail: str) -> Optional[str]:
    """模板3 → 法语母语句。

    Directement <地点>, adopte la pose « <姿势> » ; <约束> et explore <终点> (55s).
    →
    Directement <地点>, installe-toi <姿势>, <约束从句>, et explore <终点> (55 s).
    """
    c = CONSTRAINT_VERB.get(constraint.strip())
    if not c:
        return None
    p = place.strip().rstrip(",")
    pose_n = normalize_pose(pose)
    a = action.strip()
    # "explore sous la clavicule" → "explore la clavicule"（去掉多余介词）
    a = re.sub(r"\bexplore sous (la|le) ", r"explore \1 ", a)
    a = re.sub(r"\bexplore sur (la|le) ", r"explore \1 ", a)
    return (f"Directement {p}, installe-toi {pose_n}, {c}, et {a} ({dur} s).")



def build_t45(place: str, constraint: str, action: str,
              dur: str, tail: str) -> Optional[str]:
    """模板4/5 → 法语母语句。

    <地点>, installez <约束>, <动作> (NNs).
    →
    <地点>, <约束从句>, puis <动作> (NN s).
    """
    c = CONSTRAINT_VERB.get(constraint.strip())
    if not c:
        return None
    p = place.strip().rstrip(",")
    a = rewrite_action(action.strip())
    if dur:
        return f"{p}, {c}, puis {a} ({dur} s)."
    return f"{p}, {c}, puis {a}."


def rewrite_action(action: str) -> str:
    """把动作段重排成法语母语祈使句，并修复衣物槽冠词。"""
    for pat, repl in FR_ACTION:
        new = re.sub(pat, repl, action)
        if new != action:
            return fix_garnents(new)
    return fix_garnents(action)


def build_t1(place: str, pose: str, constraint: str, action: str,
             dur: str, tail: str) -> Optional[str]:
    """模板1 → 法语母语句。

    <地点>, <姿势指令> ; <约束从句> ; <动作> (45s).
    →
    <地点>, installe-toi <姿势>, <约束从句>, puis <动作> (45s).
    """
    c = CONSTRAINT_VERB.get(constraint.strip())
    if not c:
        return None
    # 地点去掉尾部的逗号与多余空格
    p = place.strip().rstrip(",")
    pose_n = normalize_pose(pose)
    a = rewrite_action(action.strip())
    return (f"{p}, installe-toi {pose_n}, {c}, puis {a} ({dur} s). {tail}")


def build_t2(pose: str, place: str, constraint: str, action: str,
             dur: str, tail: str) -> Optional[str]:
    """模板2 → 法语母语句。

    Tester « <姿势> » <地点> avec <约束>, en guidant … .
    →
    Installez-vous <姿势> <地点>, <约束从句>, <动作>.
    """
    c = CONSTRAINT_VERB.get(constraint.strip())
    if not c:
        return None
    p = place.strip().rstrip(",")
    pose_n = normalize_pose(pose)
    a = rewrite_action(action.strip())
    return f"Installez-vous {pose_n} {p}, {c}, {a}."


def rewrite(text: str) -> Tuple[str, bool]:
    # 优先跑模板重排（T1/T2）；模板不匹配时再单独做直译槽位修复。
    m = RE_T1.match(text)
    if m:
        new = build_t1(m["place"], m["pose"], m["constraint"], m["action"],
                       m["dur"], m["tail"])
        if new:
            return fix_capture(new), True
    m = RE_T45.match(text)
    if m:
        new = build_t45(m["place"], m["constraint"], m["action"],
                        m["dur"], "")
        if new:
            return fix_capture(new), True
    m = RE_T3.match(text)
    if m:
        new = build_t3(m["place"], m["pose"], m["constraint"], m["action"],
                       m["dur"], "")
        if new:
            return fix_capture(new), True
    m = RE_T2.match(text)
    if m:
        new = build_t2(m["pose"], m["place"], m["constraint"], m["action"],
                       "", "")
        if new:
            return fix_capture(new), True
    fixed = fix_capture(text)
    if fixed != text:
        return fixed, True
    return text, False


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
    ap = argparse.ArgumentParser(description="法语 v21 牌逐条重写（母语化）")
    ap.add_argument("--dry", action="store_true", help="只报告命中，不写盘")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total_fixed = 0
    skipped: List[str] = []

    for fname in FILES:
        fpath = CONTENT / LANG / fname
        if not fpath.is_file():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        leaves: List[Tuple[str, str]] = []
        walk(data, leaves)

        changed = 0
        for path, text in leaves:
            new, hit = rewrite(text)
            if not hit:
                continue
            # 自检：重写后不应再有 " ; " 的三段式拼接
            if " ; " in new:
                skipped.append(f"{fname}{path} 仍含分号拼接")
                continue
            set_by_path(data, path, new)
            changed += 1

        if changed and not args.dry:
            bak = fpath.with_name(f"{fpath.name}.bak_frrewrite_{stamp}")
            shutil.copy2(fpath, bak)
            fpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        if changed:
            print(f"  {fname}: 重写 {changed} 条"
                  + ("" if args.dry else f"（备份 {bak.name}）"))
        total_fixed += changed

    print(f"\n合计：重写 {total_fixed}")
    if skipped:
        print(f"跳过 {len(skipped)} 条：")
        for s in skipped[:15]:
            print("  !", s)
    if args.dry:
        print("dry-run：未写盘")
    else:
        print(f"已写盘，备份后缀 .bak_frrewrite_{stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
