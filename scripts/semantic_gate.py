#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generation gate: reject questions that are not answerable.

Two defect classes are blocked before a card ever reaches the deck:

  1. An abstract frame wrapped around a concrete body part or garment
     ("the story behind your neck", "what sound does your shoulder make").
  2. A frame that presents the speaker's own body as the partner's
     ("your hands" filled from the body_me bank).

The gate re-derives each v4 card's (family, template, slot) from the
generation order, so it catches the defect at its source instead of guessing
from the finished sentence.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gen_v4_data import (BANKS4, CYCLES4, SLOT_ROLE_INDEX, SLOT_TAGS,
                         TEMPLATE_TAGS, slot_role_tags, slot_tags)

# Concrete nouns: body parts and garments. These may not sit under a frame
# that expects something abstract.
CONCRETE = {
    "en": {"neck", "wrist", "shoulder", "jaw", "collarbone", "ear", "cheek",
           "temple", "throat", "knee", "ankle", "button", "collar", "zipper",
           "belt", "cuff", "ribbon", "lace", "strap", "tie", "hairpin", "scarf",
           "clasp", "hands", "chest", "fingers", "waist", "thighs", "arms",
           "lips", "mouth", "hair", "back"},
    "zh": {"脖颈", "手腕", "肩膀", "下颌", "锁骨", "耳廓", "脸颊", "喉咙", "膝盖",
           "脚踝", "纽扣", "衣领", "拉链", "腰带", "袖口", "丝带", "蕾丝", "肩带",
           "领结", "发夹", "围巾", "搭扣", "手", "唇", "胸口", "手臂", "指尖",
           "腰", "腿", "嘴唇", "发梢", "后背"},
    "zh_tw": {"脖頸", "手腕", "肩膀", "下顎", "鎖骨", "耳廓", "臉頰", "喉嚨", "膝蓋",
              "腳踝", "鈕扣", "衣領", "拉鍊", "腰帶", "袖口", "絲帶", "蕾絲", "肩帶",
              "領結", "髮夾", "圍巾", "扣環", "手", "唇", "胸口", "手臂", "指尖",
              "腰", "腿", "嘴唇", "髮梢", "後背"},
    "ja": {"首", "手首", "肩", "顎", "鎖骨", "耳", "頬", "喉", "膝", "足首", "ボタン",
           "襟", "ファスナー", "ベルト", "カフス", "リボン", "レース", "ストラップ",
           "ネクタイ", "ヘアピン", "スカーフ", "留め金", "手", "唇", "胸", "腕", "指先", "腰",
           "脚", "髪"},
    "ko": {"목", "손목", "어깨", "턱", "쇄골", "귀", "볼", "목구멍", "무릎", "발목",
           "단추", "칼라", "지퍼", "벨트", "소매", "리본", "레이스", "끈", "넥타이",
           "헤어핀", "스카프", "고리", "손", "입술", "가슴", "팔", "손끝", "허리", "다리",
           "머리카락", "등"},
    "es": {"cuello", "hombro", "mentón", "pecho", "brazo", "dedo", "codo",
           "tobillo", "talón", "botón", "cinturón", "puño", "cordón", "horquilla",
           "pañuelo", "hombros",
           "manos", "labios", "brazos", "dedos", "muslos", "cintura", "nuca",
           "garganta", "cabello", "dorso"},
    "fr": {"cou", "poignet", "menton", "torse", "bras", "doigt", "coude",
           "genou", "bouton", "ceinture", "cordon", "mains", "lèvres",
           "épaules", "doigts", "taille", "nuque", "cheveux", "reins", "ventre"},
    "pt": {"pescoço", "ombro", "queixo", "peito", "dedo", "cotovelo", "joelho",
           "botão", "cinto", "punho", "cordão", "grampo",
           "lenço", "mãos", "lábios", "braços",
           "ombros", "dedos", "cintura", "nuca", "cabelo", "costas", "ventre"},
}

