#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 dist 下的题库（纯数组）转换成 app/assets/content 的 DTO 结构 {"questions":[...]}。

语言映射：
  dist 的 pt_br -> app 目录 pt
  dist 的 en/zh/zh_tw/ja/ko/es -> 同名 app 目录
  当前应用仅支持以上七种语言，不导出或安装法语题库。

转换内容：
  每题只保留 app DTO 认识的 5 个字段：id / tier / tags / prompt / options。
  生成器附加的 source / license / source_url 等溯源字段予以剥离，
  避免把第三方元数据带进运行时资源（溯源信息仍保留在 dist 与 THIRD_PARTY_NOTICES.md）。

用法：
  python export_to_app.py --dist dist --out app_ready
  python export_to_app.py --dist dist --out app_ready --install   # 额外写入 app 资源目录（先备份）
"""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List

# dist 语言 -> app 资源目录名
LANG_TO_DIR: Dict[str, str] = {
    "en": "en",
    "zh": "zh",
    "zh_tw": "zh_tw",
    "ja": "ja",
    "ko": "ko",
    "pt_br": "pt",
    "es": "es",
}

DTO_FIELDS = ("id", "tier", "tags", "prompt", "options")

# app 消费的互动标签白名单（ConsentFilter / TagDisplayMapper）
APP_TAGS = {
    "deep_talk", "playful", "physical_light", "bite_lick",
    "clothing_dare", "restraint_light", "blindfold", "roleplay",
}


# 开源原题的 category:* 标签 -> app 互动标签（保留 prompt 原文，仅补归类标签）
CATEGORY_TO_APP_TAG = {
    "fun": "playful",
    "everyday": "playful",
    "would_you_rather": "playful",
    "deep": "deep_talk",
    "talk": "deep_talk",
    "love": "deep_talk",
    "us": "deep_talk",
    "people": "deep_talk",
    "life_plans": "deep_talk",
    "money": "deep_talk",
    "celebrations": "deep_talk",
    "daily_rituals": "deep_talk",
    "cycle_support": "deep_talk",
    "long_distance": "deep_talk",
    "new_parents": "deep_talk",
    "conflict_repair": "deep_talk",
    "emotional_reconnection": "deep_talk",
    "mismatched_desire": "deep_talk",
}


def infer_app_tag(tags: List[str]) -> str | None:
    """从 tags 推断 app 互动标签。优先取已有标签，其次按 category 映射。"""
    for t in tags:
        if t in APP_TAGS:
            return t
    for t in tags:
        if t.startswith("category:"):
            cat = t.split(":", 1)[1]
            mapped = CATEGORY_TO_APP_TAG.get(cat)
            if mapped:
                return mapped
    return None


def convert_item(raw: Dict) -> Dict:
    """剥离溯源字段，只保留 app DTO 字段；为开源原题补 app 互动标签。"""
    item = {k: raw[k] for k in DTO_FIELDS if k in raw}
    # 校验字段齐全
    missing = set(DTO_FIELDS) - set(item)
    if missing:
        raise ValueError(f"题目 {raw.get('id', '?')} 缺字段: {sorted(missing)}")
    if not isinstance(item["options"], list) or len(item["options"]) != 4:
        raise ValueError(f"题目 {item['id']} options 非 4 项")
    if item["tier"] not in (1, 2, 3, 4):
        raise ValueError(f"题目 {item['id']} tier 非法: {item['tier']}")
    # tags 需含至少一个 app 互动标签，否则 ConsentFilter 无法归类。
    # 开源原题无 app 标签，按其 category 推断后追加（不动 prompt/source 原文）。
    app_tag = infer_app_tag(item["tags"])
    if app_tag is None:
        raise ValueError(f"题目 {item['id']} 无法推断 app 互动标签: {item['tags']}")
    if not any(t in APP_TAGS for t in item["tags"]):
        item["tags"] = list(item["tags"]) + [app_tag]
    return item


def export(dist: Path, out: Path) -> Dict[str, int]:
    out.mkdir(parents=True, exist_ok=True)
    counts: Dict[str, int] = {}
    for lang, app_dir in LANG_TO_DIR.items():
        src = dist / f"couple_quiz_{lang}.json"
        data = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError(f"{src} 不是数组结构")
        items = [convert_item(x) for x in data]
        # 跨语言 ID 对齐校验
        ids = [x["id"] for x in items]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{lang} 存在重复 ID")

        dest_dir = out / app_dir
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / "couple_quiz.json"
        dest.write_text(
            json.dumps({"questions": items}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        counts[lang] = len(items)
        print(f"[export] {lang:6s} -> {app_dir:6s} {len(items):5d} 题")
    return counts


def install(out: Path, assets_content: Path) -> None:
    """把 app_ready 下的题库写入 app 资源目录，写入前备份原文件。"""
    if not assets_content.is_dir():
        raise ValueError(f"app 资源目录不存在: {assets_content}")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for lang, app_dir in LANG_TO_DIR.items():
        src = out / app_dir / "couple_quiz.json"
        dest_dir = assets_content / app_dir
        dest = dest_dir / "couple_quiz.json"
        if not src.is_file():
            raise ValueError(f"缺少待安装文件: {src}")
        if dest.is_file():
            backup = dest_dir / f"couple_quiz.json.bak_{stamp}"
            shutil.copy2(dest, backup)
            print(f"[backup] {app_dir}: {backup.name}")
        shutil.copy2(src, dest)
        print(f"[install] {app_dir}/couple_quiz.json  <-  {lang}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dist", type=Path, default=Path("dist"))
    ap.add_argument("--out", type=Path, default=Path("app_ready"))
    ap.add_argument("--install", action="store_true", help="写入 app 资源目录（自动备份）")
    ap.add_argument(
        "--assets-content",
        type=Path,
        default=Path("../app/src/main/assets/content"),
        help="app/src/main/assets/content 路径（相对 --out 所在工作目录）",
    )
    args = ap.parse_args()
    counts = export(args.dist, args.out)
    print(f"[done] 导出 {len(counts)} 个语言，共 {sum(counts.values())} 题 -> {args.out}")
    if args.install:
        install(args.out, args.assets_content)
        print(f"[done] 已安装七种支持语言到 {args.assets_content}")


if __name__ == "__main__":
    main()
