#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按语言独立重写 decks.json 中 16 个 v21 静态牌家族（592 张 × 7 语言）。

旧版 v21 卡由「动作动词 + 介词 + 身体槽」机械拼接，七语言均产生严重病句
（如 en "to slowly warming"、zh "用顺着…重点照顾"、ja "〜してされたい"、
ko "해주세요해주길"、es "use lame en tu el"、pt "quer sentir lamba"）。

本脚本：
  * 使用 v21_lexicon 的逐语言自然词条；
  * 每个家族每个语言有独立句式，不再强求跨语言逐题同构；
  * 按「正面/背面」分区约束槽位组合，消除「对视却摸后背」等空间冲突；
  * 只改 text，保留 id/tier/type/tags/durationSec 与全量牌数；
  * 幂等：重复执行结果完全一致。
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from v21_lexicon import BODY_GENDER, BODY_ZONE, LANGS, LEX, my_body, your_body

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "app" / "src" / "main" / "assets" / "content"

FAMILIES = (
    "ad_v21_t3d", "ad_v21_t3t", "ad_v21_t4d", "ad_v21_t4t",
    "dm_v21_t1", "dm_v21_t2", "dm_v21_t3", "dm_v21_t4",
    "ld_v21_t1", "ld_v21_t2", "ld_v21_t3",
    "sp_v21_t1c", "sp_v21_t1d", "sp_v21_t1t", "sp_v21_t2d", "sp_v21_t2t",
)

# ---------------------------------------------------------------------------
# 各语言、各家族的独立句式（{spot} 自带介词/助词，{body*} 已含物主与格）
# ---------------------------------------------------------------------------
T = {}

T["en"] = {
    "ad_v21_t3d": "Draw close {spot}: {style}. Focus {action} from {body_a} to {body_b}, following '{rule}' ({dur}s). {tail}",
    "ad_v21_t3t": "Be honest: in '{scene}', {spot}, how much do you want me to focus {action} on {body}? Describe it.",
    "ad_v21_t4d": "{spot}, hold this position — {pose}. Begin with {hand}, undo {clothing}, then focus {action} on {body} ({dur}s). {tail}",
    "ad_v21_t4t": "Midnight confession: if you gave up the lead {spot} — {pose} — which move on {body} would make you give in?",
    "dm_v21_t1": "Unwind after {daydream}, {spot}, sharing {action} on {body} while whispering about {whisper}.",
    "dm_v21_t2": "{spot}: {style}. Move from {body_a} to {body_b}, then {style2}.",
    "dm_v21_t3": "Play out '{scene}' {spot}: follow '{rule}' while the lead takes their time focusing {action} on {body}.",
    "dm_v21_t4": "Explore this position {spot} — {pose}. Begin with {hand}, undo {clothing}, and focus {action} toward {body}.",
    "ld_v21_t1": "Long-distance spark ({daydream}): on a call, whisper about {whisper} and choose a spot for next time: {spot}.",
    "ld_v21_t2": "Remote buildup: tell your partner on the call how you'd like to share {action} on {body} next time — {style}.",
    "ld_v21_t3": "Late-night voice dare: in a hush, narrate '{scene}', tracing from {body_a} to {body_b} (40s). {tail}",
    "sp_v21_t1c": "{spot}: {style}. Then focus {action} on {body} (30s) and share one detail you adore.",
    "sp_v21_t1d": "{spot}: {style}. Tease {body} with {action} (30s) while whispering about {whisper}.",
    "sp_v21_t1t": "About {whisper}: if we were alone at {daydream}, what secret thought would you confess first?",
    "sp_v21_t2d": "{spot}, follow '{rule}', and focus {action} from {body_a} to {body_b} (35s).",
    "sp_v21_t2t": "In a setting like {daydream}, what hidden fantasy around '{scene}' excites you most?",
}

