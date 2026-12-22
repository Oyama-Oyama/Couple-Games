#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VelvetCouples · v21 机翻病句全量审计（中文/繁中）

背景：v21 批次是静态牌，英文源句本身不通（如 "to slowly warming hollow of
the spine"），机翻到中文后叠加出重复助词与错配介词：

  A "用先用…"        —— 模板动词 "用" + 槽位 "先用…" 叠加
  B "沿着极慢地气息"  —— "沿着" + "地" 级修饰，介词与副词错配
  C "…于到X"         —— "于" + "到" 双介词
  D "深度探索X到Y"    —— 槽位已含终点，再加"到"冗余

本脚本只做只读审计与样本导出，不写盘。修复由 fix_v21_defects.py 负责。
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "app" / "src" / "main" / "assets" / "content"

FILES = [
    "decks.json", "extreme_modes.json", "intimate_modes.json",
    "party_duel.json", "roleplay_scenarios.json", "scratch_cards.json",
]
LANGS = ["zh", "zh_tw"]

# 病句模式 → 编号。顺序即修复优先级。
# 注意 F 模式必须收紧："一路温柔轻吻到颈侧"是正常中文，
# 只有 "…吻于到耳垂" 这种 "于/到" 双介词叠加才算病句。
PATTERNS: Dict[str, str] = {
    "A_use_double": r"用先用",
    "B_along_adv": r"沿着[^，。（）]{0,8}地",
    "C_yu_duo": r"于到",
    "D_focus_breath_along": r"专注用呼吸沿着",
    "E_explore_to": r"深度探索[^，。（）]{0,24}到",
    "F_yilu_to": r"于到[^，。（）]{0,20}",
}


def walk(node, out: List[Tuple[str, str]], path: str = "") -> None:
    """递归收集所有字符串叶子，附带 JSON 路径。"""
    if isinstance(node, dict):
        for key, value in node.items():
            walk(value, out, f"{path}/{key}")
    elif isinstance(node, list):
        for idx, value in enumerate(node):
            walk(value, out, f"{path}/{idx}")
    elif isinstance(node, str):
        out.append((path, node))


def audit(lang: str) -> List[Dict]:
    hits: List[Dict] = []
    for fname in FILES:
        fpath = CONTENT / lang / fname
        if not fpath.is_file():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        leaves: List[Tuple[str, str]] = []
        walk(data, leaves)
        for path, text in leaves:
            for code, pat in PATTERNS.items():
                if re.search(pat, text):
                    hits.append({
                        "file": fname, "path": path, "pattern": code,
                        "lang": lang, "text": text,
                    })
    return hits


def main() -> int:
    all_hits: List[Dict] = []
    for lang in LANGS:
        hits = audit(lang)
        all_hits.extend(hits)
        counter = Counter(h["pattern"] for h in hits)
        print(f"== {lang}: 命中 {len(hits)}  {dict(counter)}")
        by_file = Counter(h["file"] for h in hits)
        for fname, n in by_file.most_common():
            print(f"     {fname:26s} {n}")
        for hit in hits[:2]:
            print(f"     [{hit['pattern']}] {hit['file']}{hit['path']}")
            print(f"        {hit['text'][:150]}")

    out = ROOT / "question_test" / "v21_defect_samples.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(all_hits, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n样本导出 {out}（{len(all_hits)} 条）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
