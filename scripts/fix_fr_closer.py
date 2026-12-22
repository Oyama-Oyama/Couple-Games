#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · 法语 closer_* 牌槽位直译修复

问题
----
closer_* 是按槽位笛卡尔积生成的牌（约 4000 条）。槽位值（部位、衣物、
抽象词）直接填进法语句型，于是产生大量英语直译式的病句：

  Si c'était la dernière nuit, que regretterais-tu de ta épaule ?
      ↑ 英语是 "what about your shoulder"，法语不能直译成 "de ta épaule"
  Y a-t-il une partie de ton aveu que tu n'as jamais montrée ?
      ↑ aveu = 供词/自白，过于法律化；且部位槽填进来语义荒诞
  Quel confession te ferait céder ?
      ↑ confession 是阴性，应为 Quelle
  Quand ta caresse t'en demande plus, tu dis quoi ?
      ↑ "t'en demande plus" 是 want more 的逐字直译

修复策略
--------
按**句型模板**重写，把英语的 "what about your X" 还原成法语母语的说法
（"de quoi tu te souviendrais ?" / "quelle partie de toi…"），
而不是逐词替换。抽象词槽（aveu/confession/désir…）单独做词义修正。

用法
----
    python scripts/fix_fr_closer.py --dry
    python scripts/fix_fr_closer.py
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
LANG = "fr"
FILES = [
    "decks.json", "extreme_modes.json", "intimate_modes.json",
    "party_duel.json", "roleplay_scenarios.json", "scratch_cards.json",
]

# ---------------------------------------------------------------------------
# 词义修正：机翻选词过于直译
# aveu = 供词/自白（法律语境），日常告白应说 confidence / déclaration
# ---------------------------------------------------------------------------
WORD_FIX: List[Tuple[str, str]] = [
    # 性数错误：阴性名词配了阳性冠词
    (r"\bton fermeture\b", "ta fermeture"),
    (r"\bton (couture|attache|ceinture|bretelle|lingerie|cravate|envie|confession|caresse)\b",
     r"ta \1"),
    (r"\bQuel confession\b", "Quelle confession"),
    (r"\bQuel vœu\b", "Quel vœu"),          # vœu 阳性，保持
    (r"\bton aveu\b", "ta confidence"),
    (r"\bta aveu\b", "ta confidence"),
    (r"\bde ton aveu\b", "de ta confidence"),
    (r"\bton serment\b", "ta promesse"),
]

# ---------------------------------------------------------------------------
# 句型重写：把 "de ta/ton X" 换成法语母语结构
# 捕获组 (\w+) 取槽位名词，(\w[\w'-]*) 用于带介词的复合槽
# ---------------------------------------------------------------------------
TPL_FIX: List[Tuple[str, str]] = [
    # "Si c'était la dernière nuit, que regretterais-tu de ta épaule ?"
    # → "Si c'était la dernière nuit, de quoi de ta épaule tu te souviendrais ?"
    (r"que regretterais-tu de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+) \?",
     r"qu'est-ce que tu retiendrais de \1 \2 ?"),
    # "Y a-t-il une partie de ta épaule que tu n'as jamais montrée ?"
    # → "Y a-t-il une partie de toi — de ta épaule — que tu n'as jamais montrée ?"
    (r"Y a-t-il une partie de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+) que tu n'as jamais montrée \?",
     r"Y a-t-il une partie de \1 \2 que tu n'as jamais montrée ?"),
    # "Peut-on parler de ta épaule sincèrement, maintenant ?"
    # → "Peut-on parler sincèrement de ta épaule, maintenant ?"
    (r"Peut-on parler de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+) sincèrement, maintenant \?",
     r"Peut-on parler sincèrement de \1 \2, maintenant ?"),
    # "Que ce moment ne soit qu'à propos de ta épaule."
    # → "Que ce moment ne parle que de ta épaule."
    (r"Que ce moment ne soit qu'à propos de (ta|ton) ((?:[\w'-]+\s+){0,4}[\w'-]+)\.",
     r"Que ce moment ne parle que de \1 \2."),
    # "Combien de ta épaule ?" —— 抽象问句，法语自然说法
    (r"^Combien de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+)\?$",
     r"Combien de \1 \2 ?"),
    # "Si je ralentis le rythme en m'approchant de ta épaule, le sentiras-tu ?"
    (r"Si je ralentis le rythme en m'approchant de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+), le sentiras-tu \?",
     r"Si je ralentis le rythme en m'approchant de \1 \2, le sentiras-tu ?"),
    # "Puis-je me rapprocher de ta épaule ?"
    (r"Puis-je me rapprocher de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+) \?",
     r"Puis-je me rapprocher de \1 \2 ?"),
    # "Combien de ta épaule peux-tu me donner ce soir ?"
    # → "Combien de ta épaule peux-tu m'offrir ce soir ?"
    (r"Combien de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+) peux-tu me donner ce soir \?",
     r"Combien de \1 \2 peux-tu m'offrir ce soir ?"),
    # "Comment puis-je prendre soin de ta épaule ?"
    (r"Comment puis-je prendre soin de (ta|ton) ((?:[\w'-]+\s+){0,2}[\w'-]+) \?",
     r"Comment puis-je prendre soin de \1 \2 ?"),
]

# "t'en demande plus" —— want more 的逐字直译
MORE_FIX: List[Tuple[str, str]] = [
    (r"t'en demande plus", "te donne envie d'en avoir plus"),
    (r"te fait immédiatement vouloir plus", "te fait vouloir plus tout de suite"),
    (r"veut dire la même chose pour nous deux",
     "signifie la même chose pour nous deux"),
]


def fix_text(text: str) -> Tuple[str, bool]:
    original = text
    for pat, repl in WORD_FIX:
        text = re.sub(pat, repl, text)
    for pat, repl in TPL_FIX:
        text = re.sub(pat, repl, text)
    for pat, repl in MORE_FIX:
        text = re.sub(pat, repl, text)
    return text, text != original


# 修复后仍视为病句的特征
RESIDUAL: List[str] = [
    r"que regretterais-tu de ",
    r"\bton aveu\b",
    r"\bt'en demande plus\b",
    r"\bQuel confession\b",
]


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
    ap = argparse.ArgumentParser(description="法语 closer 牌槽位直译修复")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total = 0
    for fname in FILES:
        fpath = CONTENT / LANG / fname
        if not fpath.is_file():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        leaves: List[Tuple[str, str]] = []
        walk(data, leaves)
        changed = 0
        for path, text in leaves:
            new, hit = fix_text(text)
            if not hit:
                continue
            residual = [p for p in RESIDUAL if re.search(p, new)]
            if residual:
                continue
            set_by_path(data, path, new)
            changed += 1
        if changed:
            print(f"  {fname}: 修复 {changed} 条")
            total += changed
            if not args.dry:
                bak = fpath.with_name(f"{fpath.name}.bak_closer_{stamp}")
                shutil.copy2(fpath, bak)
                fpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"\n合计：修复 {total}")
    if args.dry:
        print("dry-run：未写盘")
    else:
        print(f"已写盘，备份后缀 .bak_closer_{stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