T["zh"] = {
    "ad_v21_t3d": "{spot}，配合「{style}」，从{body_a}一路到{body_b}{action}，全程遵守「{rule}」（{dur} 秒）。{tail}",
    "ad_v21_t3t": "说实话：在「{scene}」里，{spot}，你有多想让我在{body}上{action}？说说细节。",
    "ad_v21_t4d": "{spot}，保持{pose}，{hand}，移开{clothing}，然后在{body}上{action}（{dur} 秒）。{tail}",
    "ad_v21_t4t": "午夜坦白：如果今晚{spot}，{pose}，你最想让我在{body}上做什么？",
    "dm_v21_t1": "{daydream}之后，{spot}，一边在{body}上{action}，一边低声聊「{whisper}」。",
    "dm_v21_t2": "{spot}，先「{style}」，从{body_a}到{body_b}慢慢升温；{style2}。",
    "dm_v21_t3": "代入「{scene}」，{spot}：遵守「{rule}」，由主导方在{body}上{action}。",
    "dm_v21_t4": "{spot}尝试{pose}，{hand}，移开{clothing}，再在{body}上{action}。",
    "ld_v21_t1": "异地连线（{daydream}）：打开语音或视频，轻声聊「{whisper}」，再约好下次{spot}见。",
    "ld_v21_t2": "远程升温：对着镜头告诉对方，下次见面想先「{style}」，再在{body}上{action}。",
    "ld_v21_t3": "深夜语音暗号：压低嗓音描述「{scene}」，细讲从{body_a}到{body_b}的路线（40 秒）。{tail}",
    "sp_v21_t1c": "{spot}，{style}，在{body}上{action}（30 秒），最后说一句让你心动的小细节。",
    "sp_v21_t1d": "{spot}，{style}；在{body}上{action}（30 秒），同时低声聊「{whisper}」。",
    "sp_v21_t1t": "关于「{whisper}」：如果我们在{daydream}独处，你此刻最想坦白什么？",
    "sp_v21_t2d": "{spot}，遵守「{rule}」，从{body_a}到{body_b}{action}（35 秒）。",
    "sp_v21_t2t": "在{daydream}这种氛围里，关于「{scene}」，你心里藏得最深的幻想是什么？",
}

T["zh_tw"] = {
    "ad_v21_t3d": "{spot}，配合「{style}」，從{body_a}一路到{body_b}{action}，全程遵守「{rule}」（{dur} 秒）。{tail}",
    "ad_v21_t3t": "說實話：在「{scene}」裡，{spot}，你有多想讓我在{body}上{action}？說說細節。",
    "ad_v21_t4d": "{spot}，保持{pose}，{hand}，移開{clothing}，然後在{body}上{action}（{dur} 秒）。{tail}",
    "ad_v21_t4t": "午夜坦白：如果今晚{spot}，{pose}，你最想讓我在{body}上做什麼？",
    "dm_v21_t1": "{daydream}之後，{spot}，一邊在{body}上{action}，一邊低聲聊「{whisper}」。",
    "dm_v21_t2": "{spot}，先「{style}」，從{body_a}到{body_b}慢慢升溫；{style2}。",
    "dm_v21_t3": "代入「{scene}」，{spot}：遵守「{rule}」，由主導方在{body}上{action}。",
    "dm_v21_t4": "{spot}嘗試{pose}，{hand}，移開{clothing}，再在{body}上{action}。",
    "ld_v21_t1": "異地連線（{daydream}）：打開語音或視頻，輕聲聊「{whisper}」，再約好下次{spot}見。",
    "ld_v21_t2": "遠端升溫：對著鏡頭告訴對方，下次見面想先「{style}」，再在{body}上{action}。",
    "ld_v21_t3": "深夜語音暗號：壓低嗓音描述「{scene}」，細講從{body_a}到{body_b}的路線（40 秒）。{tail}",
    "sp_v21_t1c": "{spot}，{style}，在{body}上{action}（30 秒），最後說一句讓你心動的小細節。",
    "sp_v21_t1d": "{spot}，{style}；在{body}上{action}（30 秒），同時低聲聊「{whisper}」。",
    "sp_v21_t1t": "關於「{whisper}」：如果我們在{daydream}獨處，你此刻最想坦白什麼？",
    "sp_v21_t2d": "{spot}，遵守「{rule}」，從{body_a}到{body_b}{action}（35 秒）。",
    "sp_v21_t2t": "在{daydream}這種氛圍裡，關於「{scene}」，你心裡藏得最深的幻想是什麼？",
}

