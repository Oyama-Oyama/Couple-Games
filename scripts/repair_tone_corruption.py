#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""幂等修复：全局降调替换 campaign 遗留的七语言语法损坏。

所有规则均按各语言自身语法独立编写，不做跨语言直译；规则顺序遵循
「长短语优先 → 短碎片兜底」，修复后由 scan_tone_corruption.py 验收。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "content"
LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "pt")

# (regex, replacement) — 由长到短，全部来自真实语料逐条核验
RULES: dict[str, list[tuple[str, str]]] = {
    "zh": [
        # P3-OBEY：「给我 / 必须」被整体替换成「愿意的话就」
        ("完全交愿意的话就掌控", "完全交给我掌控"),
        ("交愿意的话就掌控", "把节奏交给我掌控"),
        ("交愿意的话就来处理", "交给我来处理"),
        ("交愿意的话就揉揉", "交给我揉揉"),
        ("把一切交愿意的话就", "把一切交给我"),
        ("交愿意的话就吧", "交给我吧"),
        ("交愿意的话就按着", "交给我按着"),
        ("「把手愿意的话就…」", "「把手给我…」"),
        ("「把手愿意的话就～」", "「把手给我～」"),
        ("把微醺的味道悄悄渡愿意的话就", "把微醺的味道悄悄渡给我"),
        ("把香气渡愿意的话就", "把香气渡给我"),
        ("把微醺的味道分享愿意的话就", "把微醺的味道分享给我"),
        ("立刻把炸弹丢愿意的话就", "立刻把炸弹丢给我"),
        ("你最想愿意的话就们的深夜约会", "你最想给我们的深夜约会"),
        ("私密信息愿意的话就～", "私密信息给我～"),
        ("愿意的话就录一段 30 秒语音", "录一段 30 秒语音"),
        ("45 秒愿意的话就多对视一会儿视线", "45 秒，多对视一会儿"),
        ("眼神愿意的话就多对视一会儿", "眼神多停留一会儿"),
        ("视线全程愿意的话就多对视一会儿（45 秒）", "视线全程保持对视（45 秒）"),
        ("再抬头愿意的话就一个带着酒香的绵长的吻", "再抬头送上一个带着酒香的绵长之吻"),
        ("「说个秘密幻想愿意的话就听～」", "「说个秘密幻想给我听～」"),
        ("「偷偷说愿意的话就听…」", "「偷偷说给我听…」"),
        ("「小声说愿意的话就听…」", "「小声说给我听…」"),
        ("「只准演愿意的话就一个人看～」", "「只准演给我一个人看～」"),
        ("乖乖愿意的话就完就奖励", "乖乖照做就奖励"),
        ("对方愿意的话就严格遵守", "双方同意后请遵守"),
        # E-A2 / S-* 槽位替换造成的重复与词性错乱
        ("轻温柔的吻后再绵长绵长的吻", "先轻轻一吻，再缓缓缠绵"),
        ("温柔慢温柔的吻、轻轻轻轻停住，留下一个吻", "温柔的慢吻、轻轻停住，留下一个吻"),
        ("绵长绵长的吻", "绵长的吻"),
        ("轻轻轻轻停住", "轻轻停住"),
        ("轻轻轻轻握住", "轻轻握住"),
        ("轻轻轻", "轻轻"),
        ("温柔轻轻握住掌控", "温柔地握住"),
        ("温柔的吻出", "温柔地吻出"),
        ("温柔的吻净", "温柔地吻净"),
        ("温柔的吻干", "温柔地吻干"),
        ("温柔的吻到", "温柔地吻到"),
        ("温柔的吻我一下", "温柔地吻我一下"),
        ("温柔的吻耳后", "温柔地吻过耳后"),
        ("温柔的吻于", "温柔地吻过"),
        ("轻温柔的吻", "温柔的吻"),
        ("慢温柔的吻", "缓缓吻过"),
        ("落下让人喘不过气的绵长的吻", "落下让人喘不过气的绵长一吻"),
        ("绵长的吻于", "绵长一吻于"),
        ("用滚烫唇舌细细气息轻轻拂过干净", "用滚烫唇舌细细拂净"),
        ("缓慢而彻底地气息轻轻拂过干净", "缓慢而彻底地拂净"),
        ("彻底气息轻轻拂过干净", "彻底拂净"),
        ("彻底地气息轻轻拂过干净", "彻底地拂净"),
        ("顺着极慢的气息轻轻拂过", "极慢地轻轻拂过"),
        ("用温热气息轻轻拂过", "用温热的气息轻轻拂过"),
        ("用呼吸沿着和温热呼吸沿着颈侧一路慢温柔的吻滑向锁骨",
         "用温热呼吸沿着颈侧一路缓缓滑向锁骨"),
        ("用呼吸沿着沿着", "用呼吸沿着"),
        ("用呼吸沿着从", "用呼吸从"),
        ("用呼吸沿着和嘴唇专门攻陷", "用呼吸和嘴唇专门攻陷"),
        ("用呼吸沿着与唇瓣从指尖一路慢温柔的吻亲吻至",
         "用呼吸与唇瓣从指尖一路缓缓亲吻至"),
        ("用呼吸沿着彻底气息轻轻拂过干净", "用呼吸彻底拂净"),
        ("用呼吸沿着挑逗唇齿绵长的吻", "用呼吸与绵长的吻挑逗唇齿"),
        ("轻轻握住先别动肆意温柔的吻咬", "轻轻握住，先别动，任由温柔的吻与轻咬"),
        ("用「先轻轻握住手，再慢慢落下一个温柔的吻」",
         "先轻轻握住手，再慢慢落下一个温柔的吻，"),
        ("用「先轻轻握一下手，再慢慢落下温柔的吻」",
         "先轻轻握一下手，再慢慢落下温柔的吻，"),
        ("先「先轻轻握一下手，再慢慢落下温柔的吻」",
         "先轻轻握一下手，再慢慢落下温柔的吻，"),
        ("全程不出声试试", "全程不出声"),
        ("忍住不出声试试", "忍住不出声"),
        ("面对面面对面靠近坐着", "面对面靠近坐着"),
        ("面对面面对面", "面对面"),
        ("邀请先别急着回吻\\|温柔配合、不必事事顺从",
         "先别急着回吻，温柔配合、不必事事顺从"),
        # 第二轮：长上下文补全
        (r"(?:先别急着回吻，){2,}温柔配合、不必事事顺从\|(?:先别急着回吻，){2,}温柔配合、不必事事顺从。",
         "先别急着回吻，温柔配合、不必事事顺从。"),
        ("用呼吸从对方手腕内侧或颈侧缓慢气息轻轻拂过至锁骨",
         "用呼吸从对方手腕内侧或颈侧缓缓拂至锁骨"),
        ("低头慢慢气息轻轻拂过干净", "低头慢慢拂净"),
        ("用呼吸沿着彻底拂净", "用呼吸彻底拂净"),
        ("缓慢气息轻轻拂过加亲吻", "缓缓拂过并亲吻"),
        ("完全交愿意的话就，", "完全交给我，"),
        ("温柔温柔的吻", "温柔的吻"),
        ("轻轻握住不松手", "轻轻握住不放"),
        ("用呼吸沿着伴侣的颈侧或手腕内侧飞快温柔的吻一下",
         "用呼吸沿着伴侣的颈侧或手腕内侧飞快吻一下"),
        ("用呼吸沿着与唇瓣从指尖一路缓缓吻过亲吻至",
         "用呼吸与唇瓣从指尖一路缓缓亲吻至"),
        ("轻轻握住先别动、任由对方撩拨的人", "轻轻握住、任由对方撩拨的人"),
        ("30 秒愿意的话就多对视一会儿视线", "30 秒，多对视一会儿"),
        ("用呼吸沿着和温热呼吸沿着颈侧一路缓缓吻过滑向锁骨",
         "用温热呼吸沿着颈侧一路缓缓滑向锁骨"),
        ("放松交愿意的话就…", "放松交给我…"),
    ],
    "ja": [
        ("息を沿わせて綺麗に息をそっと寄せて取って", "息をそっと寄せて綺麗に拭い取って"),
        ("息を沿わせてじらすように息をそっと寄せて", "息をそっと寄せてじらすように"),
        ("息を沿わせてねっとり息をそっと寄せてる", "息をそっと寄せてねっとり愛でる"),
        ("熱い吐息と息を沿わせてじらすように息をそっと寄せて",
         "熱い吐息をそっと寄せてじらすように"),
        ("喉元のくぼみから息を沿わせてじらすように息をそっと寄せてと囁きを交互に楽しむ",
         "喉元のくぼみから息をそっと寄せてと囁きを交互に楽しむ"),
        ("息を沿わせてじらすように息をそっと寄せてと囁きを交互に楽しむ",
         "息をそっと寄せてと囁きを交互に楽しむ"),
        ("熱い唇と息で丁寧に息をそっと寄せてとる", "熱い唇と息で丁寧に拭い取る"),
        ("きれいに息をそっと寄せて取って", "きれいに息で拭い取って"),
        ("息をそっと寄せて取ってからキスして", "息で拭い取ってからキスして"),
        ("鎖骨に一滴お酒を垂らして息をそっと寄せて取られる",
         "鎖骨に一滴お酒を垂らして息で拭い取られる"),
        ("軽いやさしいキスと息をそっと寄せてる仕草", "軽いやさしいキスと息をそっと寄せる仕草"),
        ("湿った息を沿わせてゆっくりなぞってを交互に",
         "湿った息をゆっくりなぞりながら囁きを交互に"),
        ("湿った息を沿わせてゆっくりなぞってと囁きを交互に楽しむ",
         "湿った息でゆっくりなぞりながら囁きを交互に楽しむ"),
        ("湿った息を沿わせてゆっくりなぞって", "湿った息でゆっくりなぞって"),
        ("湿った息を沿わせてゆっくりなぞりながら", "湿った息でゆっくりなぞりながら"),
        ("熱い吐息と息を沿わせて", "熱い吐息と息をそっと寄せて"),
        ("キスと息を沿わせて", "キスと息をそっと寄せて"),
        ("息を沿わせてねっとり息をそっと寄せてる", "息をそっと寄せてねっとり愛でる"),
        ("下唇を息む", "下唇を噛む"),
        ("なぞってを交互に", "なぞりながら交互に"),
    ],
    "ko": [
        ("숨결을 따라 남김없이 숨을 살짝 스치게 해은 뒤",
         "숨결로 남김없이 스친 뒤"),
        ("숨결을 따라 깨끗이 숨을 살짝 스치게 해내세요",
         "숨결로 깨끗이 스쳐내세요"),
        ("숨결을 따라 천천히 숨을 살짝 스치게 해주세요하고 싶었던",
         "숨결을 천천히 스치고 싶었던"),
        ("숨결을 따라 천천히 숨을 살짝 스치게 해주세요로",
         "숨결을 천천히 스치는 것으로"),
        ("숨결을 따라 천천히 숨을 살짝 스치게 해주세요 번갈아",
         "숨결을 천천히 스치고 귓속말을 번갈아"),
        ("숨결을 따라 천천히 숨을 살짝 스치게 해주세요",
         "숨결을 천천히 스쳐 주세요"),
        ("숨결을 따라 25초간 천천히 숨을 살짝 스치게 해주세요",
         "숨결로 25초간 천천히 스쳐 주세요"),
        ("숨결을 따라 25초간 천천히 숨을 살짝 스치게 해",
         "숨결로 25초간 천천히 스치게 해"),
        ("숨결을 따라 천천히 숨을 살짝 스치게 해",
         "숨결을 천천히 스치게 해"),
        ("숨결을 따라 깔끔히 음미", "숨결로 깔끔히 음미"),
        ("숨결을 따라 부드럽게 달래기", "숨결로 부드럽게 달래기"),
        ("숨결을 따라 선을 그려주세요", "숨결로 선을 그려 주세요"),
        ("숨결을 따라만 애태우기", "숨결로만 애태우기"),
        ("숨결과 숨결을 따라", "뜨거운 숨결과"),
        ("숨을 살짝 스치게 해기", "숨을 살짝 스치기"),
        ("숨을 살짝 스치게 해되", "숨을 살짝 스치되"),
        ("숨을 살짝 스치게 해으며", "숨을 살짝 스치며"),
        ("숨을 살짝 스치게 해음", "숨을 살짝 스침"),
        ("숨을 살짝 스치게 해은", "숨을 살짝 스친"),
        ("숨을 살짝 스치게 해주세요", "숨을 살짝 스쳐 주세요"),
        ("숨을 살짝 스치게 해", "숨을 살짝 스치게"),
    ],
    "es": [
        ("beso suave juguetón calmado al instante con el aliento lenta",
         "un beso suave y un aliento cálido"),
        ("con el aliento lenta", "con el aliento lento"),
        ("dejar que el aliento roz Clav.", "el aliento cálido en la clavícula"),
        ("dejar que el aliento roz despacio y húmedo",
         "el aliento cálido que roza despacio"),
        ("dejar que el aliento roz,", "el aliento cálido,"),
        ("y si quieres Pasar al instante", "y pasar enseguida"),
        ("y si quieres Pasar!", "y pasa enseguida!"),
        ("y si quieres pasar enseguida!", "y pasa enseguida!"),
        ("de entrega total: si quieres cada caricia", "de entrega total: cada caricia"),
        ("el otro si quieres con una sonrisa", "el otro con una sonrisa"),
        ("Frente al espejo, si quieres 'alterna", "Frente al espejo, 'alterna"),
        ("En el rincón del sofá, si quieres 'susurra", "En el rincón del sofá, 'susurra"),
        ("En la encimera de la cocina, si quieres 'alterna",
         "En la encimera de la cocina, 'alterna"),
    ],
    "pt": [
        ("um se quiser leve de dedos e um beijo terno",
         "um toque leve de dedos e um beijo terno"),
        ("Mantenha o se quiser trocando sussurros",
         "Mantenha o contato trocando sussurros"),
        ("guiados só por se quiser e sussurros",
         "guiados só pelo tato e pelos sussurros"),
        ("explorando só no se quiser", "explorando só pelo tato"),
        ("Qual tipo de abraço ou se quiser apaga",
         "Qual tipo de abraço ou toque apaga"),
        ("luz, música, ritmo e se quiser.", "luz, música, ritmo e toque."),
        ("se quiser cada se quiser sussurrado", "cada carícia sussurrada"),
        ("qual se quiser exato faz você perder a linha",
         "qual toque exato faz você perder a linha"),
        ("Qual se quiser te deixa", "Qual toque te deixa"),
        ("calmada logo pela o calor do hálito lenta",
         "acalmada logo pelo calor do hálito lento"),
        ("com ar quente, o calor do hálito lenta",
         "com ar quente, o calor do hálito lento"),
        ("Teste da o calor do hálito Vendado", "Teste do hálito vendado"),
        ("Círculos lentos o calor do hálito", "Círculos lentos de calor do hálito"),
    ],
    "en": [
        ("gentle soft kisses", "gentle kisses"),
        ("light soft kisses", "soft kisses"),
        ("soft soft kiss", "soft kiss"),
        ("Blindfold soft kiss Test", "Blindfold Soft Kiss Test"),
        ("trade slow softly caress", "trade slow, soft caresses"),
        ("giving slow softly caress", "giving slow, soft caresses"),
        ("slow softly caress", "slow, soft caresses"),
        ("softly caress on inner forearm", "soft caresses on the inner forearm"),
        ("kiss your partner's earlobe and trail slow warm breaths",
         "Kiss your partner's earlobe and trail slow warm breaths"),
        ("playful dare Dare:", "Playful dare:"),
        ("sitting close, face to face your partner's lap",
         "Sitting close, face to face, resting on your partner's lap"),
        ("caress-and-soothe contrast: deliver two playful caress at your partner's chosen intensity",
         "Caress-and-soothe contrast: deliver two playful caresses at your partner's chosen intensity"),
        ("sitting close, face to face lap kissing session",
         "Sitting close, face to face, a lap-kissing session"),
        ("loosen your partner using ONLY your lips and teeth",
         "Loosen your partner using ONLY your lips and teeth"),
        ("sitting close, face to face face-to-face without breaking eye contact, swaying close through unhurried unhurried, lingering kisses",
         "Sitting close, face to face without breaking eye contact, swaying close through unhurried, lingering kisses"),
        ("loosen each other's shirt with one hand only",
         "Loosen each other's shirt with one hand only"),
        ("loosen your partner using only lips, teeth, and hot breath",
         "Loosen your partner using only lips, teeth, and hot breath"),
    ],
}


