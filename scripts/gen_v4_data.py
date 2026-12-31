# -*- coding: utf-8 -*-
"""v4 'cycle' families for the Closer deck.

A cycle family carries three native templates that all accept a bare-noun slot.
The generator rotates each template across every bank in the family's bank list
with a (bankIndex + templateIndex) offset, so the same idea surfaces in many
sentence shapes and against many vocabularies. All copy is authored natively
per language; nothing is machine translated at build time.

Banks are deliberately bare nouns with consistent grammatical form so a single
template frame can wrap any slot without agreement errors. For the Romance
languages only masculine nouns are used, so "tu/ton/ta" style frames stay
unambiguous.

Structure:
  BANKS4[lang][bankName] = [slot, ...]
  CYCLES4[lang] = [ [type, tier, tags, dur, [bankNames], [tpl,tpl,tpl]], ... ]
"""

BANKS4 = {}
CYCLES4 = {}

# Semantic tags for every v4 slot. Slots are index-aligned across all eight
# languages (12 slots per bank, same order), so one tag table governs every
# language and keeps their card sets identical.
#
#   BODY_YOU  the partner's body      -> "your neck", "你的脖颈"
#   BODY_ME   my own body             -> "my hands", "我的手"
#   ACT       a physical touch action -> "a kiss", "一个吻"
#   FEEL      an internal sensation   -> "a shiver", "一阵战栗"
#   WORD      something sayable       -> "a secret", "一个秘密"
#   GARMENT   clothing / accessory    -> "a collar", "衣领"
#   CRAVE     something wanted        -> "warmth", "体温"
#
# Templates declare which tags they accept; a slot whose tag is not accepted
# is never crossed with that template. This is what keeps every generated
# question answerable instead of semantically empty.
SLOT_TAGS = {
    "body_you": ["BODY_YOU"] * 12,
    "body_me":  ["BODY_ME"] * 12,
    "touch":    ["ACT"] * 12,      # kiss, touch, bite, caress, embrace...
    "feeling":  ["FEEL"] * 12,     # shiver, blush, sigh, heat, pulse...
    "word":     ["WORD"] * 12,     # secret, wish, confession, promise...
    "clothing": ["GARMENT"] * 12,  # button, collar, zipper, belt...
    "crave":    ["CRAVE"] * 12,    # contact, voice, skin, gaze...
}


# A STATE slot is a condition or intensity (heat, flush, aching, weight, a
# press) rather than something a partner possesses and misses. Possession
# frames ("your X would you miss?") must never take a STATE slot.
#
# STATE is stored as slot *indices* so that every language keeps the same
# number of STATE slots per bank. The banks `touch` and `crave` use a
# different slot order in es/fr/pt than in en/zh/ja/ko, so each language
# marks its own non-ownable slot while the counts stay identical and the
# eight decks remain index-aligned.
STATE_INDEX = {
    # A STATE slot is a condition or intensity rather than something a
    # partner possesses and misses: heat, flush, aching, weight, a press.
    # Possession frames ("your X would you miss?") must never take one.
    # The banks are canonical across languages, so one index set serves all.
    "touch": (9,),
    "feeling": (3, 9, 11),
    "crave": (10,),
}

# The `word` bank ends with question and answer - a conversational act, not
# an inner state. They fit "what is your X really about" but not "how should
# I take care of your X".
DIALOGUE_INDEX = {"word": (10, 11)}

# A MANIP slot is a noun you can point at and put to work: "which part of
# your X", "use your X to ...". A body temperature, a worry, a stillness are
# continuous quantities or inner states - they cannot be parted or used as
# an instrument, so frames with those grammar roles must not take them.
MANIP_INDEX = {
    # word: a secret, a wish, a confession, a fantasy, a promise are things
    # you can hold and point at; a fear, a longing, a memory are not.
    "word": (0, 1, 2, 3, 4),
    # crave: a voice, eyes, skin, eye contact, tenderness can be pointed at;
    # a weight and a nearness are quantities.
    "crave": (0, 2, 3, 4, 7, 8),
    # feeling: a shiver, a sigh, a gasp are events you can have "one of";
    # a heat and an ache are conditions.
    "feeling": (0, 1, 2, 4, 5, 8, 10),
}

BANK_BASE_TAG = {
    "body_you": "BODY_YOU",
    "body_me": "BODY_ME",
    "touch": "ACT",
    "feeling": "FEEL",
    "word": "WORD",
    "clothing": "GARMENT",
    "crave": "CRAVE",
}


def slot_tags(lang, bank):
    """Tags for one bank's slots in one language (order matches BANKS4).

    The banks are canonical across languages, so the same index carries the
    same tag in every language.
    """
    base = BANK_BASE_TAG[bank]
    state_idx = set(STATE_INDEX.get(bank, ()))
    dialogue_idx = set(DIALOGUE_INDEX.get(bank, ()))
    tags = []
    for i in range(len(BANKS4[lang][bank])):
        if i in state_idx:
            tags.append("STATE")
        elif i in dialogue_idx:
            tags.append("DIALOGUE")
        elif bank == "feeling" and i in set(MANIP_INDEX.get("feeling", ())):
            # A feeling you can have "one of": a shiver, a blush, a sigh, a
            # breath, a pulse, a tremble, a gasp.
            tags.append("FEEL_THING")
        elif bank == "crave" and i in set(MANIP_INDEX.get("crave", ())):
            # A craving you can point at: a contact, a voice, eyes, skin, a
            # an eye contact, a tenderness.
            tags.append("CRAVE_THING")
        elif bank == "word":
            if i in set(MANIP_INDEX.get("word", ())):
                # A thing you can hold, name and point at: a secret, a wish,
                # a confession, a fantasy, a promise.
                tags.append("WORD_THING")
            else:
                # An inner state you carry: a fear, a desire, a memory, a
                # truth, a longing. This is what "how should I take care of
                # your X" needs.
                tags.append("WORD_STATE")
        else:
            tags.append(base)
    return tags


SLOT_ROLE_INDEX = {
    "touch": {
        "TACTILE_ACTION": (0, 1, 2, 3, 4, 7, 8, 10),
        "DESIRE_SOURCE": (0, 1, 2, 3, 4, 7, 8),
        "VISIBLE_GESTURE": (6,),
    },
    "feeling": {
        "VISIBLE_FEELING": (1,),
    },
    "crave": {
        "VISIBLE_CRAVE": (3, 4),
    },
}


def slot_role_tags(lang, bank):
    """Return all grammatical and semantic roles available to each slot."""
    roles = [{tag} for tag in slot_tags(lang, bank)]
    for role, indices in SLOT_ROLE_INDEX.get(bank, {}).items():
        for index in indices:
            if index < 0 or index >= len(roles):
                raise ValueError(
                    f"{lang}/{bank} role {role} has invalid slot index {index}")
            roles[index].add(role)
    return [frozenset(slot_roles) for slot_roles in roles]


# The banks whose every slot is a concrete, nameable thing: a body part, a
# garment, an action you can perform. They always satisfy a concrete-noun
# frame.
ALWAYS_MANIPULABLE = ("body_you", "body_me", "clothing", "touch")


def is_manipulable(lang, bank, index):
    """True when the slot can serve as a partitive or an instrument."""
    if bank in ALWAYS_MANIPULABLE:
        return True
    return index in set(MANIP_INDEX.get(bank, ()))

# Per-template slot roles. Broad noun classes are supplemented by index-based
# roles where a sentence needs a specific grammatical or semantic function.
SURFACE = ["BODY_YOU", "GARMENT"]
SAYABLE = ["WORD_THING", "WORD_STATE", "DIALOGUE"]
TACTILE = ["TACTILE_ACTION"]
VISIBLE = SURFACE + ["VISIBLE_FEELING", "VISIBLE_CRAVE"]
NOTICEABLE = VISIBLE + ["VISIBLE_GESTURE"]
LOOKABLE = SURFACE + ["VISIBLE_CRAVE"]
CARABLE = ["FEEL_THING", "FEEL", "STATE", "WORD_STATE"]
BROAD = ["BODY_YOU", "GARMENT", "ACT", "FEEL_THING", "FEEL", "STATE",
         "WORD_THING", "WORD_STATE", "DIALOGUE", "CRAVE_THING", "CRAVE"]