T["ja"] = {
    "ad_v21_t3d": "{spot}、{style}、{body_from}{body_to}へ{action}。ルールは『{rule}』（{dur}秒）。{tail}",
    "ad_v21_t3t": "本音で聞くね。「{scene}」のとき、{spot}{body_o}{action}、どのくらい望んでいる？具体的に教えて。",
    "ad_v21_t4d": "{spot}{pose}、{hand}、{clothing}を整えてから、{body_o}{action}（{dur}秒）。{tail}",
    "ad_v21_t4t": "真夜中の告白：{spot}{pose}、主導権を委ねたら、{body_o}どんな触れ方に一番弱い？",
    "dm_v21_t1": "{daydream}の余韻のまま{spot}、{body_o}{action}、『{whisper}』をささやき合う夜。",
    "dm_v21_t2": "{spot}{style}、{body_from}{body_to}へ少しずつ高めて。{style2}。",
    "dm_v21_t3": "「{scene}」を演じよう。{spot}『{rule}』を守りながら、{body_o}{action}。",
    "dm_v21_t4": "{spot}{pose}、{hand}、{clothing}を整え、{body_o}{action}。",
    "ld_v21_t1": "遠距離スパーク（{daydream}）：通話で「{whisper}」をささやき、次に{spot}会う約束をして。",
    "ld_v21_t2": "リモート予告：{style}。次に会ったら{body_o}{action}ほしいと、通話で伝えて。",
    "ld_v21_t3": "深夜ボイス指令：声を潜めて「{scene}」を実況し、{body_from}{body_to}へ巡る流れを囁いて（40秒）。{tail}",
    "sp_v21_t1c": "{spot}{style}。{body_o}{action}（30秒）。最後に好きな所を一つ囁いて。",
    "sp_v21_t1d": "{spot}{style}。「{whisper}」をささやきながら{body_o}{action}（30秒）。",
    "sp_v21_t1t": "「{whisper}」について。{daydream}で二人きりなら、今いちばん伝えたい本音は？",
    "sp_v21_t2d": "{spot}『{rule}』を守り、{body_from}{body_to}へ{action}（35秒）。",
    "sp_v21_t2t": "{daydream}のようなムードで、「{scene}」について密かに憧れる展開は？",
}

T["ko"] = {
    "ad_v21_t3d": "{spot} {style}, {body_from} {body_to} {action}. 규칙은 '{rule}' ({dur}초). {tail}",
    "ad_v21_t3t": "솔직히 말해줘. '{scene}' 상황에서 {spot}, {body_loc} {action} — 그게 얼마나 보고 싶어? 구체적으로 들려줘.",
    "ad_v21_t4d": "{spot} {pose}, {hand}, {clothing}{cl_p} 풀고 나서 {body_loc} {action} ({dur}초). {tail}",
    "ad_v21_t4t": "자정의 고백: {spot} {pose}, 주도권을 맡긴다면, {body}에 대한 어떤 손길에 가장 약해질까?",
    "dm_v21_t1": "{daydream} 여운 그대로 {spot}, {body_loc} {action}. '{whisper}' 이야기를 속삭이는 밤.",
    "dm_v21_t2": "{spot} {style}로 시작해 {body_from} {body_to} 천천히 달아올라요. {style2}.",
    "dm_v21_t3": "'{scene}'을 연기해요. {spot} '{rule}'대로 하며 {body_loc} {action}.",
    "dm_v21_t4": "{spot} {pose}, {hand}, {clothing}{cl_p} 풀고 {body_loc} {action}.",
    "ld_v21_t1": "장거리 스파크({daydream}): 통화로 '{whisper}'을 속삭이고, 다음에 {spot} 만나기로 약속해.",
    "ld_v21_t2": "원격 예고: {style}. 다음 만남에서 {body_loc} {action} — 통화로 전해줘.",
    "ld_v21_t3": "심야 보이스 미션: 낮은 목소리로 '{scene}'을 들려주며 {body_from} {body_to} 흐름을 묘사해(40초). {tail}",
    "sp_v21_t1c": "{spot} {style}. {body_loc} {action}(30초). 마음에 든 점 하나를 말해줘.",
    "sp_v21_t1d": "{spot} {style}. '{whisper}'을 속삭이며 {body_loc} {action}(30초).",
    "sp_v21_t1t": "'{whisper}'에 대해: {daydream}에서 단둘이 있다면 지금 가장 먼저 고백하고 싶은 속마음은?",
    "sp_v21_t2d": "{spot} '{rule}'대로 하며 {body_from} {body_to} {action}(35초).",
    "sp_v21_t2t": "{daydream} 같은 분위기에서 '{scene}'과 관련해 몰래 그려본 장면이 있다면?",
}

