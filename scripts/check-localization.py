#!/usr/bin/env python3
"""
Basic Android XML localization checker.
Usage: python scripts/check-localization.py [path/to/res]
Default path: app/src/main/res

Checks:
- XML parse errors
- string/plurals/array key presence across locale values folders
- printf-style placeholder token parity (best-effort)
This is a lightweight checker, not a full Android resource compiler.
"""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import re
from collections import defaultdict

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("app/src/main/res")
if not ROOT.exists():
    raise SystemExit(f"Resource directory not found: {ROOT}")

def locale_for(folder_name):
    if folder_name == "values":
        return "default"
    if folder_name.startswith("values-"):
        return folder_name[len("values-"):]
    return None

def local_tag(tag):
    return tag.split("}", 1)[-1]

def placeholders(text):
    if not text:
        return set()
    # Best-effort printf-style placeholders such as %1$s, %d, %.2f.
    return set(re.findall(r"%(?:\d+\$)?[-#+ 0,(<]*\d*(?:\.\d+)?[a-zA-Z%]", text))

def collect_values(xml_path):
    result = {}
    tree = ET.parse(xml_path)
    for child in tree.getroot():
        tag = local_tag(child.tag)
        if tag not in {"string", "plurals", "string-array", "array"}:
            continue
        key = child.attrib.get("name")
        if not key:
            continue
        if tag == "string":
            value = "".join(child.itertext())
            result[key] = (tag, placeholders(value))
        else:
            tokens = set()
            for item in child.iter():
                tokens |= placeholders("".join(item.itertext()))
            result[key] = (tag, tokens)
    return result

locales = defaultdict(dict)
errors = []
for folder in sorted(ROOT.iterdir()):
    loc = locale_for(folder.name) if folder.is_dir() else None
    if not loc:
        continue
    for xml in folder.glob("*.xml"):
        try:
            locales[loc].update(collect_values(xml))
        except ET.ParseError as exc:
            errors.append(f"XML parse error: {xml}: {exc}")

if "default" not in locales:
    raise SystemExit(f"No default values/ resource folder found under {ROOT}")

base = locales["default"]
print(f"Resource root: {ROOT}")
print(f"Default keys: {len(base)}")
print(f"Locales found: {', '.join(sorted(locales))}")

for loc, values in sorted(locales.items()):
    if loc == "default":
        continue
    missing = sorted(set(base) - set(values))
    extra = sorted(set(values) - set(base))
    mismatched = []
    for key in sorted(set(base) & set(values)):
        base_type, base_tokens = base[key]
        loc_type, loc_tokens = values[key]
        if base_type != loc_type:
            mismatched.append(f"{key}: resource type {base_type} vs {loc_type}")
        if base_tokens != loc_tokens:
            mismatched.append(f"{key}: placeholders {sorted(base_tokens)} vs {sorted(loc_tokens)}")
    print(f"\n[{loc}]")
    print(f"  Missing keys: {len(missing)}")
    for key in missing[:50]:
        print(f"    - {key}")
    print(f"  Extra keys: {len(extra)}")
    for key in extra[:50]:
        print(f"    - {key}")
    print(f"  Type/placeholder mismatches: {len(mismatched)}")
    for item in mismatched[:50]:
        print(f"    - {item}")

for error in errors:
    print(f"ERROR: {error}")

if errors:
    raise SystemExit(2)