TEMPLATE_TAGS = {
    0: (SURFACE, SURFACE + TACTILE + ["FEEL_THING", "CRAVE_THING"],
        SURFACE + TACTILE + ["FEEL_THING", "CRAVE_THING"]),
    1: (["BODY_ME"],
        ["ACT", "FEEL_THING", "WORD_THING", "WORD_STATE", "DIALOGUE",
         "FEEL", "CRAVE_THING", "CRAVE"],
        NOTICEABLE),
    2: (SURFACE, SURFACE + TACTILE,
        TACTILE + ["FEEL_THING", "CRAVE_THING"]),
    3: (BROAD, TACTILE + ["FEEL_THING", "CRAVE_THING"],
        ["BODY_YOU", "GARMENT", "FEEL_THING", "FEEL", "WORD_THING",
         "WORD_STATE", "DIALOGUE", "CRAVE_THING", "CRAVE"]),
    4: (SURFACE, SURFACE, SURFACE),
    5: (VISIBLE, SAYABLE, SAYABLE),
    6: (["DESIRE_SOURCE", "CRAVE_THING"],
        ["DESIRE_SOURCE", "CRAVE_THING"],
        ["DESIRE_SOURCE", "CRAVE_THING"]),
    7: (["WORD_THING", "WORD_STATE", "DIALOGUE", "FEEL"],
        TACTILE + ["FEEL_THING", "FEEL", "WORD_THING", "WORD_STATE",
                   "DIALOGUE", "CRAVE_THING", "CRAVE"],
        TACTILE + ["FEEL_THING", "FEEL", "WORD_THING", "WORD_STATE",
                   "DIALOGUE", "CRAVE_THING", "CRAVE"]),
    8: (TACTILE + ["CRAVE_THING"],
        TACTILE + ["FEEL_THING", "FEEL", "WORD_THING", "WORD_STATE",
                   "CRAVE_THING", "CRAVE"],
        ["BODY_YOU"] + TACTILE + ["FEEL_THING", "WORD_THING", "CRAVE_THING"]),
    9: (["WORD_THING", "WORD_STATE", "DIALOGUE", "FEEL_THING", "FEEL",
         "CRAVE_THING", "CRAVE"],
        SURFACE,
        ["FEEL", "WORD_THING", "WORD_STATE", "DIALOGUE", "CRAVE_THING",
         "CRAVE"]),
    10: (["ACT", "BODY_YOU", "GARMENT", "CRAVE_THING"],
         SURFACE,
         ["ACT", "CRAVE_THING"]),
    11: (["BODY_YOU"] + TACTILE + ["CRAVE_THING"],
         ["BODY_YOU"] + TACTILE + ["CRAVE_THING"],
         ["ACT", "FEEL_THING", "WORD_THING", "WORD_STATE", "CRAVE_THING"]),
    12: (["BODY_YOU"] + TACTILE + ["FEEL_THING", "WORD_THING",
                                   "WORD_STATE", "CRAVE_THING"],
         ["BODY_YOU"],
         TACTILE + ["FEEL_THING", "WORD_THING", "WORD_STATE", "DIALOGUE",
                    "CRAVE_THING"]),
    13: (SURFACE, VISIBLE,
         ["BODY_YOU"] + TACTILE + ["FEEL_THING", "FEEL", "WORD_THING",
                                   "WORD_STATE", "CRAVE_THING", "CRAVE"]),
    14: (["WORD_THING", "WORD_STATE", "DIALOGUE", "FEEL_THING",
          "CRAVE_THING"],
         ["BODY_YOU", "DESIRE_SOURCE", "FEEL_THING", "CRAVE_THING"],
         ["WORD_THING", "WORD_STATE", "DIALOGUE", "FEEL_THING",
          "CRAVE_THING"]),
    15: (NOTICEABLE,
         ["BODY_YOU"] + TACTILE + ["FEEL_THING", "FEEL", "CRAVE_THING",
                                   "CRAVE"],
         ["BODY_YOU"] + TACTILE + ["FEEL_THING", "CRAVE_THING"]),
    16: (TACTILE, TACTILE, SURFACE),
    17: (["BODY_YOU"] + TACTILE + ["FEEL_THING", "FEEL", "STATE",
                                   "CRAVE_THING", "CRAVE"],
         SAYABLE,
         ["BODY_YOU"] + TACTILE + ["FEEL_THING", "FEEL", "STATE",
                                   "WORD_THING", "WORD_STATE", "DIALOGUE",
                                   "CRAVE_THING", "CRAVE"]),
    18: (CARABLE,
         ["FEEL_THING", "FEEL", "STATE", "WORD_STATE", "BODY_YOU",
          "CRAVE", "CRAVE_THING"],
         ["FEEL_THING", "FEEL", "STATE", "WORD_STATE", "CRAVE", "CRAVE_THING"]),
    19: (["BODY_YOU", "GARMENT"] + TACTILE + ["FEEL_THING", "FEEL",
                                               "STATE", "WORD_THING",
                                               "WORD_STATE", "CRAVE_THING",
                                               "CRAVE"],
         LOOKABLE,
         ["BODY_YOU"] + TACTILE + ["FEEL_THING", "FEEL", "STATE",
                                   "WORD_THING", "WORD_STATE", "DIALOGUE",
                                   "CRAVE_THING", "CRAVE"]),
}





def _ko_final_consonant(word):
    """True when a Korean noun ends in a final consonant (받침)."""
    if not word:
        return True
    code = ord(word[-1])
    if not (0xAC00 <= code <= 0xD7A3):
        return True
    return (code - 0xAC00) % 28 != 0


def correct_korean_particles(lang, text, slot):
    """Fix Korean particles that follow a slot, using the final-consonant rule.

    The v4 Korean banks mix vowel- and consonant-ending nouns, so a template
    that appends a fixed particle (을, 이, 가) produces wrong Korean for one
    of the two groups. The particle is corrected for the specific slot that
    was substituted in.
    """
    if lang != "ko" or not slot:
        return text
    has_final = _ko_final_consonant(slot)

    def fix(particle, with_final, without_final):
        # The particle follows the slot. Locate the slot occurrence that is
        # immediately followed by the particle, so an earlier mention of the
        # same word elsewhere in the sentence is not mistaken for it.
        want = with_final if has_final else without_final
        search = 0
        while True:
            idx = text.find(slot, search)
            if idx == -1:
                return text
            pos = idx + len(slot)
            if text[pos:].startswith(particle):
                return text[:pos] + want + text[pos + len(particle):]
            search = idx + 1

    # Object / possessive particle 을 <-> 를
    text = fix("을", "을", "를")
    # Subject particle 이 <-> 가
    text = fix("이", "이", "가")
    text = fix("가", "이", "가")
    # Topic particle 은 <-> 는
    text = fix("은", "은", "는")
    text = fix("는", "은", "는")
    # Instrumental particle 로 <-> 으로
    text = fix("으로", "으로", "로")
    text = fix("로", "으로", "로")
    # A slot that already carries the particle ("열기" + "을") must not end
    # up with a doubled particle; collapse to the bare form.
    text = text.replace("이이", "이").replace("을을", "을")
    return text


