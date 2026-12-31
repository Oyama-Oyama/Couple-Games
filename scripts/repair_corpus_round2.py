#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""幂等修复：全量广谱体检（audit_full_corpus.py）检出的第二轮残句与重复词。

本轮覆盖上一轮高精度规则遗漏的缺陷类别：
  - zh / zh_tw：双动词「保持保持」「挑逗挑逗」「亲吻轻吻」「一起一起」、空间矛盾「背对面对面」
  - ja：全局替换残留「〜ながらしながら」「〜ながらを保って」「を熱い吐息を」「させさせ」等
  - en：连接词残句、句首小写、重复词与「their behind the ear」等错配
  - es：条件从句碎片「si quieres 'susurra...'」与动词变位错配
  - pt：「se quiser」替换残句与第二人称复数视角冲突
  - deck_closer 抽象槽位已在生成源 gen_v4_data.py / native_bank_templates.py 修复

所有规则按各语言自身语法独立编写，不做跨语言直译；由 audit_full_corpus.py 验收。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "content"
LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "pt")

RULES: dict[str, list[tuple[str, str]]] = {
    "zh": [
        # 双动词 / 叠词残句
        ("保持保持彻底安静只听呼吸", "保持彻底安静只听呼吸"),
        ("用滚烫吐息与用湿润舌尖", "用滚烫吐息与湿润舌尖"),
        ("与用唇舌与指尖交替挑逗挑逗", "与唇舌与指尖交替挑逗"),
        ("挑逗挑逗", "挑逗"),
        ("亲吻轻吻", "轻吻"),
        ("一起一起呼气", "一起呼气"),
        ("一起一起吐气", "一起吐气"),
        ("背对面对面靠近坐着", "面对面靠近坐着"),
        ("轻吻吻", "轻吻"),
        ("温柔的吻吻", "温柔的吻"),
    ],
    "zh_tw": [
        ("保持保持徹底安靜只聽呼吸", "保持徹底安靜只聽呼吸"),
        ("用滾燙吐息與用濕潤舌尖", "用滾燙吐息與濕潤舌尖"),
        ("與用唇舌與指尖交替挑逗挑逗", "與唇舌與指尖交替挑逗"),
        ("挑逗挑逗", "挑逗"),
        ("親吻輕吻", "輕吻"),
        ("一起一起呼氣", "一起呼氣"),
        ("一起一起吐氣", "一起吐氣"),
        ("背對面對面靠近坐著", "面對面靠近坐著"),
        ("輕吻吻", "輕吻"),
        ("溫柔的吻吻", "溫柔的吻"),
    ],
    "ja": [
        # 条件片段被重复拼接到动作句
        ("毎回唇1cm手前で焦らしながらしながら", "毎回唇1cm手前で焦らしながら"),
        ("耳元で甘い愛称を囁きながらしながら", "耳元で甘い愛称を囁きながら"),
        ("吐息以外まったく声を出さずにしながら", "吐息以外まったく声を出さずに"),
        ("ながらを保って", "ながら"),
        ("声を出さずにを保って", "声を出さずに"),
        # 助词错配：「部位を熱い吐息を吹きかけて」→「部位に熱い吐息を吹きかけて」
        ("を熱い吐息をゆっくり吹きかけて", "に熱い吐息をゆっくり吹きかけて"),
        ("を熱い吐息をそっと吹きかけて", "に熱い吐息をそっと吹きかけて"),
        ("を温かい吐息をゆっくり吹きかけて", "に温かい吐息をゆっくり吹きかけて"),
        ("を温かい吐息をそっと吹きかけて", "に温かい吐息をそっと吹きかけて"),
        ("でし、「", "で、「"),
        ("てし、「", "て、「"),
        ("させさせ", "させ"),
        ("手を前にそっと重ねてて", "手を前にそっと重ねて"),
        ("相手を手を前にそっと重ねて", "相手の手を前にそっと重ねて"),
        ("吐息・息・指先", "吐息・指先"),
        ("キスしてしてほしい", "キスしてほしい"),
        ("キスするすると", "キスすると"),
        ("キスしたしたら", "キスしたら"),
        ("熱い熱い吐息", "熱い吐息"),
        ("落としてに切替", "落として切り替え"),
        ("ながらのまま", "ながら"),
        ("耳のふちを羽のようなキスを落として", "耳のふちに羽のようなキスを落として"),
        ("うなじの生え際を羽のようなキスを落として", "うなじの生え際に羽のようなキスを落として"),
        ("口角のそばを長いスローキスを重ねて", "口角のそばに長いスローキスを重ねて"),
        ("鎖骨のくぼみを長いスローキスを重ねて", "鎖骨のくぼみに長いスローキスを重ねて"),
    ],
    "en": [
        # 重复词
        ("Playful playful dare:", "Playful dare:"),
        ("three playful caress from", "three playful caresses from"),
        ("face to face face-to-face", "face to face"),
        ("Upper Upper Arm", "Upper Arm"),
        ("Lock in in front of", "Lock in front of"),
        # 句首小写 + 拼接残句（connect4Actions）
        ("sit face to face in your partner's lap for 20 seconds, if you both want; keep hands free",
         "Sit face to face in your partner's lap for 20 seconds, if you both want; keep your hands free"),
        ("slowly warming and kiss along your partner's collarbone for 20 seconds.",
         "Slowly warm and kiss along your partner's collarbone for 20 seconds."),
        ("beside the closet mirror while staying completely silent, softly brush lingering warm breath along their palm and fingertips (20s).",
         "Beside the closet mirror, stay completely silent and softly brush lingering warm breath along their palm and fingertips (20s)."),
        ("behind the sheer curtains while whispering their pet name softly, softly smooth warm palms slowly down their behind the ear (20s).",
         "Behind the sheer curtains, whisper their pet name softly and smooth warm palms slowly behind their ear (20s)."),
        ("in front of a mirror while whispering their pet name softly, softly feather-trace with your fingertips along their neck (20s).",
         "In front of a mirror, whisper their pet name softly and feather-trace with your fingertips along their neck (20s)."),
        ("beside the bed with lights dimmed while holding a shy teasing smile, softly warmly massage their cheek & jawline (20s).",
         "Beside the bed with the lights dimmed, hold a shy teasing smile and softly massage their cheek and jawline (20s)."),
        ("beside the closet mirror while staying completely silent, softly leave lingering kisses along their palm and fingertips (20s).",
         "Beside the closet mirror, stay completely silent and leave lingering kisses along their palm and fingertips (20s)."),
        ("behind the sheer curtains while whispering their pet name softly, softly feather-trace with your fingertips along their behind the ear (20s).",
         "Behind the sheer curtains, whisper their pet name softly and feather-trace with your fingertips behind their ear (20s)."),
        ("in front of a mirror while whispering their pet name softly, softly leave feather-light kisses across their neck (20s).",
         "In front of a mirror, whisper their pet name softly and leave feather-light kisses across their neck (20s)."),
        ("a comfortable, hands-free pose with room to move, tease curve of the hip with warm breath and lips alone (35s).",
         "Stay in a comfortable, hands-free pose with room to move, and tease the curve of the hip with warm breath and lips alone (35s)."),
        ("stand close together, unhurried, by the wall, tease inner thigh with one hand only while holding eye contact (35s).",
         "Stand close together, unhurried, by the wall, and tease the inner thigh with one hand only while holding eye contact (35s)."),
        ("a comfortable, hands-free pose with room to move, tease small of the waist with warm breath and lips alone (35s).",
         "Stay in a comfortable, hands-free pose with room to move, and tease the small of the waist with warm breath and lips alone (35s)."),
        ("stand close together, unhurried, by the wall, tease lower belly with one hand only while holding eye contact (35s).",
         "Stand close together, unhurried, by the wall, and tease the lower belly with one hand only while holding eye contact (35s)."),
        ("a comfortable, hands-free pose with room to move, tease hip bone line with warm breath and lips alone (35s).",
         "Stay in a comfortable, hands-free pose with room to move, and tease the hip bone line with warm breath and lips alone (35s)."),
        ("stand close together, unhurried, by the wall, tease hollow of the spine with one hand only while holding eye contact (35s).",
         "Stand close together, unhurried, by the wall, and tease the hollow of the spine with one hand only while holding eye contact (35s)."),
        ("a comfortable, hands-free pose with room to move, tease sensitive collarbone with warm breath and lips alone (35s).",
         "Stay in a comfortable, hands-free pose with room to move, and tease the sensitive collarbone with warm breath and lips alone (35s)."),
        # intimate_modes
        ("kiss & soothe: kiss their lower lip, then kiss slowly for the full countdown without letting go!",
         "Kiss and soothe: kiss their lower lip, then kiss slowly for the full countdown without letting go!"),
        ("soft kiss a quick wet line up their neck or inner wrist and pass immediately!",
         "Softly kiss a quick wet line up their neck or inner wrist and pass immediately!"),
        ("kiss softly on their neck or collarbone for 3 seconds and pass before BOOM!",
         "Kiss softly on their neck or collarbone for 3 seconds and pass before BOOM!"),
        # scratch_cards
        ("beside the bed with lights dimmed, keep holding a shy teasing smile while teasing their cheek & jawline with warm breath that lingers, then a soft kiss (30s), then whisper about what you crave first once every light goes out.",
         "Beside the bed with the lights dimmed, keep a shy teasing smile while teasing their cheek and jawline with lingering warm breath, then give a soft kiss (30s), then whisper about what you crave first once every light goes out."),
        ("beside the closet mirror, keep staying completely silent while teasing their palm and fingertips with fingers through hair pulling you gently closer (30s), then whisper about what you want them to wear — or take off — tonight.",
         "Beside the closet mirror, stay completely silent while teasing their palm and fingertips, then run your fingers through their hair to draw them gently closer (30s), then whisper about what you want them to wear — or take off — tonight."),
        ("behind the sheer curtains, keep whispering their pet name softly while teasing their behind the ear with warm palms resting lightly, unhurried (30s), then whisper about a shy thought you had while holding my hand.",
         "Behind the sheer curtains, keep whispering their pet name softly while teasing behind their ear with warm palms resting lightly, unhurried (30s), then whisper about a shy thought you had while holding my hand."),
        ("in front of a mirror, keep whispering their pet name softly while teasing their neck with a light fingertip brush, then a soft kiss (30s), then whisper about the exact moment tonight you stopped thinking straight.",
         "In front of a mirror, keep whispering their pet name softly while teasing their neck with a light fingertip brush, then give a soft kiss (30s), then whisper about the exact moment tonight you stopped thinking straight."),
        ("behind the sheer curtains, set Let your fingers rest behind their neck, both of you still, slip your partner's own guided hand past the hem of their top, and focus resting soft, unhurried kisses near on lower belly (55s).",
         "Behind the sheer curtains, rest your fingers behind their neck while both of you stay still, guide your partner's own hand past the hem of their top, and focus on soft, unhurried kisses near the lower belly (55s)."),
        ("in front of a mirror, choose a comfortable pose, slip ultra-slow fingertips past one accessory plus one layer, and focus soft kiss on chest and ribcage (55s).",
         "In front of a mirror, choose a comfortable pose, slip ultra-slow fingertips past one accessory plus one layer, and focus on soft kisses across the chest and ribcage (55s)."),
        ("beside the bed with lights dimmed, set Hold their resting quietly at their sides their back, slip your lips and teeth only (no hands) past a shoulder strap or outer layer, and focus tracing a slow line of warmth along curve of the hip (55s).",
         "Beside the bed with the lights dimmed, let their hands rest quietly at their sides, slip your lips and teeth only (no hands) past a shoulder strap or outer layer, and focus on tracing a slow line of warmth along the curve of the hip (55s)."),
        # decks 视角混用
        ("If you both agree beforehand, hold their hands gently in view while you brush",
         "If you both agree beforehand, hold your partner's hands gently in view while you brush"),
    ],
    "es": [
        # 条件从句碎片 + 动词变位错配
        ("si quieres 'susurra su nombre antes de cada nueva zona' y atrae a tu pareja para lame muy despacio en",
         "susurra su nombre antes de cada nueva zona y atrae a tu pareja para lamer muy despacio en"),
        ("si quieres 'susurra su nombre antes de cada nueva zona' y atrae a tu pareja para recorre con besos abiertos y calientes en",
         "susurra su nombre antes de cada nueva zona y atrae a tu pareja para recorrer con besos abiertos y calientes en"),
        ("si quieres 'susurra su nombre antes de cada nueva zona' y atrae a tu pareja para traza caminos húmedos el aliento en",
         "susurra su nombre antes de cada nueva zona y atrae a tu pareja para trazar caminos húmedos con el aliento en"),
        ("si quieres 'susurra su nombre antes de cada nueva zona' y atrae a tu pareja para provoca con labios y dedos en",
         "susurra su nombre antes de cada nueva zona y atrae a tu pareja para provocar con labios y dedos en"),
        ("En junto a la cama a media luz,", "Junto a la cama a media luz,"),
    ],
    "pt": [
        # 「se quiser」全局替换损伤
        ("o calor do hálito e se quiser.", "o calor do hálito e o toque dos dedos."),
        ("se quiser Pontas", "Pontas"),
        ("assistirem a cada se quiser.", "assistirem a cada carícia."),
        ("Qual cheiro, som ou se quiser meu coloca você no clima",
         "Qual cheiro, som ou toque da sua mão coloca você no clima"),
        ("como meu se quiser parece neste segundo",
         "como meu toque parece neste segundo"),
        ("frio, calor, pegada firme ou se quiser de pluma?",
         "frio, calor, pegada firme ou toque de pluma?"),
        ("afaste {garment_piece} e se quiser {explore_end}",
         "afaste {garment_piece} e toque {explore_end}"),
        ("e se quiser para passar rápido!", "e se quiser, passar rápido!"),
        ("obedecendo cada se quiser sussurrado", "obedecendo cada pedido sussurrado"),
        # 第二人称复数与第一人称混用
        ("dentro dos limites de vocês. Só a gente aqui",
         "dentro dos nossos limites. Só a gente aqui"),
        ("onde ninguém pode ouvir vocês se beijando.",
         "onde ninguém pode ouvir a gente se beijando."),
    ],
    "ko": [],
}


def repair_text(text: str, lang: str) -> str:
    prev = None
    for _ in range(4):
        if text == prev:
            break
        prev = text
        for pat, repl in RULES[lang]:
            text = text.replace(pat, repl)
    return text


def repair_node(node, lang: str):
    if isinstance(node, dict):
        return {k: repair_node(v, lang) for k, v in node.items()}
    if isinstance(node, list):
        return [repair_node(v, lang) for v in node]
    if isinstance(node, str):
        return repair_text(node, lang)
    return node


def main() -> int:
    total_changed = 0
    for lang in LANGS:
        changed = 0
        for path in sorted((ROOT / lang).glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            fixed = repair_node(data, lang)
            if fixed != data:
                path.write_text(json.dumps(fixed, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
                changed += 1
                total_changed += 1
        print(f"{lang}: {changed} files updated")
    print(f"TOTAL FILES UPDATED: {total_changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