T["es"] = {
    "ad_v21_t3d": "{spot}, combina {style} y centra {action} desde {body} hasta {body_b}, siguiendo '{rule}' ({dur}s). {tail}",
    "ad_v21_t3t": "Con sinceridad: en '{scene}', {spot}, ¿cuánto quieres que te dedique {action} en {body}? Cuéntame los detalles.",
    "ad_v21_t4d": "{spot}, {pose}. {hand}; desabrocha {clothing} y dedica {action} a {body} ({dur}s). {tail}",
    "ad_v21_t4t": "Confesión de medianoche: si te abandonaras a mi ritmo {spot}, {pose}, ¿qué gesto en {body} te haría ceder?",
    "dm_v21_t1": "Tras {daydream}, {spot}, compartimos {action} en {body} mientras susurramos sobre {whisper}.",
    "dm_v21_t2": "{spot}, {style}. Sube el pulso desde {body} hasta {body_b}; {style2}.",
    "dm_v21_t3": "Vive '{scene}' {spot}: sigue '{rule}' mientras quien guía dedica {action} a {body} sin prisa.",
    "dm_v21_t4": "{spot}, {pose}. {hand}; desabrocha {clothing} y dedica {action} a {body}.",
    "ld_v21_t1": "Chispa a distancia ({daydream}): en llamada, susurra sobre {whisper} y elige dónde encontrarnos la próxima vez: {spot}.",
    "ld_v21_t2": "Preparación remota: cuéntame en la llamada cómo te gustaría recibir {action} en {body} la próxima vez — {style}.",
    "ld_v21_t3": "Reto de voz nocturno: en voz baja, narra '{scene}' y describe el recorrido de {body} a {body_b} (40s). {tail}",
    "sp_v21_t1c": "{spot}: {style}. Después dedica {action} a {body} (30s) y dime un detalle que te encanta de mí.",
    "sp_v21_t1d": "{spot}, {style}; susurra sobre {whisper} mientras dedicas {action} a {body} (30s).",
    "sp_v21_t1t": "Sobre {whisper}: si estuviéramos a solas en {daydream}, ¿qué confesarías primero?",
    "sp_v21_t2d": "{spot}, sigue '{rule}' y dedica {action} desde {body} hasta {body_b} (35s).",
    "sp_v21_t2t": "En un ambiente como {daydream}, ¿qué fantasía secreta sobre '{scene}' te acelera más el pulso?",
}

T["pt"] = {
    "ad_v21_t3d": "{spot}, combine {style} e faça {action} {body_from} {body_to}, seguindo '{rule}' ({dur}s). {tail}",
    "ad_v21_t3t": "Sem filtro: em '{scene}', {spot}, o quanto você quer que eu faça {action} {body}? Descreva os detalhes.",
    "ad_v21_t4d": "{spot}, {pose}. {hand}; abra {clothing} e faça {action} {body} ({dur}s). {tail}",
    "ad_v21_t4t": "Confissão da madrugada: se você entregasse a liderança {spot}, {pose}, qual gesto {body} faria você ceder?",
    "dm_v21_t1": "Depois de {daydream}, {spot}, dividimos {action} {body} enquanto sussurramos sobre {whisper}.",
    "dm_v21_t2": "{spot}, {style}. Suba o clima {body_from} {body_to}; {style2}.",
    "dm_v21_t3": "Viva '{scene}' {spot}: siga '{rule}' enquanto quem lidera faz {action} {body} sem pressa.",
    "dm_v21_t4": "{spot}, {pose}. {hand}; abra {clothing} e faça {action} {body}.",
    "ld_v21_t1": "Faísca à distância ({daydream}): na chamada, sussurre sobre {whisper} e escolha onde nos encontraremos da próxima vez: {spot}.",
    "ld_v21_t2": "Clima remoto: conte na chamada como gostaria de receber {action} {body} na próxima vez — {style}.",
    "ld_v21_t3": "Desafio de voz da madrugada: em voz baixa, narre '{scene}' e descreva o caminho {body_from} {body_to} (40s). {tail}",
    "sp_v21_t1c": "{spot}: {style}. Depois faça {action} {body} (30s) e me diga um detalhe que você adora em mim.",
    "sp_v21_t1d": "{spot}, {style}; sussurre sobre {whisper} enquanto faz {action} {body} (30s).",
    "sp_v21_t1t": "Sobre {whisper}: se estivéssemos a sós em {daydream}, qual segredo você confessaria primeiro?",
    "sp_v21_t2d": "{spot}, siga '{rule}' e faça {action} {body_from} {body_to} (35s).",
    "sp_v21_t2t": "Num clima como {daydream}, qual fantasia ligada a '{scene}' acelera mais o seu coração?",
}

