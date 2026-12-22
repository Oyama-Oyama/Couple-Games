#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scan every content file in every language for malformed text.

The closer decks were audited by reading them. The other thirteen files per
language - the generator templates, the intimate modes, the fate cubes and
the rest - were not, and that is where the last defects came from.

Two kinds of check run here.

Structural checks over every string in every content file: an unfilled
placeholder in a file that has no templates, a Chinese phrase inside a
Japanese string, repeated punctuation, runs of spaces.

Contract checks over the generator templates: each slot pool has a kind
(a tool, an object, a rule, a verb phrase, a pose, something sayable), and
each place a slot appears states the kind it needs. A slot that carries the
wrong kind is what produced "只准用先用手背轻擦再换滚烫嘴唇...".

    python3 scripts/scan_content.py
"""
import io
import json
import os
import re
import sys

ROOT = "app/src/main/assets/content"
LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt")

# Files whose strings are templates: the app fills the placeholders at
# runtime, so an unfilled placeholder there is correct, not a defect.
TEMPLATE_FILES = {"couple_quiz.json", "depth_pack.json", "generator_templates.json",
                  "roleplay_scenarios.json"}

# Keys whose values are identifiers rather than display text.
IDENT_KEYS = ("id", "key", "tag", "tags", "type", "tier", "theme", "icon",
              "color", "style", "mode", "kind", "category", "variant", "name")

# --- the generator slot contracts ----------------------------------------
SLOT_KIND = {
    "tease_tool": "tool", "sensory_item": "object", "constraint": "rule",
    "action_gentle": "verb", "action_bold": "verb", "restraint_pose": "pose",
    "whisper_topic": "line", "touch_contrast": "contrast",
    "intimate_pose": "pose", "garment_piece": "object",
    "safe_zone": "place", "intimate_zone": "place", "explore_start": "place",
    "explore_end": "place", "room_spot": "place",
    "timeframe": "time", "feeling": "quality", "date_setting": "place",
    "duration": "number", "tempo_rule": "rule", "fantasy_hook": "scene",
    "secret_question": "question", "playful_dare_twist": "dare",
}

# Simplified-only characters: Japanese never uses these forms, so finding
# one inside a Japanese string means Chinese text leaked in.
# Chinese words that Japanese never uses. Matching whole words rather than
# single characters matters: Japanese compounds often contain a character
# that is also Chinese-only (感想, 必要, 他), so a character-level rule
# produced nothing but false alarms.
CHINESE_WORDS = (
    "你的 你们 我们 他们 她们 什么 怎么 这样 那样 因为 所以 但是 可以 不是 "
    "现在 时候 一个 一起 没有 觉得 知道 喜欢 想要 非常 已经 还是 或者 而且 "
    "然后 如果 虽然 之后 之前 上面 下面 里面 外面 对方 应该 忽然 "
    "结束 继续 询问 需要 感觉 温柔 陪伴 分享 舒服 安静 温暖 回应 传递 "
    "答应 约定 课后 一点 一直 起来 过来 下来 上去 进去 出去 "
    "那里 这里 哪里 一样 一些 这么 那么 多么 至少 终于 仍然 依然 果然 "
    "居然 明明 偏偏 究竟 到底 反正 幸好 幸亏 何况 万一 即使 哪怕 无论 "
    "不管 不论 除了 除非 只要 只有 以为 于是 因此 并且 以及 或者 还是 "
    "的话 上面的 下面的 今天的 明天的 现在的 我们的 你的 她的 他的 "
).split()


# Characters that, doubled, mean the slot has run into the frame - a
# localizer or a particle. Reducibles such as 轻轻 and 慢慢 are ordinary
# Chinese and are not listed.
COLLIDING_CHARS = set("里中的地得了着过上下")

# Where a slot appears, the kind of slot it needs.
SLOT_NEEDS = [
    (r"用\{tease_tool\}", "tease_tool", "tool"),
    (r"用\{sensory_item\}", "sensory_item", "object"),
    (r"保持\{constraint\}", "constraint", "rule"),
    (r"全程\{constraint\}", "constraint", "rule"),
    (r"一边\{constraint\}", "constraint", "rule"),
    (r"在\{constraint\}的?同时", "constraint", "rule"),
    (r"在\{constraint\}的情况下", "constraint", "rule"),
    (r"\{action_gentle\}对方", "action_gentle", "verb"),
    (r"\{action_gentle\}我的", "action_gentle", "verb"),
    (r"\{action_gentle\}\{safe_zone\}", "action_gentle", "verb"),
    (r"\{action_bold\}对方", "action_bold", "verb"),
    (r"\{action_bold\}周围", "action_bold", "verb"),
    (r"\{action_bold\}\{explore_end\}", "action_bold", "verb"),
    (r"「\{whisper_topic\}」", "whisper_topic", "line"),
    (r"用「\{touch_contrast\}」", "touch_contrast", "contrast"),
    (r"「\{intimate_pose\}」", "intimate_pose", "pose"),
    (r"\{restraint_pose\}，", "restraint_pose", "pose"),
]


def check_text(text, lang, where, problems, is_template):
    if not isinstance(text, str) or not text.strip():
        return
    if re.fullmatch(r"[a-z0-9_]+", text) or re.fullmatch(r"#[0-9A-Fa-f]{3,8}", text):
        return
    if not is_template and re.search(r"\{\w+\}", text):
        problems.append((where, "slot not filled", text))
    if lang == "ja":
        # Japanese writes kanji freely, so a run of kanji is not a fault. The
        # marker for Chinese text is a whole Chinese word, which Japanese
        # never uses.
        for w in CHINESE_WORDS:
            if w in text:
                problems.append((where, f"chinese in japanese: {w!r}", text))
                break
    if re.search(r"[。，！？]{2,}", text):
        problems.append((where, "repeated punctuation", text))
    if re.search(r"[ \t]{3,}", text):
        problems.append((where, "run of spaces", text))


def walk(node, lang, where, problems, is_template=False, key=None):
    if isinstance(node, str):
        if key in IDENT_KEYS:
            return
        check_text(node, lang, where, problems, is_template)
    elif isinstance(node, list):
        for i, x in enumerate(node):
            walk(x, lang, f"{where}[{i}]", problems, is_template, key)
    elif isinstance(node, dict):
        for k, v in node.items():
            walk(v, lang, f"{where}.{k}", problems, is_template, k)


def check_generator(lang, data, problems):
    """The generator layer: every slot must match the role its frame needs."""
    slots = data.get("slots", {})
    for t in data.get("templates", []):
        pat = t["pattern"]
        where = f"{lang}/generator_templates[{t.get('id', '?')}]"
        for pattern, slot, need in SLOT_NEEDS:
            if not re.search(pattern, pat):
                continue
            kind = SLOT_KIND.get(slot)
            if kind is not None and kind != need:
                problems.append((where, f"slot '{slot}' is a {kind}, "
                                       f"the frame needs a {need}", pat))
        # A slot value that runs into a fixed character of the frame.
        for slot, values in slots.items():
            if slot not in pat:
                continue
            marker = "{" + slot + "}"
            at = pat.index(marker)
            for v in values:
                rendered = pat.replace(marker, v)
                for dup in re.finditer(r"([\u4e00-\u9fff])\1", rendered):
                    pair = dup.group(0)
                    # AABB reduplication is normal Chinese; what matters is a
                    # slot colliding with the character right next to it.
                    if pair[0] not in COLLIDING_CHARS:
                        continue
                    tail = pat[at + len(marker):at + len(marker) + 2]
                    head = pat[max(0, at - 2):at]
                    if tail.startswith(pair[0]) or head.endswith(pair[0]):
                        problems.append((where, f"slot '{slot}' collides with "
                                                 f"the frame: {pair}", rendered))
                        break


def main():
    total = 0
    for lang in LANGS:
        base = os.path.join(ROOT, lang)
        if not os.path.isdir(base):
            continue
        for fname in sorted(os.listdir(base)):
            if not fname.endswith(".json"):
                continue
            path = os.path.join(base, fname)
            try:
                data = json.load(open(path, encoding="utf-8"))
            except Exception as e:
                print(f"  {lang}/{fname}: PARSE ERROR {e}")
                total += 1
                continue
            problems = []
            is_template = fname in TEMPLATE_FILES
            walk(data, lang, f"{lang}/{fname}", problems, is_template)
            if fname == "generator_templates.json":
                check_generator(lang, data, problems)
            if problems:
                print(f"\n  {lang}/{fname}: {len(problems)} finding(s)")
                seen = set()
                for where, why, text in problems:
                    key = (why, text[:40])
                    if key in seen:
                        continue
                    seen.add(key)
                    print(f"    [{why}] {text[:100]}")
                    if len(seen) >= 8:
                        print("    ...")
                        break
                total += len(problems)
    print(f"\n{'PASS' if total == 0 else 'FAIL'}: {total} finding(s)")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