def correct_determiner(lang, text, slot):
    """Fix the determiner immediately before *slot* to match its gender/number.

    The slot-aware form: it only touches the determiner that actually
    governs this slot, so one word's gender cannot leak into another's.
    """
    if lang not in ("es", "fr", "pt"):
        return text
    table = GENDER_TABLE.get(lang, {})
    info = table.get(slot) or table.get(slot.split(" ")[0])
    if not info:
        return text
    gender, number = info
    if lang == "es":
        fem = gender == "f"
        pairs = [("tu ", "tus " if number == "p" else "tu "),
                 ("mi ", "mis " if number == "p" else "mi "),
                 ("un ", ("una " if fem else "un ") if number == "s"
                  else ("unas " if fem else "unos ")),
                 ("el ", ("la " if fem else "el ") if number == "s"
                  else ("las " if fem else "los ")),
                 ("ese ", ("esa " if fem else "ese ") if number == "s"
                  else ("esas " if fem else "esos ")),
                 ("este ", ("esta " if fem else "este ") if number == "s"
                  else ("estas " if fem else "estos "))]
    elif lang == "fr":
        pairs = [("ton ", ("ta " if gender == "f" else "ton ") if number == "s"
                  else "tes "),
                 ("mon ", ("ma " if gender == "f" else "mon ") if number == "s"
                  else "mes "),
                 ("un ", ("une " if gender == "f" else "un ") if number == "s"
                  else "des ")]
    else:  # pt — possessives and preposition contractions before the slot
        m_s, f_s = ("seu ", "sua ") if number == "s" else ("seus ", "suas ")
        m_m, f_m = ("meu ", "minha ") if number == "s" else ("meus ", "minhas ")
        gm = gender == "m"
        pairs = [
            ("do seu ", ("do seu " if gm else "da sua ") if number == "s"
             else ("dos seus " if gm else "das suas ")),
            ("ao seu ", ("ao seu " if gm else "à sua ") if number == "s"
             else ("aos seus " if gm else "às suas ")),
            ("no seu ", ("no seu " if gm else "na sua ") if number == "s"
             else ("nos seus " if gm else "nas suas ")),
            ("do meu ", ("do meu " if gm else "da minha ") if number == "s"
             else ("dos meus " if gm else "das minhas ")),
            ("ao meu ", ("ao meu " if gm else "à minha ") if number == "s"
             else ("aos meus " if gm else "às minhas ")),
            ("no meu ", ("no meu " if gm else "na minha ") if number == "s"
             else ("nos meus " if gm else "nas minhas ")),
            ("seu ", m_s if gm else f_s),
            ("meu ", m_m if gm else f_m),
            ("um ", ("um " if gm else "uma ") if number == "s"
             else ("uns " if gm else "umas ")),
            ("o ", ("a " if not gm else "o ") if number == "s"
             else ("as " if not gm else "os ")),
            ("esse ", ("essa " if not gm else "esse ") if number == "s"
             else ("essas " if not gm else "esses ")),
            ("este ", ("esta " if not gm else "este ") if number == "s"
             else ("estas " if not gm else "estes ")),
        ]
    for src, dst in pairs:
        # Require a word boundary before the determiner so "estendendo meu"
        # cannot be mistaken for "do meu" (the trailing "do" of "estendendo").
        for needle, want in ((src + slot, dst + slot),
                             (src.capitalize() + slot, dst.capitalize() + slot)):
            idx = text.find(needle)
            while idx != -1:
                if idx == 0 or not text[idx - 1].isalpha():
                    return text[:idx] + want + text[idx + len(needle):]
                idx = text.find(needle, idx + 1)
    return text


def correct_text_determiners(lang, text):
    # The derived gender table covers every slot word, so it replaces the
    # hand-maintained NOUN_GENDER list that used to sit beside it.
    lex = {w: (c[0], c[1]) for w, c in GENDER_TABLE.get(lang, {}).items()}
    if not lex:
        return text
    if lang == "es":
        det_map = {"tu": ("tu", "tus"), "mi": ("mi", "mis"),
                   "un": ("un", "una", "unos", "unas")}
    elif lang == "fr":
        det_map = {"ton": ("ton", "ta", "tes"),
                   "mon": ("mon", "ma", "mes"),
                   "un": ("un", "une", "des")}
    elif lang == "pt":
        det_map = {"seu": ("seu", "sua", "seus", "suas"),
                   "um": ("um", "uma", "uns", "umas"),
                   "meu": ("meu", "minha", "meus", "minhas")}
    else:
        return text
    for noun, code in lex.items():
        gender, number = code[0], code[1]
        for det, forms in det_map.items():
            src = det + " " + noun
            if src not in text:
                continue
            if lang == "es":
                if det in ("tu", "mi"):
                    dst = forms[1] if number == "p" else forms[0]
                else:
                    dst = (forms[2] if gender == "m" else forms[3]) if number == "p" \
                          else (forms[0] if gender == "m" else forms[1])
            elif lang == "fr":
                if det in ("ton", "mon"):
                    dst = forms[2] if number == "p" else (
                        forms[1] if gender == "f" else forms[0])
                else:
                    dst = forms[2] if number == "p" else (
                        forms[1] if gender == "f" else forms[0])
            else:  # pt
                if det == "seu":
                    dst = forms[2] if number == "p" else forms[0]
                    if number == "p" and gender == "f":
                        dst = forms[3]
                    elif number == "s" and gender == "f":
                        dst = forms[1]
                elif det == "um":
                    dst = forms[2] if number == "p" else forms[0]
                    if number == "p" and gender == "f":
                        dst = forms[3]
                    elif number == "s" and gender == "f":
                        dst = forms[1]
                else:  # meu
                    dst = forms[0]
                    if number == "p":
                        dst = forms[2] if gender == "m" else forms[3]
                    elif gender == "f":
                        dst = forms[1]
            text = text.replace(src, dst + " " + noun)
    return text


# The slot banks are canonical across languages and no word is reused
# inside one language, so no renaming pass is needed.
REPLACEMENTS = {}

def _normalize_banks():
    """Apply REPLACEMENTS in place so each language's banks are disjoint."""
    for lang, banks in REPLACEMENTS.items():
        for bank, mapping in banks.items():
            slots = BANKS4[lang][bank]
            BANKS4[lang][bank] = [mapping.get(s, s) for s in slots]


# ---------------------------------------------------------------- English --
BANKS4["en"] = {
    "body_you": ["neck", "wrist", "shoulder", "jaw", "collarbone", "ear", "cheek",
                 "temple", "hand", "throat", "knee", "ankle"],
    "body_me": [
        "hands", "mouth", "chest", "arms", "nape", "shoulders",
        "fingers", "lips", "waist", "back", "hair", "thighs"],
    "touch": ["kiss", "touch", "bite", "caress", "embrace", "whisper", "gaze",
              "brush", "stroke", "press", "lingering touch", "hold"],
    "feeling": ["shiver", "blush", "sigh", "heat", "breath", "pulse", "wanting",
                "hush", "tremble", "flush", "gasp", "ache"],
    "word": ["secret", "wish", "confession", "fantasy", "promise", "fear",
             "desire", "memory", "truth", "longing", "question", "answer"],
    "clothing": ["button", "collar", "zipper", "belt", "cuff", "ribbon", "lace",
                 "strap", "tie", "hairpin", "scarf", "clasp"],
    "crave": [
        "contact", "quiet laugh", "voice", "eyes", "skin", "hand in mine",
        "warm palm", "eye contact", "warm shoulder", "kiss on the lips",
        "weight", "warmth"],
}

