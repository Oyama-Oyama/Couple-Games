#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the complete role table for all sixty v4 frames.

Every frame imposes a grammatical role on its slot. Reading the whole
combination matrix showed the roles the tag table had been missing:

  "把你的手放在你的X上"     needs a SURFACE you can put a hand on
  "把『你的X』这个词说出口"  needs something with a WORD for it
  "此刻你更想要哪个：你的X，还是我的手"  needs something comparable
  "你希望我更想要你的X吗"    needs something DESIRABLE

A tag set cannot express "needs a word for it", so the frame list below
names the accepted roles explicitly. The roles are the slot tags, so the
two tables stay in one vocabulary.

Each entry is read as: which slot tags may fill this frame.
"""
import io
import os
import sys

PATH = "gen_v4_data.py"

# Role groups, named for what the frame asks the slot to be.
BODY = "BODY_YOU"          # a part of the partner's body
GARMENT = "GARMENT"        # something worn
ACT = "ACT"                # an action that can be performed
FEEL_THING = "FEEL_THING"  # a feeling that happens once (a shiver, a sigh)
FEEL = "FEEL"              # a feeling as a state (wanting, hush)
STATE = "STATE"            # a condition (heat, weight, aching)
WORD_THING = "WORD_THING"  # a thing with a name (a secret, a promise)
WORD_STATE = "WORD_STATE"  # an inner state (a fear, a longing)
DIALOGUE = "DIALOGUE"      # something said (a question, an answer)
CRAVE_THING = "CRAVE_THING"  # a craving you can point at (voice, eyes)
CRAVE = "CRAVE"            # a craving as a quality (closeness, warmth)

# A surface the speaker can touch, hold or rest a hand on.
SURFACE = [BODY, GARMENT]
# Something with parts, so "which part of it" works.
PARTITIVE = [BODY, GARMENT, ACT, FEEL_THING, WORD_THING, CRAVE_THING]
# Something you could want more of.
DESIRABLE = [ACT, FEEL_THING, WORD_THING, CRAVE_THING]
# Something with a word for it, that you can put into words.
SAYABLE = [WORD_THING, WORD_STATE, DIALOGUE]
# Something you can be gentle or bold with.
TOUCHABLE = [BODY, GARMENT, ACT, CRAVE_THING]
# Something you can show, look at, notice.
VISIBLE = [BODY, GARMENT, ACT, FEEL_THING]
# Something that can be handed over.
GIVABLE = [BODY, GARMENT, ACT, FEEL_THING, WORD_THING, WORD_STATE, CRAVE_THING]
# Something that can be cared for, or that can want something from you.
CARABLE = [FEEL_THING, FEEL, STATE, WORD_STATE]
# Something you can compare, or that has a before and after.
SENSORY = [BODY, GARMENT, ACT, FEEL_THING, FEEL, CRAVE_THING]
# Anything at all - the frame makes no demand on the slot.
BROAD = [BODY, GARMENT, ACT, FEEL_THING, FEEL, STATE, WORD_THING,
         WORD_STATE, DIALOGUE, CRAVE_THING, CRAVE]

TABLE = {
    # fam 0 - where to begin
    0:  ([BODY, GARMENT],                       # explore a surface
         [BODY, GARMENT, ACT, FEEL_THING, WORD_THING, CRAVE_THING],
         BROAD),
    # fam 1 - what lingers
    1:  (["BODY_ME"],                           # "my X" - my own body
         [ACT, FEEL_THING, WORD_THING, WORD_STATE, DIALOGUE, FEEL,
          CRAVE_THING, CRAVE],
         VISIBLE),
    # fam 2 - consent and wanting
    2:  (SURFACE,                               # get closer to a surface
         BROAD,
         DESIRABLE),
    # fam 3 - what draws you back
    3:  (BROAD,
         DESIRABLE,
         BROAD),
    # fam 4 - touch
    4:  (TOUCHABLE,
         SURFACE,                               # trace a surface
         SURFACE),                              # rest a hand on a surface
    # fam 5 - showing and naming
    5:  (VISIBLE,
         SAYABLE,                               # say the word for it
         SAYABLE),                              # write it on my skin
    # fam 6 - choosing and comparing
    6:  (SURFACE + [ACT],                      # comparable with my hands
         SENSORY,
         BROAD),
    # fam 7 - the story behind it
    7:  ([ACT, FEEL_THING, WORD_THING, WORD_STATE, DIALOGUE, FEEL,
          CRAVE_THING, CRAVE],
         BROAD,
         BROAD),
    # fam 8 - where it goes next
    8:  ([BODY, GARMENT, ACT, CRAVE_THING, WORD_THING],
         BROAD,
         PARTITIVE),
    # fam 9 - hidden and unspoken
    9:  ([WORD_THING, WORD_STATE, DIALOGUE, FEEL_THING, FEEL, CRAVE_THING,
          CRAVE],                              # keep a secret inside it
         [BODY, GARMENT, ACT, FEEL_THING, WORD_THING, CRAVE_THING],
         [ACT, FEEL_THING, WORD_THING, WORD_STATE, DIALOGUE, FEEL,
          CRAVE_THING, CRAVE]),
    # fam 10 - teasing
    10: ([ACT, BODY, GARMENT, CRAVE_THING],
         SURFACE + [ACT],
         [ACT, BODY, GARMENT, CRAVE_THING, WORD_THING]),
    # fam 11 - how I treat it
    11: (TOUCHABLE,
         TOUCHABLE,
         GIVABLE),
    # fam 12 - trust
    12: (GIVABLE,
         [BODY, GARMENT, ACT, FEEL_THING],      # something that can slow down
         [BODY, GARMENT, ACT, FEEL_THING, WORD_THING, WORD_STATE, DIALOGUE,
          CRAVE_THING]),
    # fam 13 - mirroring
    13: (SURFACE + [ACT],
         VISIBLE,
         BROAD),
    # fam 14 - naming and honesty
    14: ([WORD_THING, WORD_STATE, DIALOGUE, FEEL_THING, CRAVE_THING],
         [BODY, GARMENT, ACT, FEEL_THING, CRAVE_THING],
         [WORD_THING, WORD_STATE, DIALOGUE, FEEL_THING, CRAVE_THING]),
    # fam 15 - what stays with you
    15: (VISIBLE,
         BROAD,
         PARTITIVE),
    # fam 16 - pace
    16: (SURFACE + [ACT],
         SURFACE + [ACT],
         SURFACE + [ACT]),
    # fam 17 - unspoken
    17: (BROAD,
         [WORD_THING, WORD_STATE, DIALOGUE, FEEL_THING, FEEL],
         BROAD),
    # fam 18 - care
    18: (CARABLE,
         CARABLE + [BODY, CRAVE, CRAVE_THING],
         CARABLE + [CRAVE, CRAVE_THING]),
    # fam 19 - only this
    19: (BROAD,
         VISIBLE,
         BROAD),
}


def _block_end(src, start):
    """Index just past the closing brace of the block that starts at *start*.

    Searching for "\n}\n" picks up the wrong brace whenever a nested block
    ends a line, which silently swallowed the newline after the table.
    """
    depth = 0
    i = start
    while i < len(src):
        ch = src[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced braces")


def render():
    lines = ["TEMPLATE_TAGS = {"]
    for fam in range(20):
        rules = TABLE[fam]
        lines.append(f"    {fam}: ({rules[0]}, {rules[1]}, {rules[2]}),")
    lines.append("}")
    return "\n".join(lines)


def main():
    # Guard: several block-rewriting scripts have damaged this file before.
    import subprocess
    chk = subprocess.run([sys.executable,
                           os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "check_generator_integrity.py")],
                          capture_output=True, text=True)
    if chk.returncode != 0:
        print(chk.stdout or chk.stderr)
        raise SystemExit("gen_v4_data.py is damaged - fix it first")

    src = io.open(PATH, encoding="utf-8").read()
    a = src.index("TEMPLATE_TAGS = {")
    b = _block_end(src, a)
    src = src[:a] + render() + "\n" + src[b:]

    # The role groups are named above the table, so the definitions have to
    # live in the module too.
    if "\nSURFACE = [" not in src:
        groups = """
