#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 toz-app.com 情侣专题文章提取题目，保留繁中原文，输出结构化 JSON。

输入：.cache_toz/*.html（由 --fetch 抓取并缓存）
输出：question_test/dist/toz_couples_questions.json

解析规则
--------
* 页面正文是 <h2> 分类 + <ol><li> 题目的结构。
* 排除规则说明类 ol（标题含「規則/怎麼玩/玩法/小提示」）。
* 题目原文逐字保留（仅做 HTML 反转义与首尾空白规整）。
* 每题记录：id / 游戏类型 / 分类 / 题号 / 原文 / 来源 URL。

用法：
    python scripts/extract_toz_couples.py --fetch      # 抓取并缓存 HTML
    python scripts/extract_toz_couples.py              # 解析并写出 JSON
"""
from __future__ import annotations

import argparse
import html as H
import json
import re
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache_toz"
OUT = ROOT / "question_test" / "dist" / "toz_couples_questions.json"
BASE = "https://toz-app.com/zh-Hant/blog/"

# (slug, 游戏类型 key, 游戏类型显示名)
GAMES: List[Tuple[str, str, str]] = [
    ("party-games/100-couples-put-a-finger-down-questions", "put_finger_down", "放下手指如果"),
    ("party-games/118-couples-hot-seat-questions", "hot_seat", "快問快答"),
    ("party-games/130-couples-yes-or-no-questions", "yes_or_no", "是或否，不准解釋"),
    ("party-games/100-couples-truth-or-dare-questions", "truth_or_dare", "真心話大冒險"),
    ("drinking-games/117-couples-truth-or-drink-questions", "truth_or_drink", "真心話大冒險（喝酒版）"),
    ("party-games/169-couples-shes-a-10-but-questions", "shes_a_10_but", "他/她是 10 分但是"),
    ("party-games/169-couples-quiz-questions", "couples_quiz", "情侶問答"),
    ("party-games/121-couples-paranoia-questions", "paranoia", "偏執狂遊戲"),
    ("party-games/55-couples-two-truths-and-a-lie-ideas", "two_truths_lie", "兩真一假"),
    ("party-games/115-couples-spin-the-bottle-questions", "spin_bottle", "轉瓶子"),
    ("party-games/121-couples-21-questions", "21_questions", "21 個問題"),
    ("party-games/100-couples-whos-most-likely-to-questions", "whos_most_likely", "誰最有可能"),
    ("party-games/100-couples-never-have-i-ever-questions", "never_have_i_ever", "我從來沒有"),
    ("party-games/100-couples-would-you-rather-questions", "would_you_rather", "你寧願"),
]

# 规则/玩法说明类 ol 的标题特征（这些不是题目）
RULE_HEAD = re.compile(r"規則|怎麼玩|玩法|小提示|提示")


class BlockParser(HTMLParser):
    """提取 (h2/h3 标题, 紧随 ol 的 li 文本列表)。"""

    def __init__(self) -> None:
        super().__init__()
        self.head = ""
        self.in_head = False
        self.blocks: List[Tuple[str, List[str]]] = []
        self.buf: List[str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("h2", "h3"):
            self.head = ""
            self.in_head = True
        elif tag == "ol":
            self.buf = []
        elif tag == "li" and self.buf is not None:
            self.buf.append("")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("h2", "h3"):
            self.in_head = False
        elif tag == "ol" and self.buf is not None:
            self.blocks.append((self.head.strip(), self.buf))
            self.buf = None

    def handle_data(self, data: str) -> None:
        if self.in_head:
            self.head += data
        elif self.buf is not None and self.buf:
            self.buf[-1] += data


def fetch() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    for slug, _, _ in GAMES:
        fn = CACHE / (slug.split("/")[-1] + ".html")
        if fn.exists():
            print(f"  缓存已存在 {fn.name}")
            continue
        req = urllib.request.Request(BASE + slug, headers={"User-Agent": "Mozilla/5.0"})
        try:
            raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except Exception as exc:
            print(f"  抓取失败 {slug}: {type(exc).__name__} {exc}")
            continue
        fn.write_text(raw, encoding="utf-8")
        print(f"  已缓存 {fn.name} ({len(raw)} bytes)")
        time.sleep(0.4)


def clean(text: str) -> str:
    """反转义 HTML 实体、去除残留标签、规整空白。"""
    text = H.unescape(text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def parse_game(slug: str, key: str, name: str) -> dict:
    fn = CACHE / (slug.split("/")[-1] + ".html")
    raw = fn.read_text(encoding="utf-8")
    parser = BlockParser()
    parser.feed(raw)

    title_m = re.search(r"<title>(.*?)</title>", raw)
    article_title = clean(title_m.group(1)) if title_m else ""

    categories: List[dict] = []
    seen: set[str] = set()
    idx = 0
    for head, items in parser.blocks:
        head = clean(head)
        if not head or RULE_HEAD.search(head):
            continue
        cleaned = [clean(x) for x in items]
        cleaned = [x for x in cleaned if x]
        if not cleaned:
            continue
        questions = []
        for q in cleaned:
            idx += 1
            if q in seen:
                # 同一篇内完全重复的题目：保留首次，避免重复计数
                idx -= 1
                continue
            seen.add(q)
            qid = f"toz_{key}_{idx:03d}"
            questions.append({
                "id": qid,
                "index": idx,
                "prompt": q,
                "category": head,
                "source_url": BASE + slug,
            })
        if questions:
            categories.append({
                "category": head,
                "count": len(questions),
                "questions": questions,
            })

    return {
        "game_key": key,
        "game_name": name,
        "article_title": article_title,
        "source_url": BASE + slug,
        "count": sum(c["count"] for c in categories),
        "categories": categories,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="提取 TOZ 情侣专题题目")
    ap.add_argument("--fetch", action="store_true", help="抓取并缓存 HTML")
    args = ap.parse_args()

    if args.fetch:
        fetch()
        return 0

    games = []
    for slug, key, name in GAMES:
        fn = CACHE / (slug.split("/")[-1] + ".html")
        if not fn.exists():
            print(f"  缺少缓存 {fn.name}，请先运行 --fetch")
            continue
        g = parse_game(slug, key, name)
        games.append(g)
        print(f"  {key:20} {g['count']:4} 题 / {len(g['categories'])} 分类")

    payload = {
        "meta": {
            "source": BASE,
            "language": "zh-Hant",
            "note": "题目逐字保留繁中原文；规则/玩法说明未收录。版权归原作者所有。",
            "game_count": len(games),
            "question_count": sum(g["count"] for g in games),
        },
        "games": games,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n合计 {payload['meta']['game_count']} 个游戏 / {payload['meta']['question_count']} 题")
    print(f"已写出 {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