CYCLES4["en"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Which part of you do you want me to explore first: your {X}?",
         "If I could focus on just one thing, would it be your {X}?",
         "Tell me why your {X} draws me in."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Do you still think about my {X}?",
         "After tonight, what will stay with you the longest: your {X}?",
         "What did you feel the first time I noticed your {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Would you let me get closer to your {X}?",
         "Is your {X} something I should ask about first?",
         "If I told you how much your {X} gets to me, what would you say?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "What is it about your {X} that I keep coming back to?",
         "Do you want me to pay more attention to your {X}?",
         "When I bring up your {X}, what do you feel?"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Let me touch your {X}, slowly, and tell me when to stop.",
         "Trace your {X} yourself while I watch.",
         "Place my hand on your {X} and hold it there."]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Show me your {X} and describe what you feel.",
         "Say the word for your {X} out loud.",
         "Write your {X} on my skin with your fingertip."]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Which do you want more right now: your {X} or my hands?",
         "Compare your {X} to what you felt last time.",
         "Rank your {X} from 'maybe' to 'keep going'."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Tell me the story behind your {X}.",
         "What would it mean if I knew your {X} better?",
         "Can we talk about your {X} honestly, right now?"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Where would you like us to go with your {X}?",
         "If tonight had a sequel, what happens with your {X}?",
         "What do you hope I remember about your {X}?"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "What secret do you keep in your {X}?",
         "Is there a part of your {X} you've never shown anyone?",
         "Whisper what your {X} really means to you."]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Tease me with your {X} for a few seconds, then stop.",
         "Let me almost touch your {X}. Just almost.",
         "Use your {X} to make me wait."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Would you rather I be gentle with your {X}, or a little bolder?",
         "When I get intense with your {X}, do you lean in?",
         "How much of your {X} can you give me tonight?"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "What would help you trust me with your {X}?",
         "If I slow down the way I move closer to your {X}, would you feel me keeping pace with you?",
         "Tell me one thing about your {X} that you feel safe sharing."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Mirror the way I touch your {X} back to me.",
         "Show me your {X} the way I see it.",
         "Describe your {X} in three soft words."]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "What name would you give your {X}?",
         "When your {X} makes me want more, what do you say?",
         "When you're honest about your {X}, what changes in you?"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Do you feel closer when I notice your {X}?",
         "With your {X} so close to me, does this moment start to feel like it is only ours?",
         "If this were our last night, what about your {X} would you miss?"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Take your {X} slowly — I'll follow.",
         "Speed up with your {X} only if you want to.",
         "Pause at your {X}, then start again when you're ready."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "In your fantasy, what do I do with your {X}?",
         "Is your {X} the thing you never say out loud?",
         "Give me one fantasy about your {X}."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "How can I respond to your {X}?",
         "What would you like me to do when I feel your {X} right now?",
         "When you think about your {X}, what makes you feel safe with me?"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Focus only on your {X} for the next minute.",
         "While I look at your {X}, would you stay close?",
         "Let this moment be about your {X} and nothing else."]],
]

# ------------------------------------------------------- Simplified Chinese --
BANKS4["zh"] = {
    "body_you": ["脖颈", "手腕", "肩膀", "下颌", "锁骨", "耳朵", "脸颊",
                 "鬓角", "手背", "喉咙", "膝盖", "脚踝"],
    "body_me": [
        "手", "嘴唇", "胸口", "手臂", "后颈", "肩头", "指尖", "唇线", "腰", "后背", "发梢",
        "腿"],
    "touch": ["亲吻", "抚摸", "轻咬", "抚触", "拥抱", "耳语", "凝视",
              "轻蹭", "轻抚", "轻按", "停留的触碰", "紧握"],
    "feeling": ["战栗", "脸红", "叹息", "燥热", "呼吸", "心跳", "渴望",
                "静默", "颤抖", "潮热", "喘息", "酸软"],
    "word": ["秘密", "心愿", "告白", "幻想", "承诺", "顾虑",
             "欲望", "回忆", "真心", "想念", "疑问", "回答"],
    "clothing": ["纽扣", "衣领", "拉链", "腰带", "袖口", "丝带", "蕾丝",
                 "肩带", "领结", "发夹", "围巾", "搭扣"],
    "crave": [
        "肩窝", "手心", "声音", "双眼", "皮肤", "轻喘", "额角", "目光", "鼻尖", "唇上的吻",
        "重量", "体温"],
}

CYCLES4["zh"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你最想让我先探索哪里：你的{X}？",
         "如果只能专注一处，会是你的{X}吗？",
         "告诉我，为什么你的{X}这么吸引我？"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你还会想起我的{X}吗？",
         "今晚过后，什么会在你心里停留最久：你的{X}？",
         "我第一次注意到你的{X}时，你是什么感觉？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你愿意让我再靠近你的{X}一点吗？",
         "你的{X}，是不是应该先问过你？",
         "如果我告诉你，我有多在意你的{X}，你会怎么说？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你的{X}到底哪里让我总想回来？",
         "你希望我更在意你的{X}吗？",
         "当我提起你的{X}，你是什么感觉？"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "让我慢慢碰你的{X}，你想停就告诉我。",
         "你自己描一遍你的{X}，我在旁边看着。",
         "把我的手放在你的{X}上，别拿开。"]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "给我看看你的{X}，说说你的感觉。",
         "把『你的{X}』这个词说出口。",
         "用指尖把你的{X}写在我皮肤上。"]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "此刻你更想要哪个：你的{X}，还是我的手？",
         "把你的{X}和上次的感觉比一比。",
         "给你的{X}打个分，从『也许』到『继续』。"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "跟我讲讲，你的{X}背后有什么故事？",
         "如果我更懂你的{X}，那意味着什么？",
         "现在，我们能坦诚聊聊你的{X}吗？"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你想用你的{X}，把我们带到哪里？",
         "如果今晚还有续集，你的{X}会怎样？",
         "你希望我记住你{X}的哪一点？"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你把哪个秘密藏在{X}里？",
         "你的{X}有没有哪一面从没给别人看过？",
         "悄悄告诉我，你的{X}对你意味着什么？"]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "用你的{X}逗我几秒，然后停下。",
         "让我快要碰到你的{X}——就差一点。",
         "用你的{X}让我等一等。"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你更想要我对你的{X}轻柔一点，还是大胆一点？",
         "当我对你的{X}再大胆些，你会凑近吗？",
         "今晚，你能把多少{X}交给我？"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "怎样你才放心把{X}交给我？",
         "如果我放慢靠近你{X}的节奏，你会不会更容易放松下来？",
         "告诉我一件关于你的{X}的事——是你觉得安心能说出口的那种。"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "学我碰你{X}的样子，再碰回我。",
         "用我眼里的样子，给我看你的{X}。",
         "用三个温柔的词形容你的{X}。"]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你会给自己的{X}起什么名字？",
         "当你的{X}让我想要更多时，你会怎么说？",
         "当你坦诚面对自己的{X}，你会有什么变化？"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "我注意到你的{X}时，你会更靠近我吗？",
         "当你的{X}离我这么近，你会不会也觉得此刻只属于我们？",
         "如果这是最后一夜，你的{X}，你会想念哪一点？"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "慢慢来，从你的{X}开始——我跟着你。",
         "只有你想加快，才加快你的{X}。",
         "在你的{X}处停一下，准备好了再继续。"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "在你的幻想里，我会拿你的{X}怎么办？",
         "你的{X}，是不是那件你从没说出口的事？",
         "给我一个关于你{X}的幻想。"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "我该怎么回应你的{X}？",
         "此刻，感觉到你的{X}时，你希望我做什么？",
         "当你想到你的{X}时，会不会觉得在我面前是安全的？"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "接下来一分钟，只想着你的{X}。",
         "我看着你的{X}时，你会愿意靠近一点吗？",
         "让这一刻，只关于你的{X}。"]],
]

# ------------------------------------------------------- Traditional Chinese --
BANKS4["zh_tw"] = {
    "body_you": ["脖頸", "手腕", "肩膀", "下顎", "鎖骨", "耳朵", "臉頰",
                 "鬢角", "手背", "喉嚨", "膝蓋", "腳踝"],
    "body_me": [
        "手", "嘴唇", "胸口", "手臂", "後頸", "肩頭", "指尖", "唇線", "腰", "後背", "髮梢",
        "腿"],
    "touch": ["親吻", "撫摸", "輕咬", "撫觸", "擁抱", "耳語", "凝視",
              "輕蹭", "輕撫", "輕按", "停留的觸碰", "緊握"],
    "feeling": ["戰慄", "臉紅", "嘆息", "燥熱", "呼吸", "心跳", "渴望",
                "靜默", "顫抖", "潮熱", "喘息", "酸軟"],
    "word": ["秘密", "心願", "告白", "幻想", "承諾", "顧慮",
             "欲望", "回憶", "真心", "想念", "疑問", "回答"],
    "clothing": ["鈕扣", "衣領", "拉鍊", "腰帶", "袖口", "絲帶", "蕾絲",
                 "肩帶", "領結", "髮夾", "圍巾", "扣環"],
    "crave": [
        "肩窩", "手心", "聲音", "雙眼", "皮膚", "輕喘", "額角", "目光", "鼻尖", "唇上的吻",
        "重量", "體溫"],
}

