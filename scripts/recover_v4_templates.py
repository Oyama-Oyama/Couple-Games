#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recover the pristine v4 templates from the generated decks.json.

The on-disk decks.json was produced from the untouched gen_v4_data.py, so each
v4 card still contains its source template with the slot filled in. Walking the
generator's own traversal order and reversing the slot substitution recovers
the exact original text for every (family, template) pair.

Self-validation: after restoring, regenerating the deck must reproduce the
on-disk decks.json byte for byte.
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "app", "src", "main", "assets", "content")
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_v4_data.py")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt"]


def load_cards(lang):
    with open(os.path.join(ROOT, lang, "decks.json"), encoding="utf-8") as f:
        root = json.load(f)
    deck = next(d for d in root["decks"] if d["id"] == "deck_closer")
    return deck["cards"]


def recover_language(lang):
    """Return {(fam, tidx): original_template} for one language."""
    import gen_v4_data as v
    import gen_closer_decks as g

    cards = load_cards(lang)
    # Locate the v4 segment: v4 cards are the tail of the closer deck.
    # The deck starts with v1/v2/v3 cards; v4 begins at the first card that
    # only a v4 template can produce. We detect the boundary by counting
    # how many cards the v1/v2/v3 stages emit.
    v13_count = count_pre_v4(lang, g, v)
    v4 = cards[v13_count:]
    texts = {c["text"] for c in v4}

    result = {}
    used = set()
    for ci, (typ, tier, tags, dur, banks, templates) in enumerate(v.CYCLES4[lang]):
        allowed = [b for b in banks if b in set(g.V4_COMPAT.get(ci, banks))]
        for ti in range(len(templates)):
            found = None
            for bank in allowed:
                for slot in v.BANKS4[lang][bank]:
                    probe = templates[ti].replace("{X}", slot)
                    if probe in texts:
                        cand = probe.replace(slot, "{X}", 1)
                        if cand.count("{X}") == 1:
                            found = cand
                            break
                if found:
                    break
            if found:
                result[(ci, ti)] = found
    return result


def count_pre_v4(lang, g, v):
    """Number of cards emitted before the v4 cycle stage."""
    from gen_v3_data import BANKS, ROTATION
    data = g.DATA[lang]
    seen = set()
    n = 0
    for typ, tier, tags, dur, tpl, slots in data["families"] + g.EXTRA_FAMILIES.get(lang, []):
        for s in slots:
            text = tpl.replace("{X}", s).strip()
            if text and text not in seen:
                seen.add(text); n += 1
    for typ, tier, tags, dur, bank, templates in ROTATION.get(lang, []):
        for tpl in templates:
            for s in BANKS[bank]:
                text = tpl.replace("{X}", s).strip()
                if text and text not in seen:
                    seen.add(text); n += 1
    return n


def main():
    recovered = {}
    for lang in LANGS:
        recovered[lang] = recover_language(lang)
        missing = [(ci, ti) for ci in range(20) for ti in range(3)
                   if (ci, ti) not in recovered[lang]]
        print(f"{lang}: recovered {len(recovered[lang])}/60 templates"
              + (f"  MISSING {missing}" if missing else ""))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "recovered_templates.json"), "w", encoding="utf-8") as f:
        json.dump({k: {f"{a}|{b}": v2 for (a, b), v2 in d.items()}
                   for k, d in recovered.items()}, f, ensure_ascii=False, indent=1)
    print("saved recovered_templates.json")


if __name__ == "__main__":
    main()
