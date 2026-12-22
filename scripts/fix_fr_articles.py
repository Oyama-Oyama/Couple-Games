#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · 法语冠词缩合修复

法语里 de / près de 在元音音节或哑音前必须缩合成 d' / du / des，
机翻时普遍写成 "de un" / "près de un" / "de les" 这类英语直译形式。

注意区分：
  à un / sous un / avec un / dans un  —— 法语正确，不能改
  de un → d'un, de une → d'une, de le → du, de les → des
  près de un → près d'un …

用法
----
    python scripts/fix_fr_articles.py --dry
    python scripts/fix_fr_articles.py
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

# 只有这些需要缩合；à/sous/avec/dans/avec 后的 un/une 保持原样。
ARTICLE_FIX: List[Tuple[str, str]] = [
    (r"\bde un\b", "d'un"),
    (r"\bde une\b", "d'une"),
    (r"\bde le\b", "du"),
    (r"\bde les\b", "des"),
    (r"\bde l'", "de l'"),          # 已是正确形式，保持
    (r"\bprès de un\b", "près d'un"),
    (r"\bprès de une\b", "près d'une"),
    (r"\bprès de le\b", "près du"),
    (r"\bprès de les\b", "près des"),
    (r"\bà côté de un\b", "à côté d'un"),
    (r"\bà côté de une\b", "à côté d'une"),
    (r"\bà côté de le\b", "à côté du"),
    (r"\bà côté de les\b", "à côté des"),
    (r"\boutre de un\b", "outre d'un"),
    (r"\boutre de une\b", "outre d'une"),
    (r"\boutre de le\b", "outre du"),
    (r"\boutre de les\b", "outre des"),
]

# 修复后仍视为病句的特征
RESIDUAL = [r"\bde (un|une|le|les)\b", r"\bprès de (un|une|le|les)\b",
             r"\bà côté de (un|une|le|les)\b", r"\boutre de (un|une|le|les)\b"]


def fix_text(text: str) -> Tuple[str, bool]:
    original = text
    for pat, repl in ARTICLE_FIX:
        text = re.sub(pat, repl, text)
    return text, text != original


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
    ap = argparse.ArgumentParser(description="法语冠词缩合修复")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    total = 0
    for fpath in sorted(CONTENT.glob(f"{LANG}/*.json")):
        if ".bak_" in fpath.name:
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
            print(f"  {fpath.name}: 修复 {changed} 条")
            total += changed
            if not args.dry:
                bak = fpath.with_name(f"{fpath.name}.bak_article_{stamp}")
                shutil.copy2(fpath, bak)
                fpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"\n合计：修复 {total}")
    if args.dry:
        print("dry-run：未写盘")
    else:
        print(f"已写盘，备份后缀 .bak_article_{stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