# ---------------------------------------------------------------------------
# 槽位形态与空间约束
# ---------------------------------------------------------------------------
EYE_RULES = {"eye_hold", "pause_1cm"}
EYE_STYLES = {"eye_contact", "hover_1cm"}
FACE_POSES = {"face_to_face", "kneeling", "chin_tilted"}


def ko_obj_particle(word: str) -> str:
    """韩语宾格助词을/를：按末字是否有收音判定。"""
    last = word[-1]
    code = ord(last) - 0xAC00
    if 0 <= code <= 11171:
        return "을" if code % 28 != 0 else "를"
    return "을"


def body_forms(lang: str, key: str) -> dict:
    """按语言返回身体槽在不同句法位置上的形态。"""
    noun = LEX["BODY"][key][lang]
    if lang in ("en", "zh", "zh_tw"):
        b = your_body(lang, key)
        return {"base": b, "o": b, "from": b, "to": b, "to_bare": b}
    if lang == "ja":
        return {
            "base": "あなたの" + noun,
            "o": "あなたの" + noun + "を",
            "from": "あなたの" + noun + "から",
            "to": "あなたの" + noun,
            "to_bare": noun,
        }
    if lang == "ko":
        return {
            "base": "네 " + noun,
            "o": "네 " + noun,
            "loc": "네 " + noun + "에",
            "from": "네 " + noun + "에서",
            "to": "네 " + noun + "에",
            "to_bare": noun + "까지",
        }
    if lang == "es":
        b = "tu " + noun
        return {"base": b, "o": b, "from": b, "to": b, "to_bare": b}
    if lang == "pt":
        art = "sua " if BODY_GENDER[key] == "f" else "seu "
        loc = ("na " if BODY_GENDER[key] == "f" else "no ") + art + noun
        frm = ("da " if BODY_GENDER[key] == "f" else "do ") + art + noun
        return {"base": loc, "o": loc, "from": frm, "to": "até " + art + noun, "to_bare": art + noun}
    raise ValueError(lang)


def slot_values(cat: str, lang: str) -> list:
    return [v[lang] for v in LEX[cat].values()]


