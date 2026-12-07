#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Merge per-prop question files (scripts/prop_corpus/<prop>.json) into the 8 locale
extreme_modes.json assets under app/src/main/assets/content/<lang>/.

Each prop file is a JSON array of 20 objects:
  {id, propKey, tier, durationSec, tags, texts:{zh,en,es,fr,ja,ko,pt,zh_tw}}

The resulting propChallenges array contains 32 props x 20 = 640 entries, with the
same ordered ID list in every locale. Non-Chinese locales receive genuine localized
text instead of the old English placeholders.

Also runs a lightweight safety scan for forbidden phrases before writing.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(ROOT, "scripts", "prop_corpus")
CONTENT = os.path.join(ROOT, "app", "src", "main", "assets", "content")

LANGS = ["zh", "en", "es", "fr", "ja", "ko", "pt", "zh_tw"]
LOCALE_DIR = {
    "zh": "zh", "en": "en", "es": "es", "fr": "fr",
    "ja": "ja", "ko": "ko", "pt": "pt", "zh_tw": "zh_tw",
}

CORE_PROPS = ["ice", "blindfold", "oil", "tie", "honey", "mirror", "feather"]
EXTENDED_PROPS = [
    "candle", "silk_scarf", "rose_petals", "warm_blanket", "soft_brush",
    "chocolate", "wine", "phone_timer", "hairbrush", "lip_balm", "perfume",
    "pillow", "sheet", "handcream", "ice_cube_tray", "ribbon", "flower",
    "music", "cushion", "satin_glove", "warm_stone", "paper_note", "fan",
    "bell", "bracelet",
]
ALL_PROPS = CORE_PROPS + EXTENDED_PROPS

# Substring (case-insensitive) forbidden phrases from FullCorpusValidationTest.
FORBIDDEN = {
    "en": [
        "hands behind your back", "unconditionally comply",
        "without letting them touch back", "forcing them to keep watching in the glass",
        "kisss", "focus leave", "giving leave",
        "keep their hands flat against the headboard",
        "press their hands flat against the headboard",
        "can't move for 5 minutes", "hold both wrists gently above their head",
        "wrists pinned overhead", "hands completely behind your back",
    ],
    "zh": ["不许放下", "无条件配合", "不准主动回吻", "只能看着你", "双手贴紧床头板"],
    "zh_tw": ["不許放下", "無條件配合", "不准主動回吻", "只能看著你", "只能看着你"],
    "ja": [
        "両手をベッドボードにつけたまま動かさず", "キス返し禁止", "反撃禁止",
        "手首固定", "両手を背中に回させて動かさず", "両手首を背中で", "両手首を頭上",
    ],
    "ko": [
        "반격 금지", "키스 반격을 금지", "움직이지 못하게", "양손목을 머리 위",
        "양손목을 머리 위로 부드럽게 고정하고",
        "한 손으로 양손목을 머리 위에 살짝 눌러 고정하고", "양손목을 등 뒤", "반격 없이",
        "서로 동의한 편안한 자세를 고르고 손은 자유롭게 움직일 수 있게",
    ],
    "es": [
        "sin que pueda defenderse", "prohíbele devolver el beso", "robándole un beso",
        "beso suave suavemente", "sin pausa", "en frente al tocador tenue",
        "Mantén sus manos pegadas al cabecero", "no puede moverse:",
        "Sujeta ambas muñecas", "Muñecas sujetas", "manos atrás",
        "sin que toque de vuelta",
    ],
    "fr": [
        "sans arrêt", "poignets derrière le dos", "Mains plaquées à la tête de lit",
        "Garde ses mains plaquées contre la tête de lit",
        "clouais doucement à la tête de lit", "Plaque-le contre le mur",
        "Retiens ses poignets derrière", "Maintenez ses poignets derrière",
    ],
    "pt": [
        "sem parar", "sem recuar", "Mãos coladas na cabeceira",
        "Mantenha as mãos dele coladas na cabeceira",
    ],
}


def load_prop(prop):
    path = os.path.join(CORPUS, prop + ".json")
    if not os.path.isfile(path):
        raise RuntimeError("MISSING prop file: " + path)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or len(data) != 20:
        raise RuntimeError("%s: expected 20 entries, got %s" % (prop, len(data)))

    expected_ids = ["pq_%s_%02d" % (prop, i) for i in range(1, 21)]
    got_ids = [q.get("id") for q in data]
    if got_ids != expected_ids:
        raise RuntimeError("%s: ID mismatch\n expected=%s\n got=%s" % (prop, expected_ids, got_ids))

    for i, q in enumerate(data):
        if q.get("propKey") != prop:
            raise RuntimeError("%s[%d]: wrong propKey %r" % (prop, i, q.get("propKey")))
        want_tier = 1 if i < 5 else 2 if i < 10 else 3 if i < 15 else 4
        if q.get("tier") != want_tier:
            raise RuntimeError("%s[%d]: tier %s != %s" % (prop, i, q.get("tier"), want_tier))
        if not isinstance(q.get("durationSec"), int) or q["durationSec"] <= 0:
            raise RuntimeError("%s[%d]: bad durationSec" % (prop, i))
        tags = q.get("tags")
        if not isinstance(tags, list) or "indoor" not in tags:
            raise RuntimeError("%s[%d]: tags must include 'indoor'" % (prop, i))
        texts = q.get("texts")
        if not isinstance(texts, dict) or set(texts.keys()) != set(LANGS):
            raise RuntimeError("%s[%d]: texts keys mismatch: %s" % (prop, i, sorted(texts.keys())))
        for lang in LANGS:
            t = texts[lang]
            if not isinstance(t, str) or len(t.strip()) < 8:
                raise RuntimeError("%s[%d][%s]: text too short/empty" % (prop, i, lang))
            if "\ufffd" in t or "???" in t:
                raise RuntimeError("%s[%d][%s]: replacement char / lossy encoding" % (prop, i, lang))
            for phrase in FORBIDDEN[lang]:
                if phrase.lower() in t.lower():
                    raise RuntimeError("%s[%d][%s]: forbidden phrase %r" % (prop, i, lang, phrase))
    return data


def main():
    all_questions = []
    for prop in ALL_PROPS:
        rows = load_prop(prop)
        all_questions.extend(rows)
        print("OK  %-16s %d questions x %d langs" % (prop, len(rows), len(LANGS)))

    if len(all_questions) != 640:
        raise RuntimeError("Expected 640 total questions, got %d" % len(all_questions))
    ids = [q["id"] for q in all_questions]
    if len(set(ids)) != 640:
        raise RuntimeError("Duplicate IDs detected")

    for lang in LANGS:
        folder = os.path.join(CONTENT, LOCALE_DIR[lang])
        target = os.path.join(folder, "extreme_modes.json")
        with open(target, encoding="utf-8") as f:
            bundle = json.load(f)
        bundle["propChallenges"] = [
            {
                "id": q["id"],
                "propKey": q["propKey"],
                "tier": q["tier"],
                "durationSec": q["durationSec"],
                "tags": q["tags"],
                "text": q["texts"][lang],
            }
            for q in all_questions
        ]
        with open(target, "w", encoding="utf-8") as f:
            json.dump(bundle, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("WROTE %s  (%d prop challenges)" % (target, len(bundle["propChallenges"])))

    print("\nMERGE OK: 32 props x 20 questions x 8 languages")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("MERGE FAILED: %s" % exc, file=sys.stderr)
        sys.exit(1)