CYCLES4["zh_tw"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你最想讓我先探索哪裡：你的{X}？",
         "如果只能專注一處，會是你的{X}嗎？",
         "告訴我，為什麼你的{X}這麼吸引我？"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你還會想起我的{X}嗎？",
         "今晚過後，什麼會在你心裡停留最久：你的{X}？",
         "我第一次注意到你的{X}時，你是什麼感覺？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你願意讓我再靠近你的{X}一點嗎？",
         "你的{X}，是不是應該先問過你？",
         "如果我告訴你，我有多在意你的{X}，你會怎麼說？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你的{X}到底哪裡讓我總想回來？",
         "你希望我更在意你的{X}嗎？",
         "當我提起你的{X}，你是什麼感覺？"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "讓我慢慢碰你的{X}，你想停就告訴我。",
         "你自己描一遍你的{X}，我在旁邊看著。",
         "把我的手放在你的{X}上，別拿開。"]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "給我看看你的{X}，說說你的感覺。",
         "把『你的{X}』這個詞說出口。",
         "用指尖把你的{X}寫在我皮膚上。"]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "此刻你更想要哪個：你的{X}，還是我的手？",
         "把你的{X}和上次的感覺比一比。",
         "給你的{X}打個分，從『也許』到『繼續』。"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "跟我講講，你的{X}背後有什麼故事？",
         "如果我更懂你的{X}，那意味著什麼？",
         "現在，我們能坦誠聊聊你的{X}嗎？"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你想用你的{X}，把我們帶去哪裡？",
         "如果今晚還有續集，你的{X}會怎樣？",
         "你希望我記住你{X}的哪一點？"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你把哪個秘密藏在{X}裡？",
         "你的{X}有沒有一面從沒給別人看過？",
         "悄悄告訴我，你的{X}對你意味著什麼？"]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "用你的{X}逗我幾秒，然後停下。",
         "讓我快要碰到你的{X}——就差一點。",
         "用你的{X}讓我等一等。"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你更想要我對你的{X}輕柔一點，還是大膽一點？",
         "當我對你的{X}更大膽些，你會湊近嗎？",
         "今晚，你能把多少{X}交給我？"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "怎樣你才放心把{X}交給我？",
         "如果我放慢靠近你{X}的節奏，你會不會更容易放鬆下來？",
         "告訴我一件關於你的{X}的事——是你覺得安心能說出口的那種。"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "學我碰你{X}的樣子，再碰回我。",
         "用我眼裡的樣子，給你看你的{X}。",
         "用三個溫柔的詞形容你的{X}。"]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "你會給自己的{X}起什麼名字？",
         "當你的{X}讓我想要更多時，你會怎麼說？",
         "當你坦誠面對自己的{X}，你會有什麼變化？"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "我注意到你的{X}時，你會更靠近我嗎？",
         "當你的{X}離我這麼近，你會不會也覺得此刻只屬於我們？",
         "如果這是最後一夜，你的{X}，你會想念哪一點？"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "慢慢來，從你的{X}開始——我跟著你。",
         "只有你想加快，才加快你的{X}。",
         "在你的{X}處停一下，準備好了再繼續。"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "在你的幻想裡，我會拿你的{X}怎麼辦？",
         "你的{X}，是不是那件你從沒說出口的事？",
         "給我一個關於你{X}的幻想。"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "我該怎麼回應你的{X}？",
         "此刻，感覺到你的{X}時，你希望我做什麼？",
         "當你想到你的{X}時，會不會覺得在我面前是安全的？"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "接下來一分鐘，只想著你的{X}。",
         "我看著你的{X}時，你會願意靠近一點嗎？",
         "讓這一刻，只關於你的{X}。"]],
]

# ---------------------------------------------------------------- Japanese --
BANKS4["ja"] = {
    "body_you": ["首", "手首", "肩", "顎", "鎖骨", "耳", "頬",
                 "こめかみ", "手の甲", "喉", "膝", "足首"],
    "body_me": [
        "手", "口元", "胸", "腕", "首筋", "肩甲骨", "指先", "くちびる", "腰", "背中", "髪の毛",
        "脚"],
    "touch": ["キス", "触れ方", "軽い噛み", "愛撫", "抱擁", "ささやき", "まなざし",
              "かすめ方", "なぞり方", "押し方", "長く触れること", "握り方"],
    "feeling": ["震え", "赤面", "ため息", "熱", "息", "鼓動", "渇望",
                "静けさ", "身震い", "ほてり", "喘ぎ", "だるさ"],
    "word": ["秘密", "願い", "告白", "幻想", "約束", "ためらい",
             "欲望", "記憶", "本音", "恋しさ", "問い", "答え"],
    "clothing": ["ボタン", "襟", "ファスナー", "ベルト", "カフス", "リボン", "レース",
                 "ストラップ", "ネクタイ", "ヘアピン", "スカーフ", "留め金"],
    "crave": [
        "触れ合い", "吐息", "声", "目", "肌", "息づかい", "手のぬくもり", "視線", "優しさ",
        "唇のキス", "重み", "体温"],
}

CYCLES4["ja"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "僕がまずどこを探るのがいい？あなたの{X}から？",
         "一箇所だけ集中するとしたら、あなたの{X}？",
         "なぜあなたの{X}に惹かれるのか、教えて。"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "今も僕の{X}のことを思い出す？",
         "今夜のあと、何が最も心に残る？——あなたの{X}？",
         "僕が初めてあなたの{X}に気づいたとき、どう感じた？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}にもっと近づいていい？",
         "あなたの{X}は、先に聞いてからがいい？",
         "僕があなたの{X}にこれほど惹かれているって言ったら、何て返す？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}のどこに、僕は何度も引き返すの？",
         "僕にもっとあなたの{X}に気づいてほしい？",
         "僕があなたの{X}のことを話すと、どんな気持ち？"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "ゆっくりあなたの{X}に触れさせて。止めたいときは言って。",
         "あなたの{X}を自分でなぞって。僕は見てるだけ。",
         "僕の手をあなたの{X}に置いて、そのままにして。"]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}を見せて、感じたことを話して。",
         "あなたの{X}という言葉を、声に出して。",
         "指先で、あなたの{X}を僕の肌に書いて。"]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "今欲しいのはどっち？あなたの{X}？それとも僕の手？",
         "あなたの{X}を、前回の感覚と比べてみて。",
         "あなたの{X}に『たぶん』から『続けて』まで点をつけて。"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}にまつわる話を聞かせて。",
         "僕があなたの{X}をもっと知ったら、どういう意味になる？",
         "今、あなたの{X}のことを正直に話せる？"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}を持って、どこへ連れて行きたい？",
         "今夜に続きがあるなら、あなたの{X}はどうなる？",
         "あなたの{X}のどこを覚えていてほしい？"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "どんな秘密を{X}の中にしまってる？",
         "あなたの{X}に、誰にも見せたことのない面はある？",
         "あなたの{X}が本当に意味することを、ささやいて。"]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}で少しの間僕をからかって、それから止めて。",
         "僕があなたの{X}に触れそうで、触れない。そのまま。",
         "あなたの{X}で僕を待たせて。"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}には、優しくした方がいい？もう少し大胆に？",
         "あなたの{X}に踏み込むと、寄り添ってくる？",
         "今夜、あなたの{X}をどれだけ僕に預けられる？"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "どうしたらあなたの{X}を預けてもらえる？",
         "あなたの{X}に近づくペースを僕がゆっくり落としたら、伝わると思う？",
         "あなたの{X}について、安心して話せることを一つ教えて。"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "僕があなたの{X}を触るように、あなたも僕を触って。",
         "僕の目に映るように、あなたの{X}を見せて。",
         "あなたの{X}を三つのやさしい言葉で表して。"]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}に、どんな名前をつける？",
         "あなたの{X}を感じて、もっと近づきたくなったとき、何て言う？",
         "自分の{X}について正直に言うと、何が変わる？"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "僕があなたの{X}に気づくと、もっと近づく？",
         "あなたの{X}がこんなに近くにあると、この時間も二人だけのものに感じられる？",
         "もしこれが最後の夜なら、あなたの{X}の何を恋しく思う？"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "ゆっくりでいい。あなたの{X}から——僕はついていく。",
         "あなたが望むときだけ、あなたの{X}を速めて。",
         "あなたの{X}で一度止まって、準備ができたらまた始めて。"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの妄想の中で、僕はあなたの{X}をどうする？",
         "あなたの{X}は、口にすることのないこと？",
         "あなたの{X}について、一つ妄想を聞かせて。"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "あなたの{X}に、どう応えればいい？",
         "今、あなたの{X}を感じたとき、僕に何をしてほしい？",
         "あなたの{X}を思うと、僕の前で安心できるのはどんなとき？"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "次の一分、あなたの{X}だけを考えて。",
         "僕があなたの{X}を見ている間、そばにいてくれる？",
         "この瞬間は、あなたの{X}のことだけにしよう。"]],
]

