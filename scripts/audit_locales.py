#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""English-benchmark QA audit for the localized Closer deck.

English is the structural benchmark: for every generated card index, all
languages must carry the same id/type/tier/tags/duration. On top of that, each
language is checked independently for:

  1. exact / normalized duplicate question text
  2. cross-language text leakage (English words in non-English copy, wrong
     script, CJK chars leaking into kana/hangul, etc.)
  3. unnatural-language markers (doubled particles, stray spaces before
     punctuation, broken clitics, leftover slot markers, developer jargon)

The audit is read-only: it prints findings and exits non-zero if any hard
problem is found, so it can gate a build.

Usage:
    python audit_locales.py
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "app", "src", "main", "assets", "content")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "pt"]
DECK_ID = "deck_closer"

# --- rules -----------------------------------------------------------------

# English function words that must not appear verbatim in non-English copy.
# Short/cognate words that legitimately coincide are excluded per language.
EN_LEAK = {
    "zh": [], "zh_tw": [], "ja": [], "ko": [],
    # "stop" is excluded: it is a normal loanword in French/Spanish/Portuguese
    # consent language ("dit stop" / "dice stop" / "diz stop").
    "es": ["the", "your", "with", "what", "when", "this", "that", "should",
           "touch", "kiss", "want", "more", "only", "would"],
    "pt": ["the", "your", "with", "what", "when", "this", "that", "should",
           "touch", "kiss", "want", "more", "only", "would"],
}

# Regex for developer/placeholder jargon in any language.
JARGON = re.compile(
    r"\{X\}|\{slot\}|\bnull\b|\btemplate\b|\bplaceholder\b|\bundefined\b|"
    r"\bTODO\b|\blorem\b|\bdebug\b|\bID\b", re.I)

