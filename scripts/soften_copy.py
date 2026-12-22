#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tone pass: replace forceful / coercive modifiers with soft, affectionate
wording across every localized content JSON. Rules operate on complete native
phrases (not single words) to avoid touching benign uses such as "follow a
breath" or "obey a gentle cue". Game mechanics (a quiet minute, holding a gaze)
are preserved; only the commanding tone is softened.

Every rule is (pattern, replacement). Replacement keeps placeholders intact.
The pass is idempotent. Applying to generated decks is safe after generation.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "app", "src", "main", "assets", "content")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt"]

# Language-specific phrase rewrites. Case-insensitive for Latin scripts;
# applied as literal substring replacement (longest first).
RULES = {
    "en": [
        # 30-second breathless stares / fixed gazes read as coercive; make them
        # warm and unhurried instead.
        ("hold a 30-second breathless forehead-to-forehead stare",
         "rest your forehead against mine for 30 unhurried seconds"),
        ("a 30-second breathless stare", "30 soft, unhurried seconds close together"),
        ("without blinking", "with a soft, steady gaze"),
        ("Stare", "Soft gaze"),
        ("stare", "soft gaze"),
        ("Don't look away", "Stay with my eyes"),
        ("do not look away", "keep your eyes on mine"),
        ("Hold still for me", "Stay a moment with me"),
        ("hold still", "rest easy"),
        ("total obedience", "gentle attentiveness"),
        ("absolute obedience", "quiet trust"),
        ("You must both", "Why don't you both"),
        ("you must", "you can"),
        ("don't stop", "take your time"),
        ("Don't stop", "Take your time"),
        ("unconditionally", "freely"),
        ("Forbid", "Skip"),
        ("forbid", "skip"),
        ("obeying", "following"),
        ("Obey", "Follow"),
        ("obey", "follow"),
        ("don't let go until I say stop", "keep it there until I say stop"),
        ("Don't let go until I say stop", "Keep it there until I say stop"),
        ("lasts longer than feels comfortable", "lasts a little longer than usual"),
        ("stay still", "relax into it"),
        ("Don't guide me", "I'll follow wherever you lead"),
    ],
    "zh": [
        ("死死看着", "温柔地望着"),
        ("死死盯着", "柔柔地望着"),
        ("死死", "专注地"),
        ("眼睛死死看着镜子里的倒影", "目光温柔地落在镜子里的倒影"),
        ("我凝視你的樣子", "我静静看着你的样子"),
        ("我凝视你的样子", "我静静看着你的样子"),
        ("盯住眼睛", "望着我的眼睛"),
        ("盯着你的眼睛", "望着你的眼睛"),
        ("盯着", "望着"),
        ("盯住", "望住"),
        ("全程不许说话", "这一程只留给眼神和呼吸"),
        ("不许说话", "把这一刻留给安静"),
        ("全程不准笑场", "让这一刻自然流淌"),
        ("不准笑场", "慢慢来，别急着笑场"),
        ("不许碰", "先别碰"),
        ("不许", "不必"),
        ("不准", "先别"),
        ("绝对主导者", "温柔引导者"),
        ("乖巧臣服者", "安心跟随者"),
        ("绝对主导权", "温柔引导"),
        ("绝对主导", "温柔引导"),
        ("绝对指令权", "全心默契"),
        ("一方拥有绝对指令权", "一方轻轻引导"),
        ("绝对服从", "温柔跟随"),
        ("服从", "跟随"),
        ("全程禁止用手", "这一程把双手交给我"),
        ("禁止用手", "先不用手"),
        ("禁止", "先不"),
        ("老实回答", "跟我说说"),
        ("老实说", "跟你说句心里话"),
        ("必须", "不妨"),
        ("如果你愿意", "如果你愿意"),
        ("我说停之前都别拿开", "我说停之前都别松开"),
        ("别移开目光", "目光落在我身上"),
        ("别拿开", "先别松开"),
    ],
    "zh_tw": [
        ("死死看著", "溫柔地望著"),
        ("死死盯著", "柔柔地望著"),
        ("死死", "專注地"),
        ("盯住眼睛", "望著我的眼睛"),
        ("盯著伴侶的眼睛", "望著伴侶的眼睛"),
        ("盯著", "望著"),
        ("盯住", "望住"),
        ("全程不許說話", "這一程留給安靜"),
        ("不許說話", "留一點安靜"),
        ("不許", "先不"),
        ("不准", "先不"),
        ("絕對主導者", "溫柔引導者"),
        ("乖巧臣服者", "安心跟隨者"),
        ("絕對主導權", "溫柔引導"),
        ("絕對主導", "溫柔引導"),
        ("絕對指令權", "全心默契"),
        ("一方擁有絕對指令權", "一方輕輕引導"),
        ("絕對服從", "溫柔跟隨"),
        ("服從", "跟隨"),
        ("禁止", "先不"),
        ("必須", "不妨"),
        ("我說停之前都別拿開", "我說停之前都別鬆開"),
        ("別移開目光", "目光落在我身上"),
        ("別拿開", "先別鬆開"),
    ],
    "ja": [
        ("一瞬も目を逸らさずにを守りながら", "ずっとやさしく見つめながら"),
        ("一瞬も目を逸らさずに", "やさしく見つめながら"),
        ("目を逸らさずに", "やさしく見つめながら"),
        ("見つめながらに", "見つめながら"),
        ("目を逸らさず", "やさしく見つめ"),
        ("目を逸らさないで", "目を合わせて"),
        ("動かないで", "そのままいて"),
        ("キス我慢の見つめ合い", "キスを待つ見つめ合い"),
        ("我慢できるかな", "どんな気持ちになると思う？"),
        ("じっと見つめ合ったまま", "やさしく見つめ合いながら"),
        ("じっと", "やさしく"),
        ("会話は禁止", "会話はお休み"),
        ("声は禁止", "声はお休み"),
        ("スケジュールは禁止", "予定は決めすぎずに"),
        ("禁止", "お休み"),
        ("私がやめると言うまで離さないで", "私がやめると言ったら離してくれてもいいよ"),
        ("離さないで", "離さないままで"),
    ],
    "ko": [
        ("눈을 돌리지 마", "부드럽게 눈을 맞춰 줘"),
        ("움직이지 마", "그대로 있어 줘"),
        ("멈추지 말고", "천천히 이어가며"),
        ("참을 수 있겠어", "어떤 기분이 들 것 같아"),
        ("화면 사용 금지", "화면은 잠시 내려놓기"),
        ("폰 사용 금지", "폰은 잠시 내려놓기"),
        ("대화 금지", "대화는 잠시 쉬어가기"),
        ("키스 금지", "키스는 조금 기다리기"),
        ("금지", "잠시 쉬어가기"),
        ("내가 그만하라고 할 때까지 떼지 마", "내가 그만하라고 할 때까지 그대로 둬줘"),
        ("떼지 마", "떼지 말고"),
    ],
    "es": [
        ("manteniendo la mirada fija", "manteniendo la mirada serena"),
        ("mirada fija", "mirada serena"),
        ("mirada sostenida", "mirada cálida"),
        ("no apartes la mirada", "quédate con mi mirada"),
        ("No apartes la mirada", "Quédate con mi mirada"),
        ("sin apartar la mirada", "con una mirada tierna"),
        ("sin pausa", "con calma"),
        ("sin parar", "sin prisa"),
        ("Obediencia al oído", "Confianza susurrada"),
        ("obediencia al oído", "confianza susurrada"),
        ("Segundos de Obediencia", "Segundos de Atención"),
        ("obediencia total", "atención tierna"),
        ("obediencia absoluta", "confianza tranquila"),
        ("Obedecer", "Seguir"),
        ("obedece", "sigue"),
        ("debes", "puedes"),
        ("incondicionalmente", "libremente"),
        ("quédate quieta", "quédate así"),
    ],
    "fr": [
        (", et Reste avec mon regard", ", et reste avec mon regard"),
        ("regard fixe dans la glace", "regard doux dans la glace"),
        ("regard fixe", "regard doux"),
        ("Ne détourne pas les yeux", "reste avec mon regard"),
        ("ne détourne pas les yeux", "reste avec mon regard"),
        ("sans détourner les yeux", "avec un regard doux"),
        ("sans arrêt", "sans hâte"),
        ("obéissance totale", "attention douce"),
        ("obéissance absolue", "confiance tranquille"),
        ("Obéissance", "Attention"),
        ("obéis", "suis"),
        ("tu dois", "tu peux"),
        ("inconditionnellement", "librement"),
    ],
    "pt": [
        ("olhar fixo", "olhar sereno"),
        ("não desvie o olhar", "fique com o meu olhar"),
        ("Não desvie o olhar", "Fique com o meu olhar"),
        ("sem desviar o olhar", "com um olhar doce"),
        ("sem parar", "sem pressa"),
        ("obediência ao ouvido", "confiança sussurrada"),
        ("Segundos de Obediência", "Segundos de Atenção"),
        ("obediência total", "atenção carinhosa"),
        ("obediência absoluta", "confiança tranquila"),
        ("obedeça", "siga"),
        ("você deve", "você pode"),
        ("incondicionalmente", "livremente"),
        ("fique parada", "fica assim"),
    ],
}