# ------------------------------------------------------------------ Korean --
# Slots are bare nouns; Korean templates carry the particle so agreement is
# controlled by the frame, not the slot.
BANKS4["ko"] = {
    "body_you": ["목", "손목", "어깨", "턱", "쇄골", "귓불", "볼",
                 "관자놀이", "손등", "목구멍", "무릎", "발목"],
    "body_me": [
        "손", "입", "가슴", "팔", "목덜미", "어깨뼈", "손끝", "입술", "허리", "등", "머리카락",
        "다리"],
    "touch": ["키스", "손길", "가벼운 입맞춤", "쓰다듬기", "포옹", "속삭임", "시선",
              "스침", "천천히 쓸어내리는 손길", "누르기", "오래 머무는 손길",
              "움켜쥐기"],
    "feeling": ["전율", "홍조", "한숨", "열기", "숨결", "맥박", "갈망",
                "고요", "떨림", "화끈거림", "헐떡임", "무력함"],
    "word": ["비밀", "소원", "고백", "환상", "약속", "망설임",
             "욕망", "기억", "진심", "그리움", "질문", "대답"],
    "clothing": ["단추", "칼라", "지퍼", "벨트", "소매", "리본", "레이스",
                 "끈", "넥타이", "헤어핀", "스카프", "고리"],
    "crave": [
        "접촉", "미소", "목소리", "눈", "피부", "숨", "어루만짐", "눈빛", "다정함",
        "입술 위의 키스", "무게", "체온"],
}

CYCLES4["ko"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "내가 먼저 어디를 탐색하길 원해? 네 {X}부터?",
         "한 군데만 집중한다면, 네 {X}일까?",
         "왜 네 {X}에 자꾸 끌리는지 말해줘."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "아직도 내 {X}을 떠올려?",
         "오늘 밤 지나면, 무엇이 가장 오래 남을 것 같아? 네 {X}?",
         "내가 처음 네 {X}을 알아챘을 때 어떤 기분이었어?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}에 더 가까이 가도 될까?",
         "네 {X}은 먼저 물어보고 나서야 하지 않을까?",
         "내가 네 {X}에 이렇게 끌린다고 말하면, 뭐라고 해?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X} 중 어디에 자꾸 돌아오게 되는 거야?",
         "내가 네 {X}에 더 신경을 써줬으면 해?",
         "내가 네 {X}을 꺼내서 말하면, 어떤 기분이 들어?"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "천천히 네 {X}을 만지게 해줘. 멈추고 싶으면 말해.",
         "네 {X}을 네가 직접 그려줘. 나는 지켜볼게.",
         "내 손을 네 {X}에 올려놓고 그대로 있어줘."]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}을 보여주고 네가 느낀 걸 말해줘.",
         "네 {X}이라는 말을 소리 내어 말해줘.",
         "손끝으로 네 {X}을 내 피부에 써줘."]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "지금 더 원하는 게 뭐야? 네 {X}이냐 내 손이냐?",
         "네 {X}을 지난번 느낌과 비교해봐.",
         "네 {X}에 '아마'부터 '계속'까지 점수를 매겨줘."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}에 얽힌 이야기를 들려줘.",
         "내가 네 {X}을 더 알게 되면 무슨 의미일까?",
         "지금 네 {X}에 대해 솔직히 이야기할 수 있어?"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}을 데리고 어디로 가고 싶어?",
         "오늘 밤에 이어지는 이야기가 있다면, 네 {X}은 어떻게 돼?",
         "네 {X}의 어떤 점을 기억했으면 해?"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "어떤 비밀을 {X} 안에 숨겨두었어?",
         "네 {X}에 누구에게도 보여주지 않은 면이 있어?",
         "네 {X}이 진짜로 무슨 뜻인지 속삭여줘."]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}으로 잠깐 나를 애태우고, 그다음 멈춰.",
         "내가 네 {X}에 닿을 듯 말 듯 하게 해줘. 아슬아슬하게.",
         "네 {X}으로 나를 기다리게 해줘."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}에는 부드럽게 해줬으면 해, 아니면 조금 더 대담하게?",
         "내가 네 {X}에 더 깊이 가면, 다가와?",
         "오늘 밤 네 {X}을 얼마나 내게 맡길 수 있어?"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "어떻게 하면 네 {X}을 나에게 맡겨줄래?",
         "내가 네 {X}에 다가가는 속도를 천천히 늦추면, 그걸 느낄 수 있을까?",
         "네 {X}에 대해 안심하고 말할 수 있는 걸 하나 알려줘."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "내가 네 {X}을 만지는 방식을 그대로 나에게 되돌려줘.",
         "내 눈에 보이는 대로 네 {X}을 보여줘.",
         "네 {X}을 세 개의 부드러운 말로 표현해줘."]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}에 어떤 이름을 붙여줄래?",
         "네 {X}에 반응하면서 더 가까워지고 싶어질 때, 뭐라고 해?",
         "네 {X}에 대해 솔직히 말하면, 뭐가 달라져?"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "내가 네 {X}을 알아차리면 더 가까워져?",
         "네 {X}가 이렇게 가까이 있으면, 이 순간도 우리만의 것으로 느껴질까?",
         "이게 마지막 밤이라면, 네 {X}의 무엇이 그리울까?"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "천천히 가도 돼. 네 {X}에서 시작할게——나는 따라갈게.",
         "네가 원할 때만 네 {X}의 속도를 높여.",
         "네 {X}에서 한 번 멈추고, 준비되면 다시 시작해."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 상상 속에서 나는 네 {X}을 어떻게 할까?",
         "네 {X}은 아직 입 밖에 내지 않은 거지?",
         "네 {X}에 관한 상상 하나를 들려줘."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "네 {X}에 어떻게 반응해줄까?",
         "지금 네 {X}에 대해, 내가 뭘 해주길 바라?",
         "네 {X}을 떠올리면 내 앞에서 편안해지는 건 언제야?"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "다음 일 분 동안 네 {X}만 생각해.",
         "내가 네 {X}을 보고 있는 동안, 가까이 있어 줄래?",
         "이 순간은, 네 {X}에 대해서만 하자."]],
]

# ----------------------------------------------------------------- Spanish --
# Masculine nouns only, so frames like "tu {X}" / "un {X}" stay consistent.
BANKS4["es"] = {
    "body_you": [
        "cuello", "muñeca", "hombro", "mandíbula", "clavícula", "oreja",
        "mejilla", "sien", "mano", "garganta", "rodilla", "tobillo"],
    "body_me": [
        "manos", "boca", "pecho", "brazos", "nuca", "hombros", "dedos",
        "labios", "cintura", "espalda", "cabello", "muslos"],
    "touch": [
        "beso", "toque", "mordisco", "caricia", "abrazo", "susurro",
        "mirada", "roce", "caricia suave", "presión", "caricia prolongada",
        "agarre"],
    "feeling": [
        "escalofrío", "rubor", "suspiro", "calor", "aliento", "latido",
        "ansia", "silencio", "temblor", "sonrojo", "jadeo", "dolor"],
    "word": [
        "secreto", "ilusión", "confesión", "fantasía",
        "promesa", "temor", "deseo", "recuerdo", "verdad", "añoranza",
        "pregunta", "respuesta"],
    "clothing": [
        "botón", "cuello de camisa", "cremallera", "cinturón",
        "puño de manga", "cinta", "encaje", "tirante", "corbata",
        "horquilla", "pañuelo", "broche"],
    "crave": [
        "roce suave", "contacto tibio", "voz", "ojos", "piel", "beso en la mejilla",
        "abrazo lento", "mirada fija", "abrazo suave", "beso en los labios",
        "peso", "calidez"],
}