def cap_first(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def zone_ok_pair(a: str, b: str) -> bool:
    za, zb = BODY_ZONE[a], BODY_ZONE[b]
    if za == "B" or zb == "B":
        return za == zb  # 背面只与背面连线，避免正面→背面穿越
    return True


def pick_body_pair(rng: random.Random, eye_needed: bool = False) -> tuple:
    keys = list(BODY_ZONE)
    for _ in range(200):
        a = rng.choice(keys)
        b = rng.choice(keys)
        if a == b or not zone_ok_pair(a, b):
            continue
        if eye_needed and (BODY_ZONE[a] == "B" or BODY_ZONE[b] == "B"):
            continue
        return a, b
    return "collarbone", "jaw"


def pick_body(rng: random.Random, front_only: bool = False) -> str:
    keys = [k for k, z in BODY_ZONE.items() if not front_only or z != "B"]
    return rng.choice(keys)


def pick_style(rng: random.Random, front_only: bool = False) -> str:
    excluded = EYE_STYLES if front_only else set()
    keys = [k for k in LEX["STYLE"] if k not in excluded]
    return rng.choice(keys)


def pick_rule(rng: random.Random, front_only: bool = False) -> str:
    keys = [k for k in LEX["RULE"] if not (front_only and k in EYE_RULES)]
    return rng.choice(keys)


def pick_pose(rng: random.Random) -> str:
    return rng.choice(list(LEX["POSE"]))


def render(lang: str, fam: str, idx: int) -> str:
    """按家族与序号确定性地生成一条自然文案（相同 idx 跨语言语义一致）。"""
    rng = random.Random(f"{fam}:{idx}:velvet-v21")
    p = {"dur": "45" if fam == "ad_v21_t3d" else "50"}
    p["spot"] = LEX["SPOT"][rng.choice(list(LEX["SPOT"]))][lang]
    p["scene"] = LEX["SCENE"][rng.choice(list(LEX["SCENE"]))][lang]
    p["daydream"] = LEX["DAYDREAM"][rng.choice(list(LEX["DAYDREAM"]))][lang]
    p["whisper"] = LEX["WHISPER"][rng.choice(list(LEX["WHISPER"]))][lang]
    p["tail"] = LEX["TAIL"][rng.choice(list(LEX["TAIL"]))][lang]
    p["hand"] = LEX["HAND"][rng.choice(list(LEX["HAND"]))][lang]
    p["clothing"] = LEX["CLOTHING"][rng.choice(list(LEX["CLOTHING"]))][lang]
    p["cl_p"] = ko_obj_particle(p["clothing"]) if lang == "ko" else ""
    p["action"] = LEX["ACTION"][rng.choice(list(LEX["ACTION"]))][lang]
    p["style"] = LEX["STYLE"][pick_style(rng)][lang]
    s2 = pick_style(rng)
    while LEX["STYLE"][s2][lang] == p["style"]:
        s2 = pick_style(rng)
    p["style2"] = LEX["STYLE"][s2][lang]
    p["rule"] = LEX["RULE"][pick_rule(rng)][lang]
    p["pose"] = LEX["POSE"][pick_pose(rng)][lang]

    # 空间一致性：对视/正面姿势时只允许正面身体区
    front_pose = fam in ("ad_v21_t4d", "ad_v21_t4t", "dm_v21_t4") and p["pose"] in [
        LEX["POSE"][k][lang] for k in FACE_POSES
    ]
    eye_style = p["style"] in [LEX["STYLE"][k][lang] for k in EYE_STYLES]
    eye_style2 = p["style2"] in [LEX["STYLE"][k][lang] for k in EYE_STYLES]
    one_hand_eye = p["hand"] == LEX["HAND"]["one_hand_eye_contact"][lang]
    eye_needed = front_pose or eye_style or one_hand_eye or (fam == "dm_v21_t2" and eye_style2)

    two_body = fam in ("ad_v21_t3d", "dm_v21_t2", "ld_v21_t3", "sp_v21_t2d")
    if two_body:
        a, b = pick_body_pair(rng, eye_needed=eye_needed)
        if lang in ("ja", "ko", "pt"):
            p["body_a"] = body_forms(lang, a)["from"]
            p["body_b"] = body_forms(lang, b)["to_bare" if lang in ("ja", "ko") else "to"]
        else:
            p["body_a"] = body_forms(lang, a)["base"]
            p["body_b"] = body_forms(lang, b)["base"]
        # 若规则含对视且涉及背面，重新选非对视规则
        if (BODY_ZONE[a] == "B" or BODY_ZONE[b] == "B") and p["rule"] in [
            LEX["RULE"][k][lang] for k in EYE_RULES
        ]:
            p["rule"] = LEX["RULE"][pick_rule(rng, front_only=True)][lang]

    body_key = pick_body(rng, front_only=eye_needed)
    forms = body_forms(lang, body_key)
    p["body"] = forms["base"]
    p["body_o"] = forms["o"]
    p["body_loc"] = forms.get("loc", forms["base"])
    p["body_from"] = forms["from"]
    if not two_body:
        p["body_a"] = forms["from"]
        p["body_b"] = forms["to_bare" if lang in ("ja", "ko") else ("to" if lang == "pt" else "base")]
    p["body_to"] = p["body_b"]

    if lang in ("es", "pt") and fam in ("ad_v21_t4d", "dm_v21_t4"):
        p["hand"] = cap_first(p["hand"])

    text = T[lang][fam].format(**p)
    text = re.sub(r"\s{2,}", " ", text).strip()
    if lang in ("en", "es", "pt") and T[lang][fam].startswith("{spot}"):
        text = cap_first(text)
    return text


def build_for_lang(lang: str) -> int:
    path = CONTENT / lang / "decks.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    for deck in data["decks"]:
        for card in deck["cards"]:
            m = re.match(r"^([a-z]+_v21_[a-z0-9]+)_(\d+)$", card["id"])
            if not m or m.group(1) not in FAMILIES:
                continue
            fam, idx = m.group(1), int(m.group(2))
            new_text = render(lang, fam, idx)
            if card["text"] != new_text:
                card["text"] = new_text
                changed += 1
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return changed


def main() -> int:
    total = 0
    for lang in LANGS:
        n = build_for_lang(lang)
        total += n
        print(f"[v21] {lang}: {n} 条已更新")
    print(f"[v21] 合计 {total} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
