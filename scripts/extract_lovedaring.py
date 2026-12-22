#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 lovedaring.com/zh 提取情侣游戏题目，保留简体原文，输出结构化 JSON。

题目页面公开可浏览（无需登录），结构为单个 <ol class="grid"> + <li>，
每题带 <span> 编号前缀。本脚本抓取全部游戏页并解析。

用法：
    python scripts/extract_lovedaring.py --fetch      # 抓取并缓存 HTML
    python scripts/extract_lovedaring.py              # 解析并写出 JSON
"""
from __future__ import annotations

import argparse
import html as H
import json
import re
import time
import urllib.request
from urllib.parse import quote
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache_lovedaring"
OUT = ROOT / "question_test" / "dist" / "lovedaring_questions.json"
BASE = "https://lovedaring.com"
CATALOG = BASE + "/zh/couple-games"

LEVELS = ("轻松", "适中", "深入", "火辣")


def fetch(url: str, timeout: int = 30) -> str:
    # 路径含中文，需 percent 编码；quote 保留 / : 等结构字符
    safe_url = quote(url, safe=":/?=&%")
    req = urllib.request.Request(safe_url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")


def fetch_all() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    cat = fetch(CATALOG)
    (CACHE / "_catalog.html").write_text(cat, encoding="utf-8")

    links = sorted(set(re.findall(r'href="(/zh/games/[^"]+)"', cat)))
    # 目录链接形如 /zh/games/合集/游戏（4 段）；合集入口只有 3 段，排除
    games = [l for l in links if len(l.strip("/").split("/")) == 4]
    print(f"  目录页 {len(links)} 个链接，其中游戏页 {len(games)} 个")

    manifest = []
    for i, link in enumerate(games, 1):
        parts = link.strip("/").split("/")  # ['zh','games',合集,游戏]
        collection, game = parts[2], parts[3]
        fn = CACHE / (re.sub(r"[^0-9A-Za-z一-龥]+", "_", game) + ".html")
        if not fn.exists():
            raw = None
            for attempt in range(3):
                try:
                    raw = fetch(BASE + link, timeout=45)
                    break
                except Exception as exc:
                    if attempt == 2:
                        print(f"  [{i}/{len(games)}] 失败 {game}: {type(exc).__name__}")
                    else:
                        time.sleep(1.5)
            if raw is None:
                continue
            fn.write_text(raw, encoding="utf-8")
            time.sleep(0.3)
        manifest.append({
            "collection": collection,
            "game": game,
            "url": BASE + link,
            "file": fn.name,
        })
        print(f"  [{i}/{len(games)}] {collection}/{game}")

    (CACHE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"  已缓存 {len(manifest)} 个游戏页")


class QuestionParser(HTMLParser):
    """提取 ol 内 li 的编号与文本。"""

    def __init__(self) -> None:
        super().__init__()
        self.in_ol = False
        self.in_li = False
        self.num = ""
        self.in_span = False
        self.text = ""
        self.items: List[Tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "ol":
            self.in_ol = True
        elif tag == "li" and self.in_ol:
            self.in_li = True
            self.num = ""
            self.text = ""
        elif tag == "span" and self.in_li:
            self.in_span = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self.in_span:
            self.in_span = False
        elif tag == "li" and self.in_li:
            self.items.append((self.num.strip(), self.text.strip()))
            self.in_li = False
        elif tag == "ol":
            self.in_ol = False

    def handle_data(self, data: str) -> None:
        if self.in_li:
            if self.in_span:
                self.num += data
            else:
                self.text += data


def clean(text: str) -> str:
    text = H.unescape(text)
    text = text.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def load_level_map() -> dict:
    """从目录页提取每个游戏链接对应的舒适度级别 badge。"""
    cat = (CACHE / "_catalog.html").read_text(encoding="utf-8")
    level_map = {}
    for m in re.finditer(r'href="(/zh/games/[^"]+)"', cat):
        chunk = cat[m.end():m.end() + 700]
        for lv in LEVELS:
            if f">{lv}</span>" in chunk:
                level_map[m.group(1)] = lv
                break
    return level_map


def parse_game(meta: dict) -> dict:
    raw = (CACHE / meta["file"]).read_text(encoding="utf-8")
    parser = QuestionParser()
    parser.feed(raw)

    title_m = re.search(r"<title>(.*?)</title>", raw)
    page_title = clean(title_m.group(1)) if title_m else ""
    count_m = re.search(r"(\d+)\s*个", page_title)
    page_count = int(count_m.group(1)) if count_m else 0

    questions = []
    for num, text in parser.items:
        text = clean(text)
        if not text:
            continue
        qid = f"ld_{meta['game']}_{len(questions)+1:03d}"
        questions.append({
            "id": qid,
            "number": num,
            "index": len(questions) + 1,
            "prompt": text,
            "source_url": meta["url"],
        })

    return {
        "collection": meta["collection"],
        "game": meta["game"],
        "page_title": page_title,
        "level": "",  # 由 main() 从目录页 badge 补全
        "page_count": page_count,
        "count": len(questions),
        "source_url": meta["url"],
        "questions": questions,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="提取 Love Daring 情侣游戏题目")
    ap.add_argument("--fetch", action="store_true", help="抓取并缓存 HTML")
    args = ap.parse_args()

    if args.fetch:
        fetch_all()
        return 0

    manifest_file = CACHE / "manifest.json"
    if not manifest_file.exists():
        print("缺少 manifest，请先运行 --fetch")
        return 1
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    level_map = load_level_map()

    games = []
    for meta in manifest:
        g = parse_game(meta)
        path = meta["url"].replace(BASE, "")
        g["level"] = level_map.get(path, "")
        for q in g["questions"]:
            q["level"] = g["level"]
        games.append(g)
        flag = "" if not g["page_count"] or g["page_count"] == g["count"] else f" (标题 {g['page_count']})"
        print(f"  {g['collection']}/{g['game']}: {g['count']} 题{flag}")

    # 归纳高频提问框架，作为「学习模板」的核心价值
    core = ("填空", "猜猜看", "这个还是那个", "坦白轮盘")
    patterns = {
        "填空": "填空：“<带留白的陈述句>___。”",
        "猜猜看": "猜猜看：<猜测对方想法/感受的问题>？",
        "这个还是那个": "这个还是那个：<A>，还是<B>？",
        "坦白轮盘": "坦白轮盘：“<关于对方的陈述>”——这句话有多真实/符合？（1-10分）",
    }
    all_prompts = [q["prompt"] for g in games for q in g["questions"]]
    templates = []
    for name in core:
        matches = [p for p in all_prompts
                   if p.startswith(name + "：") or p.startswith(name + ":")]
        matches.sort(key=len)
        samples = [matches[0], matches[len(matches) // 2], matches[-1]] if matches else []
        templates.append({"name": name, "count": len(matches),
                          "pattern": patterns[name], "samples": samples})
    for g in games:
        for q in g["questions"]:
            q["template"] = next(
                (name for name in core
                 if q["prompt"].startswith(name + "：") or q["prompt"].startswith(name + ":")),
                "开放式提问",
            )

    by_collection = {}
    for g in games:
        by_collection.setdefault(g["collection"], []).append(g)

    payload = {
        "meta": {
            "source": BASE,
            "language": "zh-CN",
            "note": "题目逐字保留简体原文。题目列表公开可浏览，游戏功能需账号。版权归原作者所有。",
            "collection_count": len(by_collection),
            "game_count": len(games),
            "question_count": sum(g["count"] for g in games),
        },
        "collections": [
            {
                "collection": name,
                "games": [g for g in games if g["collection"] == name],
            }
            for name in sorted(by_collection)
        ],
        "template_analysis": {
            "note": "从题目中归纳的高频提问框架，可作为自有题库的写作模板。",
            "core_templates": templates,
            "core_coverage": sum(t["count"] for t in templates),
            "level_by_game": dict(__import__("collections").Counter(g["level"] for g in games)),
            "level_by_question": dict(__import__("collections").Counter(
                q["level"] for g in games for q in g["questions"])),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n合计 {payload['meta']['collection_count']} 个合集 / "
          f"{payload['meta']['game_count']} 个游戏 / {payload['meta']['question_count']} 题")
    print(f"已写出 {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
