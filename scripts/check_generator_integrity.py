#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that gen_v4_data.py still has every block the other scripts need.

Several scripts rewrite blocks in that file. When a block is located by
searching for a closing brace on its own line, the search can land on a
nested block instead and silently swallow the text after it - which once
removed the gender table, the replacements table and a helper function.

This script lists what is present so the damage is visible immediately.

    python3 scripts/check_generator_integrity.py
"""
import io
import os
import re
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "gen_v4_data.py")

REQUIRED = [
    ("BANKS4", r'^BANKS4 = \{'),
    ("CYCLES4", r'^CYCLES4\["en"\]'),
    ("SLOT_TAGS", r'^SLOT_TAGS = \{'),
    ("SLOT_ROLE_INDEX", r'^SLOT_ROLE_INDEX = \{'),
    ("TEMPLATE_TAGS", r'^TEMPLATE_TAGS = \{'),
    ("STATE_INDEX", r'^STATE_INDEX = \{'),
    ("DIALOGUE_INDEX", r'^DIALOGUE_INDEX = \{'),
    ("MANIP_INDEX", r'^MANIP_INDEX = \{'),
    ("REPLACEMENTS", r'^REPLACEMENTS = \{'),
    ("GENDER_TABLE", r'^GENDER_TABLE = '),
    ("gender_data import", r'from gender_data import'),
    ("slot_tags()", r'^def slot_tags\('),
    ("slot_role_tags()", r'^def slot_role_tags\('),
    ("is_manipulable()", r'^def is_manipulable\('),
    ("correct_determiner()", r'^def correct_determiner\('),
    ("correct_text_determiners()", r'^def correct_text_determiners\('),
    ("correct_korean_particles()", r'^def correct_korean_particles\('),
    ("_normalize_banks()", r'^def _normalize_banks\('),
    ("_normalize_banks() call", r'^_normalize_banks\(\)'),
    ("GENDER_TABLE build", r'^GENDER_TABLE = _build_gender_table'),
]


def main():
    if not os.path.exists(PATH):
        print(f"  {PATH} not found")
        return 1
    src = io.open(PATH, encoding="utf-8").read()

    missing = []
    for name, pattern in REQUIRED:
        if not re.search(pattern, src, re.M):
            missing.append(name)

    # The file has to parse, and the names other scripts import have to be
    # defined.
    try:
        import ast
        ast.parse(src)
    except SyntaxError as e:
        print(f"  SYNTAX ERROR line {e.lineno}: {e.text}")
        return 1

    if missing:
        print(f"  MISSING blocks: {', '.join(missing)}")
        return 1
    print("  gen_v4_data.py: all required blocks present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