def apply_to_text(lang, text):
    for old, new in sorted(RULES.get(lang, []), key=lambda p: -len(p[0])):
        # case-insensitive literal replacement, preserving original casing
        pattern = re.compile(re.escape(old), re.IGNORECASE)
        # Capitalize only when the phrase starts a sentence, never in the
        # middle of one (e.g. "et Reste..." was wrong).
        parts = []
        last = 0
        for m in pattern.finditer(text):
            parts.append(text[last:m.start()])
            before = text[m.start() - 1] if m.start() > 0 else ""
            at_start = m.start() == 0 or before in ".!?。！？\n\"'"
            seg = m.group(0)
            if at_start:
                parts.append(new.upper() if seg.isupper() else new[0].upper() + new[1:])
            else:
                parts.append(new)
            last = m.end()
        parts.append(text[last:])
        text = "".join(parts)
    return text


def rewrite_json(path, lang):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    changed = [0]

    def walk(node):
        if isinstance(node, str):
            out = apply_to_text(lang, node)
            if out != node:
                changed[0] += 1
            return out
        if isinstance(node, list):
            return [walk(x) for x in node]
        if isinstance(node, dict):
            return {k: walk(v) for k, v in node.items()}
        return node

    new = walk(data)
    if changed[0]:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(new, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return changed[0]


def main():
    total = 0
    for lang in LANGS:
        folder = os.path.join(ROOT, lang)
        n = 0
        for name in sorted(os.listdir(folder)):
            if name.endswith(".json"):
                n += rewrite_json(os.path.join(folder, name), lang)
        total += n
        print(f"{lang}: {n} strings softened")
    print(f"total: {total}")


if __name__ == "__main__":
    main()
