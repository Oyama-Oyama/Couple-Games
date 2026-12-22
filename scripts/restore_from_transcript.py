#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild gen_v4_data.py from this session's tool-call transcript.

The transcript records every Write/Edit applied to the file, so replaying them
in order reproduces the pristine source exactly. Used to undo an
index-off-by-one edit safely.
"""
import io
import json
import os
import re
import sys

TRANSCRIPT = os.environ.get(
    "VELVET_TRANSCRIPT",
    r"C:\Users\ivy\.workbuddy\projects\c-Users-ivy-WorkBuddy-spaces-2026_11_23_09-22-39"
    r"\9f6703f4-db95-47e1-9979-b2ed1091cf0c.jsonl")
TARGET = "gen_v4_data.py"


def find_calls():
    calls = []
    with io.open(TRANSCRIPT, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            blob = json.dumps(rec, ensure_ascii=False)
            if TARGET not in blob:
                continue
            calls.append(rec)
    return calls


def iter_tool_uses(rec):
    """Yield tool_use payloads from either message content or function_call."""
    if rec.get("type") == "function_call":
        name = rec.get("name") or ""
        args = rec.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {}
        yield name, args or {}
        return
    msg = rec.get("message") or rec.get("payload") or {}
    content = msg.get("content")
    if not isinstance(content, list):
        return
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            yield block.get("name") or "", block.get("input") or {}


def main():
    calls = find_calls()
    print(f"transcript records mentioning {TARGET}: {len(calls)}")
    state = None
    applied = []
    for rec in calls:
        for name, inp in iter_tool_uses(rec):
            path = str(inp.get("file_path") or "")
            if not path.endswith(TARGET):
                continue
            if name == "Write":
                state = inp.get("content")
                applied.append(("Write", len(state)))
                print(f"  Write: {len(state)} chars")
            elif name == "Edit":
                if state is None:
                    print("  Edit before Write - skipping")
                    continue
                old = inp.get("old_string")
                new = inp.get("new_string")
                if old in state:
                    state = state.replace(old, new, 1)
                    applied.append(("Edit", len(new)))
                    print(f"  Edit applied ({len(new)} chars)")
                else:
                    print(f"  Edit SKIPPED (old_string not found): {old[:60]!r}")
    if state is None:
        print("could not reconstruct")
        return 1
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), TARGET)
    io.open(out, "w", encoding="utf-8").write(state)
    print(f"wrote {out} ({len(state)} chars, {len(applied)} ops)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