def add_tw_rules() -> None:
    """由简体规则派生繁中规则（仅转换规则中用到的字符，避免繁简混排）。"""
    mapping = str.maketrans({
        "给": "給", "们": "們", "节": "節", "奏": "奏", "递": "遞", "净": "淨",
        "轻": "輕", "缓": "緩", "绵": "綿", "长": "長", "干": "乾", "顺": "順",
        "着": "著", "与": "與", "从": "從", "温": "溫", "彻": "徹", "试": "試",
        "声": "聲", "对": "對", "邀": "邀", "请": "請", "别": "別", "奖": "獎",
        "励": "勵", "厉": "厲", "害": "害", "面": "面", "后": "後", "发": "發",
        "现": "現", "说": "說", "听": "聽", "录": "錄", "场": "場", "约": "約",
        "会": "會", "时": "時", "个": "個", "这": "這", "虽": "雖", "觉": "覺",
        "得": "得", "么": "麼", "为": "為", "什": "什", "样": "樣", "么": "麼",
        "湿": "濕", "压": "壓", "点": "點", "发": "發", "丝": "絲", "带": "帶",
        "悬": "懸", "停": "停", "留": "留", "吻": "吻", "咬": "咬", "叫": "叫",
        "让": "讓", "被": "被", "将": "將", "严": "嚴", "格": "格", "遵": "遵",
        "守": "守", "双": "雙", "方": "方", "同": "同", "意": "意", "按": "按",
        "照": "照", "做": "做", "乖": "乖", "在": "在", "全": "全", "程": "程",
        "不": "不", "出": "出", "忍": "忍", "住": "住", "面": "面", "靠": "靠",
        "近": "近", "坐": "坐", "首": "首", "先": "先", "落": "落", "下": "下",
        "一": "一", "再": "再", "慢": "慢", "握": "握", "手": "手", "把": "把",
        "我": "我", "你": "你", "伴": "伴", "侣": "侶", "的": "的", "腰": "腰",
        "锁": "鎖", "骨": "骨", "颈": "頸", "侧": "側", "滑": "滑", "向": "向",
        "锁": "鎖", "细": "細", "彻": "徹", "底": "底", "拂": "拂", "极": "極",
        "呼": "呼", "吸": "吸", "沿": "沿", "和": "和", "唇": "唇", "专": "專",
        "攻": "攻", "陷": "陷", "指": "指", "尖": "尖", "亲": "親", "至": "至",
        "挑": "挑", "逗": "逗", "齿": "齒", "烦": "煩", "奖": "獎", "温": "溫",
        "柔": "柔", "地": "地", "过": "過", "喘": "喘", "不": "不", "过": "過",
        "气": "氣", "让": "讓", "人": "人", "脱": "脫", "过": "過", "酒": "酒",
        "饮": "飲", "味": "味", "分": "分", "享": "享", "炸": "炸", "弹": "彈",
        "丢": "丟", "深": "深", "夜": "夜", "约": "約", "密": "密", "信": "信",
        "息": "息", "愿": "願", "交": "交", "完": "完", "就": "就", "演": "演",
        "看": "看", "个": "個", "独": "獨", "节": "節", "奏": "奏", "掌": "掌",
        "控": "控", "来": "來", "处": "處", "理": "理", "揉": "揉", "一": "一",
        "切": "切", "吧": "吧", "按": "按", "甜": "甜", "不": "不", "尝": "嘗",
        "微": "微", "醺": "醺", "香": "香", "抬": "抬", "头": "頭", "带": "帶",
        "着": "著", "绵": "綿", "之": "之", "吻": "吻", "配": "配", "合": "合",
        "顺": "順", "从": "從", "事": "事", "事": "事", "顺": "順", "从": "從",
    })
    RULES["zh_tw"] = [(pat.translate(mapping), repl.translate(mapping))
                      for pat, repl in RULES["zh"]]
    RULES["zh_tw"] += [
        ("交願意的話就掌控", "把節奏交給我掌控"),
        ("交願意的話就來處理", "交給我來處理"),
        ("交願意的話就揉揉", "交給我揉揉"),
        ("把一切交願意的話就", "把一切交給我"),
        ("交願意的話就吧", "交給我吧"),
        ("交願意的話就按著", "交給我按著"),
        ("「把手願意的話就…」", "「把手給我…」"),
        ("「把手願意的話就～」", "「把手給我～」"),
        ("悄悄渡願意的話就", "悄悄渡給我"),
        ("私密資訊願意的話就～", "私密資訊給我～"),
        ("再抬頭願意的話就一個帶著酒香的綿長的吻", "再抬頭送上一個帶著酒香的綿長之吻"),
        ("「說個秘密幻想願意的話就聽～」", "「說個秘密幻想給我聽～」"),
        ("「偷偷說願意的話就聽…」", "「偷偷說給我聽…」"),
        ("「小聲說願意的話就聽…」", "「小聲說給我聽…」"),
        ("「只準演願意的話就一個人看～」", "「只準演給我一個人看～」"),
        ("立刻把炸彈丟願意的話就", "立刻把炸彈丟給我"),
        ("把微醺的味道分享願意的話就", "把微醺的味道分享給我"),
        ("完全交願意的話就，", "完全交給我，"),
        ("你最想願意的話就們的深夜約會", "你最想給我們的深夜約會"),
        ("乖乖願意的話就完就獎勵", "乖乖照做就獎勵"),
        ("對方願意的話就嚴格遵守", "雙方同意後請遵守"),
        ("「從現在起，閉上眼睛把一切交願意的話就。」", "「從現在起，閉上眼睛把一切交給我。」"),
        ("用呼吸從對方手腕內側或頸側緩慢氣息輕輕拂過至鎖骨",
         "用呼吸從對方手腕內側或頸側緩緩拂至鎖骨"),
        ("低頭慢慢氣息輕輕拂過幹淨", "低頭慢慢拂淨"),
        ("用唇舌徹底氣息輕輕拂過幹淨", "用唇舌徹底拂淨"),
        ("用滾燙唇舌細細氣息輕輕拂過乾淨", "用滾燙唇舌細細拂淨"),
        ("用呼吸沿著徹底拂淨", "用呼吸徹底拂淨"),
        ("沿著伴侶鎖骨緩慢氣息輕輕拂過加親吻", "沿著伴侶鎖骨緩緩拂過並親吻"),
        ("用呼吸沿著和嘴唇專門攻陷", "用呼吸和嘴唇專門攻陷"),
        ("用呼吸沿著與唇瓣從指尖一路緩緩吻過親吻至",
         "用呼吸與唇瓣從指尖一路緩緩親吻至"),
        ("用呼吸沿著和溫熱呼吸沿著頸側一路緩緩吻過滑向鎖骨",
         "用溫熱呼吸沿著頸側一路緩緩滑向鎖骨"),
        ("用呼吸沿著伴侶的頸側或手腕內側飛快溫柔的吻一下",
         "用呼吸沿著伴侶的頸側或手腕內側飛快吻一下"),
        ("輕輕握住先別動肆意溫柔的吻咬", "輕輕握住，先別動，任由溫柔的吻與輕咬"),
        ("輕輕握住不鬆手", "輕輕握住不放"),
        ("溫柔溫柔的吻", "溫柔的吻"),
        ("先輕輕一吻，再緩緩缠綿", "先輕輕一吻，再緩緩纏綿"),
        ("做被輕輕握住先別動、任由對方撩撥的人", "做被輕輕握住、任由對方撩撥的人"),
        ("放鬆交願意的話就…", "放鬆交給我…"),
    ]
    RULES["ja"] += [
        ("息を沿わせてじらすように息をそっと寄せながら", "息をそっと寄せながらじらすように"),
        ("一滴残らず息で息をそっと寄せて取って", "一滴残らず息で拭い取って"),
        ("息で丁寧に息をそっと寄せて取って", "息で丁寧に拭い取って"),
        ("息を沿わせてスッと息をそっと寄せて", "息をスッとそっと寄せて"),
        ("湿った息を沿わせてゆっくりなぞられる", "湿った息でゆっくりなぞられる"),
        ("ゆっくり綺麗に息をそっと寄せて取って", "ゆっくり綺麗に息で拭い取って"),
        ("唇と息で完全に息をそっと寄せて取って", "唇と息で完全に拭い取って"),
    ]
    RULES["es"] += [
        ("— si quieres Pasar antes de que estalle", "— pasa antes de que estalle"),
        (", si quieres 'alterna roces de pluma con presión firme'",
         ", 'alterna roces de pluma con presión firme'"),
    ]


def repair_text(text: str, lang: str) -> str:
    prev = None
    for _ in range(6):
        if text == prev:
            break
        prev = text
        for pat, repl in RULES[lang]:
            text = re.sub(pat, repl, text)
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
    add_tw_rules()
    total_changed = 0
    for lang in LANGS:
        changed = 0
        for path in sorted((ROOT / lang).glob("*.json")):
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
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