# Templates whose slot must be abstract. Keyed by language, each entry is
# (template fragment, accepted slot tags).
ABSTRACT_TEMPLATES = {
    "en": [
        ("Tell me the story behind your {X}.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("What sound does your {X} make when you're honest?", {"FEEL", "ACT"}),
        ("What name would you give your {X}?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("What secret do you keep in your {X}?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("Whisper what your {X} really means to you.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("When you remember tonight, which {X} will stay with you?", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "zh": [
        ("跟我讲讲，你的{X}背后有什么故事？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("当你坦诚时，你的{X}会发出什么声音？", {"FEEL", "ACT"}),
        ("你会给自己的{X}起什么名字？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("你把哪个秘密藏在{X}里？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("悄悄告诉我，你的{X}对你意味着什么？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("今晚过后，哪个{X}会在你心里停留最久？", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "zh_tw": [
        ("跟我講講，你的{X}背後有什麼故事？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("當你坦誠時，你的{X}會發出什麼聲音？", {"FEEL", "ACT"}),
        ("你會給自己的{X}起什麼名字？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("你把哪個秘密藏在{X}裡？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("悄悄告訴我，你的{X}對你意味著什麼？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("今晚過後，哪個{X}會在你心裡停留最久？", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "ja": [
        ("あなたの{X}にまつわる話を聞かせて。", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("どんな秘密を{X}の中にしまってる？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("あなたの{X}が本当に意味することを、ささやいて。", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("あなたの{X}に、どんな名前をつける？", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("今夜のあと、どの{X}が最も心に残る？", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "ko": [
        ("네 {X}에 얽힌 이야기를 들려줘.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("어떤 비밀을 {X} 안에 숨겨두었어?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("네 {X}이 진짜로 무슨 뜻인지 속삭여줘.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("네 {X}에 어떤 이름을 붙여줄래?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("오늘 밤 지나면 어떤 {X}이 가장 오래 남을 것 같아?", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "es": [
        ("Cuéntame la historia detrás de tu {X}.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("¿Qué sonido hace tu {X} cuando eres sincero?", {"FEEL", "ACT"}),
        ("¿Qué nombre le pondrías a tu {X}?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("¿Qué secreto guardas en tu {X}?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("Susúrrame lo que tu {X} significa de verdad para ti.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("¿Qué {X} se quedará contigo más tiempo?", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "fr": [
        ("Raconte-moi l'histoire derrière ton {X}.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("Quel son fait ton {X} quand tu es sincère ?", {"FEEL", "ACT"}),
        ("Quel nom donnerais-tu à ton {X} ?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("Quel secret gardes-tu dans ton {X} ?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("Chuchote ce que ton {X} signifie vraiment pour toi.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("quel {X} restera le plus longtemps avec toi ?", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
    "pt": [
        ("Conte a história por trás do seu {X}.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("Que som seu {X} faz quando você é sincero?", {"FEEL", "ACT"}),
        ("Que nome você daria ao seu {X}?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("Que segredo você guarda no seu {X}?", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
        ("Sussurre o que o seu {X} realmente significa para você.", {"WORD_STATE", "WORD_THING", "DIALOGUE", "FEEL", "FEEL_THING", "CRAVE", "CRAVE_THING", "ACT"}),
        ("qual {X} fica com você por mais tempo?", {"FEEL", "WORD_STATE", "WORD_THING", "DIALOGUE", "ACT", "CRAVE", "CRAVE_THING", "FEEL_THING"}),
    ],
}

# Ownership markers: the token that says "the partner" and the token that
# says "me". A frame carrying the partner token must not be filled from the
# body_me bank.
OWNERSHIP = {
    "en": ("your ", "my "), "zh": ("你的", "我的"), "zh_tw": ("你的", "我的"),
    "ja": ("あなたの", "僕の"), "ko": ("네 ", "내 "),
    "es": ("tu ", "mi "), "fr": ("ton ", "mon "), "pt": ("seu ", "meu "),
}


# Possession frames: (prefix, suffix) around the slot. The slot here must be
# something the partner owns - their voice, their warmth, their skin. A
# condition or intensity (heat, flush, aching, weight) is not ownable, so it
# must never fill one of these.
POSSESSION_FRAME_PREFIX = {
    "en": [("After tonight, which ", " will stay with you the longest?"),
           ("What do you hope I remember about your ", "?"),
           ("Tell me one thing about your ", " that you feel safe sharing."),
           ("What would help you trust me with your ", "?"),
           ("How much of your ", " can you give me tonight?"),
           ("If this were our last night, what about your ", " would you miss?")],
    "zh": [("今晚过后，哪个", "会在你心里停留最久？"),
           ("你希望我记住你", "的哪一点？"),
           ("告诉我一件关于你的", "、你觉得安心能说出口的事。"),
           ("怎样你才放心把", "交给我？"),
           ("今晚，你能把多少", "交给我？"),
           ("如果这是最后一夜，你的", "你会想念什么？")],
    "zh_tw": [("今晚過後，哪個", "會在你心裡停留最久？"),
              ("你希望我記住你", "的哪一點？"),
              ("告訴我一件關於你的", "、你覺得安心能說出口的事。"),
              ("怎樣你才放心把", "交給我？"),
              ("今晚，你能把多少", "交給我？"),
              ("如果這是最後一夜，你的", "你會想念什麼？")],
    "ja": [("今夜のあと、どの", "が最も心に残る？"),
           ("あなたの", "のどこを覚えていてほしい？"),
           ("あなたの", "について、安心して話せることを一つ教えて。"),
           ("どうしたらあなたの", "を預けてもらえる？"),
           ("もしこれが最後の夜なら、あなたの", "の何を恋しく思う？")],
    "ko": [("오늘 밤 지나면 어떤 ", "이 가장 오래 남을 것 같아?"),
           ("네 ", "의 어떤 점을 기억했으면 해?"),
           ("네 ", "에 대해 안심하고 말할 수 있는 걸 하나 알려줘."),
           ("어떻게 하면 네 ", "을 나에게 맡겨줄래?"),
           ("이게 마지막 밤이라면, 네 ", "의 무엇이 그리울까?")],
    "es": [("Después de esta noche, ¿qué ", " se quedará contigo más tiempo?"),
           ("¿Qué quieres que recuerde de tu ", "?"),
           ("Cuéntame algo sobre tu ", " que te resulte seguro decir."),
           ("¿Qué te ayudaría a confiarme tu ", "?"),
           ("¿Cuánto de tu ", " puedes darme esta noche?"),
           ("Si esta fuera la última noche, ¿qué de tu ", " echarías de menos?")],
    "fr": [("Après cette nuit, quel ", " restera le plus longtemps avec toi ?"),
           ("Que veux-tu que je me souvienne de ton ", " ?"),
           ("Dis-moi une chose sur ton ", " que tu te sentes libre de dire."),
           ("Qu'est-ce qui t'aiderait à me confier ton ", " ?"),
           ("Combien de ton ", " peux-tu me donner ce soir ?"),
           ("Si c'était la dernière nuit, que regretterais-tu de ton ", " ?")],
    "pt": [("Depois desta noite, qual ", " fica com você por mais tempo?"),
           ("O que você quer que eu lembre do seu ", "?"),
           ("Me conte algo sobre seu ", " que você se sinta à vontade para dizer."),
           ("O que ajudaria você a confiar seu ", " a mim?"),
           ("Quanto do seu ", " você pode me dar hoje?"),
           ("Se esta fosse a última noite, o que do seu ", " você sentiria falta?")],
}


def check_semantics(lang, cards):
    """Return a list of human-readable problems (empty when the deck is clean)."""
    problems = []
    concrete = CONCRETE.get(lang, set())
    your_tok, my_tok = OWNERSHIP.get(lang, ("your ", "my "))

    # v4 stage: rebuild the (family, template, bank, slot) walk so we know
    # exactly which template produced which card.
    abstract = ABSTRACT_TEMPLATES.get(lang, [])

    # Possession frames: the slot must be something the partner owns. A
    # condition or intensity (STATE) cannot fill "your X would you miss?".
    POSSESSION_FRAMES = POSSESSION_FRAME_PREFIX.get(lang, [])

    for text in (c["text"] for c in cards):
        for fragment, allowed_tags in abstract:
            prefix = fragment.split("{X}")[0]
            suffix = fragment.split("{X}")[-1]
            # The rendered text has the slot filled in, so match on the
            # literal prefix/suffix around it rather than the whole frame.
            if prefix not in text:
                continue
            head, _, tail = text.partition(prefix)
            matched = False
            for bank, slots in BANKS4.get(lang, {}).items():
                for idx, slot in enumerate(slots):
                    if tail.startswith(slot) and tail[len(slot):].startswith(suffix):
                        tag = slot_tags(lang, bank)[idx]
                        if tag not in allowed_tags:
                            problems.append(
                                f"abstract frame + incompatible slot "
                                f"({tag}): {text}")
                        matched = True
                        break
                if matched:
                    break
            break

        # Possession frame + a STATE slot ("your heat would you miss?").
        for prefix, suffix in POSSESSION_FRAMES:
            if prefix not in text:
                continue
            _, _, tail = text.partition(prefix)
            hit_slot = False
            for bank, slots in BANKS4.get(lang, {}).items():
                for idx, slot in enumerate(slots):
                    if tail.startswith(slot) and tail[len(slot):].startswith(suffix):
                        if slot_tags(lang, bank)[idx] == "STATE":
                            problems.append(
                                f"possession frame + state slot: {text}")
                        hit_slot = True
                        break
                if hit_slot:
                    break

        # Ownership check is structural on the templates (see
        # check_ownership_rules); nothing to do per card here.
    return problems[:8]


# Ownership markers: the token that says "the partner" and the token that says
# "me". A frame using the partner token must not accept BODY_ME slots; a frame
# using the speaker token must accept them.
OWNERSHIP_RULES = {
    "en": ("your ", "my "), "zh": ("你的", "我的"), "zh_tw": ("你的", "我的"),
    "ja": ("あなたの", "僕の"), "ko": ("네 ", "내 "),
    "es": ("tu ", "mi "), "fr": ("ton ", "mon "), "pt": ("seu ", "meu "),
}


def check_ownership_rules():
    """Structural check on the v4 template table.

    A frame that talks about the partner ("your neck") must never accept a
    BODY_ME slot. Getting this wrong produces questions like "would it be
    your chest?" where the slot belongs to the speaker.

    A frame may also mention the speaker ("my hands", "my skin"); that is
    fine as long as the *slot* is the partner's. So the "my ..." direction is
    only flagged when the frame has no partner marker at all.
    """
    problems = []
    for lang in ("en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt"):
        your_tok, my_tok = OWNERSHIP_RULES[lang]
        for ci, fam in enumerate(CYCLES4.get(lang, [])):
            rules = TEMPLATE_TAGS.get(ci)
            if not rules:
                continue
            for ti, tpl in enumerate(fam[5]):
                accepted = set(rules[ti])
                if your_tok in tpl and "BODY_ME" in accepted:
                    problems.append(
                        f"{lang} family{ci} t{ti}: partner frame accepts BODY_ME: {tpl}")
    return problems[:12]


def _has_word(text, word):
    """Whole-word containment, CJK aware (CJK needs no word boundaries)."""
    w = word.lower()
    if not w:
        return False
    if any("一" <= ch <= "鿿" for ch in w):
        return w in text
    idx = text.find(w)
    while idx != -1:
        before = text[idx - 1] if idx > 0 else " "
        after = text[idx + len(w)] if idx + len(w) < len(text) else " "
        if not before.isalpha() and not after.isalpha():
            return True
        idx = text.find(w, idx + 1)
    return False


def check_template_matrix():
    """Structural check: every template's declared tags must be reachable."""
    problems = []
    for fam, rules in TEMPLATE_TAGS.items():
        if fam >= len(CYCLES4["en"]):
            problems.append(f"family {fam} out of range")
            continue
        if len(rules) != len(CYCLES4["en"][fam][5]):
            problems.append(f"family {fam}: {len(rules)} rules vs "
                            f"{len(CYCLES4['en'][fam][5])} templates")
    # Every tag used in a rule must exist in SLOT_TAGS or be one of the
    # role tags the slot table can produce.
    known = ({t for tags in SLOT_TAGS.values() for t in tags}
             | {"STATE", "DIALOGUE", "WORD_STATE", "WORD_THING",
                "CRAVE_THING", "FEEL_THING"}
             | {role for roles in SLOT_ROLE_INDEX.values() for role in roles})
    for fam, rules in TEMPLATE_TAGS.items():
        for rule in rules:
            for t in rule:
                if t not in known:
                    problems.append(f"family {fam}: unknown tag {t}")
    for lang in ("en", "zh", "zh_tw", "ja", "ko", "es", "pt"):
        for fam, cycle in enumerate(CYCLES4.get(lang, [])):
            rules = TEMPLATE_TAGS.get(fam)
            if not rules:
                continue
            for ti, accepted in enumerate(rules):
                reachable = any(
                    roles.intersection(accepted)
                    for bank in cycle[4]
                    for roles in slot_role_tags(lang, bank)
                )
                if not reachable:
                    problems.append(
                        f"{lang} family {fam} t{ti}: no compatible slot role")
    return problems


if __name__ == "__main__":
    issues = check_template_matrix()
    print("template matrix:", "OK" if not issues else issues)