CYCLES4["es"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Dónde quieres que explore primero: tu {X}?",
         "Si solo pudiera centrarme en uno, ¿sería tu {X}?",
         "Dime por qué tu {X} me atrae tanto."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Sigue gustándote mi {X}?",
         "Después de esta noche, ¿qué se quedará contigo más tiempo: tu {X}?",
         "¿Qué sentiste la primera vez que noté tu {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Puedo acercarme más a tu {X}?",
         "¿Tu {X} es algo que conviene preguntar antes?",
         "Si te digo cuánto me atrae tu {X}, ¿qué respondes?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Qué tiene tu {X} que me hace volver?",
         "¿Quieres que me fije más en tu {X}?",
         "Cuando menciono tu {X}, ¿qué sientes?"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Déjame tocar tu {X} despacio y dime cuándo parar.",
         "Recorre tu {X} tú mismo mientras miro.",
         "Pon mi mano sobre tu {X} y déjala ahí."]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Muéstrame tu {X} y describe lo que sientes.",
         "Di en voz alta la palabra para tu {X}.",
         "Escribe tu {X} en mi piel con la yema del dedo."]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Qué quieres más ahora: tu {X} o mis manos?",
         "Compara tu {X} con lo que sentiste la última vez.",
         "Puntúa tu {X} de 'quizá' a 'sigue'."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Cuéntame la historia detrás de tu {X}.",
         "¿Qué significaría que conociera mejor tu {X}?",
         "¿Podemos hablar de tu {X} con sinceridad, ahora?"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Adónde te gustaría que llegáramos con tu {X}?",
         "Si esta noche tuviera continuación, ¿qué pasaría con tu {X}?",
         "¿Qué quieres que recuerde de tu {X}?"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Qué secreto guardas en tu {X}?",
         "¿Hay una parte de tu {X} que nunca has mostrado?",
         "Susúrrame lo que tu {X} significa de verdad para ti."]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Burla tu {X} unos segundos y luego para.",
         "Déjame casi tocar tu {X}. Casi.",
         "Usa tu {X} para hacerme esperar."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Prefieres que sea suave con tu {X}, o un poco más atrevido?",
         "Cuando me atrevo más con tu {X}, ¿te acercas?",
         "¿Cuánto de tu {X} puedes darme esta noche?"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Qué te ayudaría a confiarme tu {X}?",
         "Si me acerco a tu {X} más despacio, ¿notarás que voy a tu ritmo?",
         "Cuéntame algo sobre tu {X} que te resulte seguro decir."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Imita cómo toco tu {X} y devuélvemelo.",
         "Muéstrame tu {X} como yo lo veo.",
         "Describe tu {X} con tres palabras suaves."]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Qué nombre le pondrías a tu {X}?",
         "Cuando tu {X} me hace querer más, ¿qué dices?",
         "Cuando eres sincero con tu {X}, ¿qué cambia en ti?"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Te sientes más cerca cuando noto tu {X}?",
         "Con tu {X} tan cerca, ¿sientes que este momento empieza a ser solo nuestro?",
         "Si esta fuera la última noche, ¿qué de tu {X} echarías de menos?"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Despacio, empieza por tu {X}; yo te sigo.",
         "Acelera tu {X} solo si quieres.",
         "Para un momento en tu {X} y sigue cuando estés listo."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "En tu fantasía, ¿qué hago con tu {X}?",
         "¿Es tu {X} eso que nunca dices en voz alta?",
         "Regálame una fantasía sobre tu {X}."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "¿Cómo puedo responder a tu {X}?",
         "¿Qué quieres que haga yo cuando sienta tu {X} ahora?",
         "Cuando piensas en tu {X}, ¿qué te hace sentir más a gusto conmigo?"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Concéntrate solo en tu {X} durante un minuto.",
         "Mientras miro tu {X}, ¿te quedarías cerca?",
         "Que este momento sea solo sobre tu {X}."]],
]

# ------------------------------------------------------------------ French --
# Masculine nouns only, so "ton {X}" / "un {X}" agree without ambiguity.
BANKS4["fr"] = {
    "body_you": [
        "cou", "poignet de main", "épaule", "mâchoire", "clavicule",
        "oreille", "joue", "tempe", "main", "gorge", "genou", "cheville"],
    "body_me": [
        "mains", "bouche", "poitrine", "bras", "nuque", "épaules",
        "doigts", "lèvres", "taille", "dos", "cheveux", "genoux"],
    "touch": [
        "baiser", "contact", "morsure", "caresse", "étreinte", "murmure",
        "coup d'œil", "effleurement", "trace", "pression",
        "caresse lente", "prise"],
    "feeling": [
        "frisson", "rougeur", "soupir", "bouffée de chaleur", "souffle", "pouls",
        "envie", "silence", "tremblement", "vertige", "gémissement",
        "courbature"],
    "word": [
        "secret", "vœu", "aveu", "rêve", "serment", "crainte", "désir",
        "souvenir", "vérité", "nostalgie", "question", "réponse"],
    "clothing": [
        "bouton", "col", "fermeture éclair", "ceinture", "poignet",
        "ruban", "dentelle", "bretelle", "cravate", "barrette", "foulard",
        "attache"],
    "crave": [
        "rapprochement", "présence", "voix", "regard", "peau",
        "proximité", "abandon", "regard", "tendresse",
        "baiser sur les lèvres", "poids", "chaleur de ta peau"],
}

CYCLES4["fr"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Où veux-tu que j'explore d'abord : ton {X} ?",
         "Si je ne devais me concentrer que sur un endroit, ce serait ton {X} ?",
         "Dis-moi pourquoi ton {X} m'attire autant."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Penses-tu encore à mon {X} ?",
         "Après cette nuit, qu'est-ce qui restera avec toi le plus longtemps : ton {X} ?",
         "Qu'as-tu ressenti la première fois que j'ai remarqué ton {X} ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Puis-je me rapprocher de ton {X} ?",
         "Ton {X}, faut-il demander avant ?",
         "Si je te dis à quel point je veux ton {X}, tu réponds quoi ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Qu'a ton {X} qui me ramène toujours ?",
         "Veux-tu que je désire davantage ton {X} ?",
         "Quand j'évoque ton {X}, que ressens-tu ?"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Laisse-moi toucher ton {X} doucement et dis-moi quand arrêter.",
         "Parcours ton {X} toi-même pendant que je regarde.",
         "Pose ma main sur ton {X} et laisse-la là."]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Montre-moi ton {X} et décris ce que tu ressens.",
         "Dis à voix haute le mot pour ton {X}.",
         "Écris ton {X} sur ma peau avec le bout du doigt."]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Que veux-tu le plus maintenant : ton {X} ou mes mains ?",
         "Compare ton {X} à ce que tu as ressenti la dernière fois.",
         "Note ton {X} de 'peut-être' à 'continue'."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Raconte-moi l'histoire derrière ton {X}.",
         "Que signifierait que je connaisse mieux ton {X} ?",
         "Peut-on parler de ton {X} sincèrement, maintenant ?"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Où aimerais-tu nous emmener avec ton {X} ?",
         "Si cette nuit avait une suite, que deviendrait ton {X} ?",
         "Que veux-tu que je me souvienne de ton {X} ?"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Quel secret gardes-tu dans ton {X} ?",
         "Y a-t-il une partie de ton {X} que tu n'as jamais montrée ?",
         "Chuchote ce que ton {X} signifie vraiment pour toi."]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Taquine ton {X} quelques secondes, puis arrête.",
         "Laisse-moi presque toucher ton {X}. Presque.",
         "Utilise ton {X} pour me faire attendre."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Tu préfères que je sois doux avec ton {X}, ou un peu plus audacieux ?",
         "Quand je vais plus loin avec ton {X}, te rapproches-tu ?",
         "Combien de ton {X} peux-tu me donner ce soir ?"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Qu'est-ce qui t'aiderait à me confier ton {X} ?",
         "Si je ralentis le rythme en m'approchant de ton {X}, le sentiras-tu ?",
         "Dis-moi une chose sur ton {X} que tu te sentes libre de dire."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Imite la façon dont je touche ton {X} et rends-la-moi.",
         "Montre-moi ton {X} comme je le vois.",
         "Décris ton {X} avec trois mots doux."]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Quel nom donnerais-tu à ton {X} ?",
         "Quand ton {X} t'en demande plus, tu dis quoi ?",
         "Quand tu es sincère sur ton {X}, qu'est-ce qui change en toi ?"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Te sens-tu plus proche quand je remarque ton {X} ?",
         "Quand ton {X} est si proche de moi, ce moment ne devient-il que le nôtre ?",
         "Si c'était la dernière nuit, que regretterais-tu de ton {X} ?"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Doucement, commence par ton {X} ; je te suis.",
         "Accélère ton {X} seulement si tu veux.",
         "Marque une pause sur ton {X}, puis reprends quand tu es prêt."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Dans ton fantasme, que fais-je de ton {X} ?",
         "Ton {X}, est-ce ce que tu ne dis jamais ?",
         "Offre-moi un fantasme sur ton {X}."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Comment puis-je prendre soin de ton {X} ?",
         "De quoi ton {X} a-t-il besoin de moi maintenant ?",
         "Dis-moi quand ton {X} se sent en sécurité avec moi."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Concentre-toi seulement sur ton {X} pendant une minute.",
         "Pendant que je regarde ton {X}, tu resterais près de moi ?",
         "Que ce moment ne soit qu'à propos de ton {X}."]],
]

