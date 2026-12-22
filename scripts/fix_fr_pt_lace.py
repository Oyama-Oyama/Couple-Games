#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · fr / pt 的"蕾丝"语义修复

问题
----
中文"你的蕾丝"指的是**内衣**，英文源句 "your lace" 也取这个义。
但法语直译成 "ta dentelle"、葡语直译成 "seu lace"：

  - 法语 `dentelle` 只指**花边织物**（lace fabric），不是内衣，
    所以 "Défais la dentelle"（解开花边）语义崩坏。
    法语指内衣应用 `lingerie`。
  - 葡语 `lace` 是花边织物的外来词，指内衣应用 `lingerie`。
  - 另有语法错误：法语 "ton dentelle" —— dentelle 是阴性，
    应为 "ta dentelle"；替换成 lingerie 后自然规避。

对照：西语 `el encaje`、日语 `レース`、韩语 `레이스` 都正确，
所以只有 fr / pt 需要处理。

用法
----
    python scripts/fix_fr_pt_lace.py --dry
    python scripts/fix_fr_pt_lace.py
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

# 明确要保留的正当用法（不是指内衣）
KEEP_FR = ("Dentelle Écarlate", "Dentelle ou tenue soyeuse")
KEEP_PT = ()

# ---------------------------------------------------------------------------
# fr：代词 + dentelle → 代词 + lingerie
# 注意 "ton dentelle" 一并修正（性数错误，换成 lingerie 后自然正确）。
# ---------------------------------------------------------------------------
FR_FIX: List[Tuple[str, str]] = [
    (r"\bta dentelle\b", "ta lingerie"),
    (r"\bton dentelle\b", "ta lingerie"),
    (r"\bta propre dentelle\b", "ta propre lingerie"),
    (r"\bla dentelle\b", "la lingerie"),
    (r"\bles dentelles\b", "les sous-vêtements"),
]

# ---------------------------------------------------------------------------
# pt：seu/sua lace → a sua lingerie
# 葡语的定冠词要跟前置介词缩合：
#   no seu lace → na sua lingerie   （em + a → na）
#   do seu lace → da sua lingerie   （de + a → da）
#   o seu lace   → o seu            （本来就是阳性，不用改）
# 直接替换 "seu lace"→"a sua lingerie" 会在这些位置留下多余介词
# （"no a sua lingerie"），所以必须先处理缩合形态。
# ---------------------------------------------------------------------------
PT_FIX: List[Tuple[str, str]] = [
    # 介词 + 冠词已缩合的情况：先还原成完整形态再替换
    (r"\bno seu lace\b", "na sua lingerie"),
    (r"\bno sua lace\b", "na sua lingerie"),
    (r"\bdo seu lace\b", "da sua lingerie"),
    (r"\bdo sua lace\b", "da sua lingerie"),
    (r"\bpelo seu lace\b", "pela sua lingerie"),
    (r"\bpela sua lace\b", "pela sua lingerie"),
    # 阳性定冠词 + seu，无需改成 a sua
    (r"\bo seu lace\b", "o seu"),
    # 其余情况
    (r"\bseu lace\b", "a sua lingerie"),
    (r"\bsua lace\b", "a sua lingerie"),
]


def fix_fr(text: str) -> Tuple[str, bool]:
    if any(k in text for k in KEEP_FR):
        return text, False
    original = text
    for pat, repl in FR_FIX:
        # IGNORECASE：句首的 "Ton dentelle" 首字母大写，也要能匹配
        text = re.sub(pat, repl, text, flags=re.IGNORECASE)
    return text, text != original


def fix_pt(text: str) -> Tuple[str, bool]:
    if any(k in text for k in KEEP_PT):
        return text, False
    original = text
    for pat, repl in PT_FIX:
        text = re.sub(pat, repl, text, flags=re.IGNORECASE)
    return text, text != original


def fix_text(text: str, lang: str) -> Tuple[str, bool]:
    return fix_fr(text) if lang == "fr" else fix_pt(text)


# 修复后仍视为病句的特征
RESIDUAL: Dict[str, List[str]] = {
    "fr": [r"\b(ta|ton|la|les)\s+(?:propre\s+)?dentelle\b"],
    "pt": [r"\b(?:seu|sua)\s+lace\b"],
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
    ap = argparse.ArgumentParser(description="fr/pt 蕾丝语义修复")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total = 0
    for lang in ("fr", "pt"):
        lang_total = 0
        for fpath in sorted(CONTENT.glob(f"{lang}/*.json")):
            if ".bak_" in fpath.name:
                continue
            data = json.loads(fpath.read_text(encoding="utf-8"))
            leaves: List[Tuple[str, str]] = []
            walk(data, leaves)
            changed = 0
            for path, text in leaves:
                new, hit = fix_text(text, lang)
                if not hit:
                    continue
                residual = [p for p in RESIDUAL[lang]
                            if re.search(p, new, flags=re.IGNORECASE)]
                if residual:
                    continue
                set_by_path(data, path, new)
                changed += 1
            if changed:
                print(f"  {lang}/{fpath.name}: 修复 {changed} 条")
                lang_total += changed
                if not args.dry:
                    bak = fpath.with_name(f"{fpath.name}.bak_lace_{stamp}")
                    shutil.copy2(fpath, bak)
                    fpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
        print(f"{lang}: 修复 {lang_total} 条")
        total += lang_total

    print(f"\n合计：修复 {total}")
    if args.dry:
        print("dry-run：未写盘")
    else:
        print(f"已写盘，备份后缀 .bak_lace_{stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