# Language-specific naturalness checks: (label, regex).
NATURAL = {
    "zh": [
        ("空格+标点", re.compile(r"\s+[，。？！；：]")),
        ("重复的字", re.compile(r"(.)\1{3,}")),
    ],
    "zh_tw": [
        ("空格+標點", re.compile(r"\s+[，。？！；：]")),
        # Flag only genuinely simplified characters (traditional equivalents
        # would be 觸/愛/撫/視/臥 etc.). 凝 and 臥 are identical in both scripts.
        ("簡體殘留", re.compile(r"[触爱抚视卧们这来说时后样过问间话请语]")),
    ],
    "ja": [
        # まででいい is native Japanese (まで + でいい); a でで preceded by ま
        # is correct. Other doubled で denote a real particle error.
        ("助词重复", re.compile(r"(?<!ま)でで|(のの|をを|がが|にに|はは)")),
        ("空格+标点", re.compile(r"\s+[、。？！]")),
        ("中文字符残留", re.compile(r"[们这来说时后样过问间话请语]" )),
        ("韩文残留", re.compile(r"[\uac00-\ud7af]")),
    ],
    "ko": [
        # Drop 가가 (part of the verb 다가가다) and 멈춰 from the rule; they
        # are legitimate words, not doubled particles.
        ("助词重复", re.compile(r"(을을|를를|이이|의의|에에)")),
        ("空格+标点", re.compile(r"\s+[,.!?]")),
        ("中文字符残留", re.compile(r"[\u4e00-\u9fff]")),
        ("日文假名残留", re.compile(r"[\u3040-\u30ff]")),
    ],
    "es": [
        # A space before ¿/¡ (e.g. ": ¿…") is correct Spanish typography.
        ("空格+标点", re.compile(r"\s+[,.!]")),
        ("重复冠词", re.compile(r"\b(el el|la la|los los|las las|un un|una una)\b", re.I)),
        ("CJK残留", re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")),
    ],
    "pt": [
        ("空格+标点", re.compile(r"\s+[,.!?;:]")),
        ("重复冠词", re.compile(r"\b(o o|a a|os os|as as|um um|uma uma)\b", re.I)),
        ("CJK残留", re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")),
    ],
    "en": [
        ("空格+标点", re.compile(r"\s+[,.!?;:]")),
        ("CJK残留", re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")),
    ],
}


def load_deck(lang):
    with open(os.path.join(ROOT, lang, "decks.json"), encoding="utf-8") as f:
        root = json.load(f)
    return next(d for d in root["decks"] if d["id"] == DECK_ID)


def norm(text):
    """Normalize for duplicate detection: lowercase, strip punctuation/space."""
    return re.sub(r"[\s\W_]+", "", text, flags=re.UNICODE).lower()


def main():
    decks = {lang: load_deck(lang) for lang in LANGS}
    en = decks["en"]["cards"]
    problems = []

    # 1) Structural benchmark: identical metadata at every index.
    for lang in LANGS:
        cards = decks[lang]["cards"]
        if len(cards) != len(en):
            problems.append(f"[STRUCT] {lang}: card count {len(cards)} != en {len(en)}")
            continue
        for i, (c, ref) in enumerate(zip(cards, en)):
            if (c["id"], c["type"], c["tier"], c["durationSec"]) != \
               (ref["id"], ref["type"], ref["tier"], ref["durationSec"]) or \
               sorted(c["tags"]) != sorted(ref["tags"]):
                problems.append(f"[STRUCT] {lang}[{i}]: metadata differs from en")
                break

    # 2) Per-language duplicate + naturalness checks.
    for lang in LANGS:
        cards = decks[lang]["cards"]
        seen = {}
        dup_count = 0
        for i, c in enumerate(cards):
            text = c["text"]
            key = norm(text)
            if key in seen:
                if dup_count < 3:
                    problems.append(f"[DUP] {lang}[{i}] == [{seen[key]}]: {text}")
                dup_count += 1
            else:
                seen[key] = i

            if JARGON.search(text):
                problems.append(f"[JARGON] {lang}[{i}]: {text}")

            if lang in EN_LEAK:
                for word in EN_LEAK[lang]:
                    if re.search(r"\b" + re.escape(word) + r"\b", text, re.I):
                        problems.append(f"[EN-LEAK] {lang}[{i}] '{word}': {text}")
                        break

            for label, rx in NATURAL.get(lang, []):
                m = rx.search(text)
                if m:
                    problems.append(f"[NAT-{label}] {lang}[{i}] '{m.group(0)}': {text}")
                    break

        if dup_count:
            problems.append(f"[DUP-SUMMARY] {lang}: {dup_count} duplicate(s)")

    # 3) Romance determiner/noun gender+number agreement. Reuse the same
    #    corrector the generator applies; any remaining mismatch after
    #    correction would indicate a noun missing from the lexicon.
    try:
        from gen_v4_data import correct_text_determiners
        for lang in ("es", "pt"):
            for i, c in enumerate(decks[lang]["cards"]):
                fixed = correct_text_determiners(lang, c["text"])
                if fixed != c["text"]:
                    problems.append(
                        f"[GENDER] {lang}[{i}] uncorrected agreement: {c['text']}")
    except ImportError:
        pass

    # 4) Meaningless template x slot pairings. Abstract prompts must not land
    #    on concrete body parts / clothing (e.g. "story behind your neck").
    MEANINGLESS = {
        "en": [r"story behind your (?:neck|wrist|shoulder|jaw|hand|button|zipper|collar)",
               r"sound does your (?:neck|wrist|shoulder|jaw) ",
               r"name would you give your (?:neck|wrist|button|zipper)",
               r"your (?:neck|wrist|button|zipper) to take us",
               r"your (?:neck|wrist|shoulder) want gentle or firm"],
        "zh": [r"(?:脖颈|手腕|肩膀|下颌|锁骨|纽扣|拉链)(?:背后的故事|发出什么声音|起什么名字|把我们带到|想要轻柔)"],
        "zh_tw": [r"(?:脖頸|手腕|肩膀|下顎|鎖骨|鈕扣|拉鍊)(?:背後的故事|發出什麼聲音|起什麼名字|把我們帶到|想要輕柔)"],
    }
    for lang, patterns in MEANINGLESS.items():
        for i, c in enumerate(decks[lang]["cards"]):
            for p in patterns:
                if re.search(p, c["text"]):
                    problems.append(f"[MEANINGLESS] {lang}[{i}]: {c['text']}")
                    break

    # 5) Forceful / coercive modifiers must be absent from all localized copy.
    try:
        from soften_copy import apply_to_text as soften_text
        for lang in LANGS:
            for i, c in enumerate(decks[lang]["cards"]):
                if soften_text(lang, c["text"]) != c["text"]:
                    problems.append(f"[TONE] {lang}[{i}]: {c['text']}")
    except ImportError:
        pass

    # 6) Romance plural-subject / singular-verb agreement in the new decks.
    AGREEMENT = {
        # "qué/tu señal de tus X hace" has a singular subject (qué/señal),
        # so a singular verb there is correct — exclude those frames.
        "es": [r"(?<!qué de )\btus \w+ (?:dice|está|quiere)\b"],
        "pt": [r"\bseus \w+ (?:diz|está|quer)\b", r"\bsuas \w+ (?:diz|está|quer)\b"],
    }
    for lang, patterns in AGREEMENT.items():
        for i, c in enumerate(decks[lang]["cards"]):
            for p in patterns:
                if re.search(p, c["text"], re.I):
                    problems.append(f"[AGREEMENT] {lang}[{i}]: {c['text']}")
                    break

    # 7) Semantic gate: abstract frame + concrete slot, and partner frame
    #    filled with the speaker's own body. Same module the generator uses.
    try:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from semantic_gate import (check_semantics, check_template_matrix,
                                  check_ownership_rules)
        for issue in check_template_matrix():
            problems.append(f"[GATE-MATRIX] {issue}")
        for issue in check_ownership_rules():
            problems.append(f"[GATE-OWNER] {issue}")
        for lang in LANGS:
            for issue in check_semantics(lang, decks[lang]["cards"]):
                problems.append(f"[GATE] {lang}: {issue}")
    except ImportError:
        pass

    # 8) Subject-position number agreement (French singular verb on a plural
    #    slot). The templates were rewritten to be number-neutral, so any hit
    #    means a plural slot slipped into a subject frame again.
    NUMBER_AGREEMENT = {
        "es": [r"\b(?:qué|cuál|qué) (\w+s) (?:se quedará|quedará|es|está)\b"],
        "pt": [r"\b(?:qual|que) (\w+s) (?:fica|fica com|fica)\b"],
    }
    for lang, patterns in NUMBER_AGREEMENT.items():
        for i, c in enumerate(decks[lang]["cards"]):
            for p in patterns:
                if re.search(p, c["text"], re.I):
                    problems.append(f"[NUMBER] {lang}[{i}]: {c['text']}")
                    break

    # 9) Cross-script contamination: a template must not contain characters
    #    from another language. A stray draft line once leaked Chinese text
    #    into the Japanese templates, so this is checked on every template.
    SCRIPT_RULES = {
        "en": (r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "CJK"),
        "es": (r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "CJK"),
        "pt": (r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", "CJK"),
        "ja": (r"[\uac00-\ud7af]", "Hangul"),
        "ko": (r"[\u4e00-\u9fff\u3040-\u30ff]", "CJK/Kana"),
        "zh": (r"[\u3040-\u30ff\uac00-\ud7af]", "Kana/Hangul"),
        "zh_tw": (r"[\u3040-\u30ff\uac00-\ud7af]", "Kana/Hangul"),
    }
    try:
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from gen_v4_data import CYCLES4
        for lang, (rx, label) in SCRIPT_RULES.items():
            for ci, fam in enumerate(CYCLES4.get(lang, [])):
                for ti, tpl in enumerate(fam[5]):
                    if re.search(rx, tpl):
                        problems.append(f"[SCRIPT] {lang} family{ci} t{ti} "
                                        f"contains {label}: {tpl}")
        # Japanese must actually contain kana or kanji; a line that is pure
        # Chinese with no kana at all is a leaked draft, not Japanese.
        for ci, fam in enumerate(CYCLES4.get("ja", [])):
            for ti, tpl in enumerate(fam[5]):
                if (re.search(r"[\u4e00-\u9fff]", tpl)
                        and not re.search(r"[\u3040-\u30ff]", tpl)):
                    problems.append(f"[SCRIPT] ja family{ci} t{ti} "
                                    f"is Chinese without kana: {tpl}")
    except ImportError:
        pass

    # 10) Korean particle agreement. The Korean banks mix vowel- and
    #     consonant-ending nouns, so a template that appends a fixed
    #     particle produces the wrong form for one of the two groups.
    try:
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from gen_v4_data import BANKS4
        from gen_v3_data import BANKS as BANKS3
        ko_slots = set()
        for b, ss in BANKS4.get("ko", {}).items():
            ko_slots.update(ss)
        for b, ss in BANKS3.get("ko", {}).items():
            ko_slots.update(ss)

        def _jong(ch):
            code = ord(ch)
            return (code - 0xAC00) % 28 if 0xAC00 <= code <= 0xD7A3 else -1

        for i, c in enumerate(decks["ko"]["cards"]):
            for m in re.finditer(r"([가-힣]+)(은|는|이|가|을|를)(?![가-힣])", c["text"]):
                word, part = m.group(1), m.group(2)
                if word not in ko_slots:
                    continue
                j = _jong(word[-1])
                if j < 0:
                    continue
                has_final = j != 0
                wrong = ((part in ("을", "를") and (part == "을") != has_final)
                         or (part in ("은", "는") and (part == "은") != has_final)
                         or (part in ("이", "가") and (part == "이") != has_final))
                if wrong:
                    problems.append(f"[KO-PARTICLE] ko[{i}]: {c['text']}")
                    break
    except ImportError:
        pass

    # 11) Role coverage: every frame must accept at least one slot from
    #     every bank it crosses, and every bank it crosses must actually
    #     contribute cards. A role table that quietly empties a bank is a
    #     table that has drifted.
    try:
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from gen_v4_data import BANKS4, CYCLES4, TEMPLATE_TAGS, slot_role_tags
        for lang in ("en", "zh", "zh_tw", "ja", "ko", "es", "pt"):
            for ci, fam in enumerate(CYCLES4.get(lang, [])):
                rules = TEMPLATE_TAGS.get(ci)
                if not rules:
                    continue
                for ti, tpl in enumerate(fam[5]):
                    accepted = set(rules[ti])
                    usable_total = 0
                    for bank in fam[4]:
                        roles = slot_role_tags(lang, bank)
                        usable_total += sum(1 for slot_roles in roles
                                            if slot_roles.intersection(accepted))
                    if usable_total == 0:
                        problems.append(
                            f"[ROLE] {lang} family{ci} t{ti}: no slot can "
                            f"fill this frame: {tpl}")
    except ImportError:
        pass

    # 12) Romance number agreement: a singular verb must not take a plural
    #     subject ("¿Es tus manos...?"). The v3 craving bank holds plural
    #     entries, so the frames around it have to stay number-neutral.
    # Only a copula that takes the slot as its subject is wrong. "o que
    # voce mais quer e suas maos" is correct - the copula agrees with the
    # clause - so the verb must open the sentence.
    NUMBER_SUBJECT = {
        "es": r"^[\u00bf\u00a1]?\s*(Es|Soy|Eres)\s+(tus|las|los)\s",
        "pt": r"^[\u00bf\u00a1]?\s*(\u00c9|Sou)\s+(suas|seus|as|os)\s",
    }
    for lang, pat in NUMBER_SUBJECT.items():
        for i, c in enumerate(decks[lang]["cards"]):
            if re.search(pat, c["text"]):
                problems.append(f"[NUMBER] {lang}[{i}]: {c['text']}")

    # 13) Report.

    if problems:
        print(f"FAIL: {len(problems)} finding(s)")
        for p in problems[:80]:
            print("  " + p)
        if len(problems) > 80:
            print(f"  ... and {len(problems)-80} more")
        return 1
    print(f"PASS: {len(en)} cards/language, {len(LANGS)} languages, "
          f"metadata aligned to en; no duplicates, leakage, or naturalness flags.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