# Role groups: what each frame asks its slot to be.
SURFACE = ["BODY_YOU", "GARMENT"]
PARTITIVE = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING", "WORD_THING",
             "CRAVE_THING"]
DESIRABLE = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING", "WORD_THING",
             "CRAVE_THING"]
SAYABLE = ["WORD_THING", "WORD_STATE", "DIALOGUE"]
TOUCHABLE = ["BODY_YOU", "GARMENT", "ACT", "CRAVE_THING"]
VISIBLE = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING"]
GIVABLE = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING", "WORD_THING",
           "WORD_STATE", "CRAVE_THING"]
CARABLE = ["FEEL_THING", "FEEL", "STATE", "WORD_STATE"]
SENSORY = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING", "FEEL", "CRAVE_THING"]
BROAD = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING", "FEEL", "STATE",
         "WORD_THING", "WORD_STATE", "DIALOGUE", "CRAVE_THING", "CRAVE"]

"""
        anchor = "TEMPLATE_TAGS = {"
        i = src.index(anchor)
        src = src[:i] + groups.lstrip("\n") + src[i:]

    # MANIP_FRAMES is now redundant: the role table expresses every frame.
    if "MANIP_FRAMES = {" in src:
        a = src.index("MANIP_FRAMES = {")
        b = _block_end(src, a)
        src = src[:a] + src[b:]

    io.open(PATH, "w", encoding="utf-8").write(src)
    chk = subprocess.run([sys.executable,
                           os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "check_generator_integrity.py")],
                          capture_output=True, text=True)
    if chk.returncode != 0:
        print(chk.stdout or chk.stderr)
        raise SystemExit("the rewrite damaged gen_v4_data.py")
    print("TEMPLATE_TAGS rewritten for all 60 frames")


if __name__ == "__main__":
    main()
