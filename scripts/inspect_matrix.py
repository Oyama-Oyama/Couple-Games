#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render every frame with the slots its role rules actually accept.

Spot checks found one defect class at a time. This prints the finished
sentence for each (frame, slot) pair the generator will really produce, so
the whole surface can be read in one pass.

    python3 scripts/inspect_matrix.py zh          # every layer
    python3 scripts/inspect_matrix.py zh v4       # one layer
    python3 scripts/inspect_matrix.py zh v4 8 2   # one frame
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    lang = sys.argv[1] if len(sys.argv) > 1 else "zh"
    layer = sys.argv[2] if len(sys.argv) > 2 else "all"
    only_fam = int(sys.argv[3]) if len(sys.argv) > 3 else None
    only_t = int(sys.argv[4]) if len(sys.argv) > 4 else None

    import gen_v4_data as v4

    print(f"########## {lang} ##########")

    if layer in ("all", "v4"):
        print("===== v4 =====")
        for ci, fam in enumerate(v4.CYCLES4[lang]):
            if only_fam is not None and ci != only_fam:
                continue
            rules = v4.TEMPLATE_TAGS.get(ci)
            for ti, tpl in enumerate(fam[5]):
                if only_t is not None and ti != only_t:
                    continue
                print(f"\n[fam{ci} t{ti}] {tpl}")
                accepted = set(rules[ti]) if rules else None
                for bank in fam[4]:
                    slots = v4.BANKS4[lang][bank]
                    tags = v4.slot_tags(lang, bank)
                    seen = set()
                    for idx, s in enumerate(slots):
                        if accepted is not None and tags[idx] not in accepted:
                            continue
                        key = (tags[idx], s)
                        if key in seen:
                            continue
                        seen.add(key)
                        print(f"    {tpl.replace('{X}', s)}")

    if layer in ("all", "v3"):
        import gen_v3_data as v3
        print("\n===== v3 =====")
        for ci, (typ, tier, tags, dur, bank, tpls) in enumerate(v3.ROTATION[lang]):
            if only_fam is not None and ci != only_fam:
                continue
            slots = v3.BANKS[lang][bank]
            for ti, tpl in enumerate(tpls):
                if only_t is not None and ti != only_t:
                    continue
                print(f"\n[fam{ci} t{ti}] {tpl}")
                for s in slots:
                    print(f"    {s}")

    if layer in ("all", "v1"):
        import gen_closer_decks as g
        print("\n===== v1 =====")
        for typ, tier, tags, dur, tpl, slots in (g.DATA[lang]["families"]
                                                 + g.EXTRA_FAMILIES.get(lang, [])):
            print(f"\n[{tpl}]")
            for s in slots:
                print(f"    {s}")


if __name__ == "__main__":
    main()
