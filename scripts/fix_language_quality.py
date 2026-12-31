#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨语言表述质量修复（幂等）。

修复范围：
  1. 编码丢失：西语/英文文本里被替换成 '?' 的重音字符与撇号
  2. 标题分隔符：' ? ' 还原为 ' · '
  3. 句后双空格：折叠为单空格（源头 generator_templates.json + 已生成资源）
  4. 日文误用简体汉字：课后 -> 授業後
  5. 模板里逗号后误大写：', Have' -> ', have'

用法：
    python scripts/fix_language_quality.py [--dry]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Tuple

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "app" / "src" / "main" / "assets" / "content"

# 编码丢失：必须是完整词形匹配，避免误伤正常的 '?'
MOJIBAKE: dict[str, list[Tuple[str, str]]] = {
    "en": [
        (r"partner\?s", "partner's"),
    ],
    "es": [
        (r"\br\?pido\b", "rápido"),
        (r"\bSoberan\?a\b", "Soberanía"),
        (r"\bFantas\?a\b", "Fantasía"),
        (r"\bse\?al\b", "señal"),
        (r"\bmu\?ecas\b", "muñecas"),
        (r"\bl\?nea\b", "línea"),
        (r"\bmir\?ndoos\b", "mirándoos"),
        (r"\bpod\?is\b", "podéis"),
        (r"\bhab\?is\b", "habéis"),
        (r"\bc\?moda\b", "cómoda"),
        (r"\bdetr\?s\b", "detrás"),
        # 缺倒问号 + 主谓不一致：与其它语言的「今晚更想要哪一个」对齐
        (r"Lo que más quieres esta noche es (.+?)\?", r"¿Qué quieres más esta noche: \1?"),
    ],
}

DOUBLE_SPACE = re.compile(r" {2,}")
TITLE_Q = re.compile(r" \? ")
COMMA_CAP = re.compile(r"(,\s+)(Have|Make|Keep|Add)(?=\s)")
JA_SIMPLIFIED = re.compile(r"课后")


def fix_text(text: str, lang: str, key: str = "") -> Tuple[str, int]:
    """返回 (修复后的文本, 修改次数)。"""
    original = text
    n = 0

    for pattern, repl in MOJIBAKE.get(lang, []):
        text, k = re.subn(pattern, repl, text)
        n += k

    # 标题分隔符：仅在 title 字段上处理，避免误伤真实问句
    if key == "title":
        text, k = TITLE_Q.subn(" · ", text)
        n += k

    # 双空格：源头模板和已生成资源统一折叠
    text, k = DOUBLE_SPACE.subn(" ", text)
    n += k

    # 逗号后误大写（仅生成模板中的从句）
    text, k = COMMA_CAP.subn(lambda m: m.group(1) + m.group(2).lower(), text)
    n += k

    if lang == "ja":
        text, k = JA_SIMPLIFIED.subn("授業後", text)
        n += k

    return text, n if text != original else 0


def fix_node(node: Any, lang: str, key: str = "") -> Tuple[Any, int]:
    total = 0
    if isinstance(node, dict):
        for k, v in list(node.items()):
            node[k], n = fix_node(v, lang, str(k))
            total += n
    elif isinstance(node, list):
        for i, v in enumerate(node):
            node[i], n = fix_node(v, lang, key)
            total += n
    elif isinstance(node, str):
        node, total = fix_text(node, lang, key)
    return node, total


def collect_targets() -> list[Tuple[Path, str]]:
    targets: list[Tuple[Path, str]] = []
    seen: set[Path] = set()
    for lang in sorted(p.name for p in CONTENT.iterdir() if p.is_dir()):
        for path in sorted((CONTENT / lang).glob("*.json")):
            if path not in seen:
                seen.add(path)
                targets.append((path, lang))
    return targets


def main() -> int:
    ap = argparse.ArgumentParser(description="跨语言表述质量修复")
    ap.add_argument("--dry", action="store_true", help="只统计，不写盘")
    args = ap.parse_args()

    grand = 0
    for path, lang in collect_targets():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[skip] {path.name}: {exc}")
            continue
        fixed, n = fix_node(data, lang)
        if n:
            grand += n
            rel = path.relative_to(ROOT)
            print(f"{'DRY ' if args.dry else 'FIX '} {rel}: {n} 处")
            if not args.dry:
                path.write_text(
                    json.dumps(fixed, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
    print(f"合计 {grand} 处{'（dry-run，未写盘）' if args.dry else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