# ------------------------------------------------------------ Brazilian Portuguese --
# Romance determiner correction uses the slot's recorded gender and number.
BANKS4["pt"] = {
    "body_you": [
        "pescoço", "pulso", "ombro", "queixo", "clavícula", "orelha",
        "bochecha", "têmpora", "mão", "garganta", "joelho", "tornozelo"],
    "body_me": [
        "mãos", "boca", "peito", "braços", "nuca", "ombros", "dedos",
        "lábios", "cintura", "costas", "cabelo", "coxas"],
    "touch": [
        "beijo", "toque", "mordida", "carícia", "abraço", "sussurro",
        "olhar", "roçar", "afago", "pressão", "carícia demorada", "aperto"],
    "feeling": [
        "arrepio", "rubor", "suspiro", "onda de calor", "fôlego", "batida",
        "vontade", "silêncio", "tremor", "ardência", "sufoco", "dor"],
    "word": [
        "segredo", "desejo", "confissão", "fantasia", "promessa", "medo",
        "anseio", "memória", "verdade", "saudade", "pergunta",
        "resposta"],
    "clothing": [
        "botão", "gola", "zíper", "cinto", "punho de manga", "fita",
        "lingerie", "alça", "gravata", "grampo", "lenço", "fecho"],
    "crave": [
        "contato", "toque leve", "voz", "olhos", "pele", "beijo na mão",
        "abraço demorado", "olhar demorado", "abraço apertado", "beijo nos lábios", "peso",
        "calor do corpo"],
}

CYCLES4["pt"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Onde você quer que eu explore primeiro: seu {X}?",
         "Se eu só pudesse focar em um lugar, seria seu {X}?",
         "Me diz por que seu {X} me atrai tanto."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Você ainda pensa no meu {X}?",
         "Depois desta noite, o que fica com você por mais tempo: o seu {X}?",
         "O que você sentiu na primeira vez que eu notei seu {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Posso chegar mais perto do seu {X}?",
         "Seu {X} é algo que vale a pena perguntar antes?",
         "Se eu disser o quanto me atrai seu {X}, o que você responde?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "O que seu {X} tem que me faz voltar?",
         "Você quer que eu me importe mais com seu {X}?",
         "Quando eu menciono seu {X}, o que você sente?"]],
    ["DARE", 3, ["physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Deixe eu tocar seu {X} devagar e me diga quando parar.",
         "Percorra seu {X} você mesmo enquanto eu olho.",
         "Coloque minha mão no seu {X} e deixe-a lá."]],
    ["DARE", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Mostre seu {X} e descreva o que você sente.",
         "Diga em voz alta a palavra para seu {X}.",
         "Escreva seu {X} na minha pele com a ponta do dedo."]],
    ["DARE", 3, ["playful", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "O que você quer mais agora: seu {X} ou minhas mãos?",
         "Compare seu {X} com o que você sentiu da última vez.",
         "Dê ao seu {X} uma nota de 'talvez' a 'continue'."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Conte a história por trás do seu {X}.",
         "O que significaria eu conhecer melhor seu {X}?",
         "Podemos falar do seu {X} com sinceridade, agora?"]],
    ["CONNECTION", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Para onde você gostaria de me levar com seu {X}?",
         "Se esta noite tivesse continuação, o que aconteceria com seu {X}?",
         "O que você quer que eu lembre do seu {X}?"]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Qual segredo você guarda no seu {X}?",
         "Há uma parte do seu {X} que você nunca mostrou?",
         "Sussurre o que seu {X} realmente significa para você."]],
    ["DARE", 3, ["physical_light", "timed"], 15,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Provogue seu {X} por alguns segundos e depois pare.",
         "Deixe eu quase tocar seu {X}. Quase.",
         "Use seu {X} para me fazer esperar."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Você prefere que eu seja suave com seu {X}, ou um pouco mais ousado?",
         "Quando eu vou mais longe com seu {X}, você se aproxima?",
         "Quanto do seu {X} você pode me dar hoje?"]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "O que ajudaria você a confiar seu {X} a mim?",
         "Se eu aproximar do seu {X} mais devagar, você vai sentir que estou no seu ritmo?",
         "Me conte algo sobre seu {X} que você se sinta à vontade para dizer."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Imita o jeito que eu toco seu {X} e devolva para mim.",
         "Mostre seu {X} do jeito que eu vejo.",
         "Descreva seu {X} com três palavras suaves."]],
    ["TRUTH", 3, ["playful", "deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Que nome você daria ao seu {X}?",
         "Quando seu {X} me faz querer mais, o que você diz?",
         "Quando você é sincero sobre seu {X}, o que muda em você?"]],
    ["CONNECTION", 3, ["deep_talk", "physical_light"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Você se sente mais perto quando eu noto seu {X}?",
         "Com o seu {X} tão perto, será que este momento passa a ser só nosso?",
         "Se esta fosse a última noite, o que do seu {X} você sentiria falta?"]],
    ["DARE", 3, ["physical_light", "timed"], 30,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Devagar, comece pelo seu {X}; eu sigo você.",
         "Acelere seu {X} somente se você quiser.",
         "Pause no seu {X} e continue quando estiver pronto."]],
    ["TRUTH", 3, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Na sua fantasia, o que eu faço com seu {X}?",
         "Seu {X} é aquilo que você nunca diz em voz alta?",
         "Me dê uma fantasia sobre seu {X}."]],
    ["CONNECTION", 2, ["deep_talk"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Como posso acolher seu {X}?",
         "O que você quer que eu faça quando sentir seu {X} agora?",
         "Quando você pensa em seu {X}, o que te deixa mais à vontade comigo?"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0,
     ["body_you", "body_me", "touch", "feeling", "word", "clothing", "crave"], [
         "Concentre-se apenas no seu {X} pelo próximo minuto.",
         "Enquanto olho seu {X}, você ficaria por perto?",
         "Que este momento seja só sobre o seu {X}."]],
]

_normalize_banks()
# Grammatical gender and number for the Romance slot words live in
# gender_data.py, so that editing this file cannot remove them.
try:
    from gender_data import build as _build_gender_table
except ImportError:  # running from the project root
    import os as _os
    import sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__))))
    from gender_data import build as _build_gender_table

GENDER_TABLE = _build_gender_table(BANKS4)
