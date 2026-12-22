#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep the role table in docs/题目生成规范.md in sync with the code.

The document states, for each of the sixty frames, which grammatical role
the slot must fill. That table is the one an AI generator reads, so it has
to match scripts/write_role_table.py exactly - a frame that accepts one
role in the code and another in the document would let a generator produce
sentences the gates then reject.

This script rewrites that section of the document from the source.

    python3 scripts/sync_spec_doc.py
"""
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DOC = os.path.join("docs", "题目生成规范.md")
START = "### 5.4 框架与角色的对照（60 个 v4 框架）"
END = "\n---\n\n## 6. 硬性规则"


def role_names(tags, groups):
    """Name the role groups that exactly cover *tags*."""
    names = []
    for name, members in groups.items():
        if set(members) == set(tags):
            names.append(name)
    if names:
        return " + ".join(sorted(names, key=lambda n: len(groups[n]), reverse=True))
    # Fall back to listing the tags.
    return "、".join(sorted(tags))


def main():
    import gen_v4_data as v
    import write_role_table as w

    groups = {
        "SURFACE": w.SURFACE, "PARTITIVE": w.PARTITIVE, "DESIRABLE": w.DESIRABLE,
        "SAYABLE": w.SAYABLE, "TOUCHABLE": w.TOUCHABLE, "VISIBLE": w.VISIBLE,
        "GIVABLE": w.GIVABLE, "CARABLE": w.CARABLE, "SENSORY": w.SENSORY,
        "BROAD": w.BROAD,
    }

    lines = [START, "",
             "本表由 `scripts/sync_spec_doc.py` 从 `scripts/write_role_table.py` 自动生成，",
             "请勿手工编辑。", "",
             "| 族 | 框架（中文） | 所需角色 |", "|---|---|---|"]
    for fam in range(20):
        tpls = v.CYCLES4["zh"][fam][5]
        for ti, tpl in enumerate(tpls):
            tags = set(v.TEMPLATE_TAGS[fam][ti])
            lines.append(f"| {fam} | {tpl} | {role_names(tags, groups)} |")
    lines.append("")
    table = "\n".join(lines)

    doc = io.open(DOC, encoding="utf-8").read()
    a = doc.index(START)
    b = doc.index(END, a)
    doc = doc[:a] + table + doc[b:]
    io.open(DOC, "w", encoding="utf-8").write(doc)
    print("spec role table synced")


if __name__ == "__main__":
    main()
