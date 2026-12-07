#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add localized string resources for the 25 extended preset props."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "app", "src", "main", "res")

LABELS = {
    "values": {
        "candle": "🕯️ Candle", "silk_scarf": "🧣 Silk Scarf", "rose_petals": "🌹 Rose Petals",
        "warm_blanket": "🛏️ Warm Blanket", "soft_brush": "🖌️ Soft Brush", "chocolate": "🍫 Chocolate",
        "wine": "🍷 Glass of Wine", "phone_timer": "⏱️ Phone Timer", "hairbrush": "💇 Hairbrush",
        "lip_balm": "💄 Lip Balm", "perfume": "🌸 Perfume", "pillow": "🛌 Pillow",
        "sheet": "🛏️ Silk Sheet", "handcream": "🧴 Hand Cream", "ice_cube_tray": "🧊 Ice Cube Tray",
        "ribbon": "🎀 Ribbon", "flower": "💐 Fresh Flowers", "music": "🎵 Favorite Song",
        "cushion": "🪑 Cushion", "satin_glove": "🧤 Satin Glove", "warm_stone": "🪨 Warm Stone",
        "paper_note": "📝 Handwritten Note", "fan": "🪭 Folding Fan", "bell": "🔔 Small Bell",
        "bracelet": "📿 Bracelet",
    },
    "values-es": {
        "candle": "🕯️ Vela", "silk_scarf": "🧣 Pañuelo de seda", "rose_petals": "🌹 Pétalos de rosa",
        "warm_blanket": "🛏️ Manta cálida", "soft_brush": "🖌️ Cepillo suave", "chocolate": "🍫 Chocolate",
        "wine": "🍷 Copa de vino", "phone_timer": "⏱️ Temporizador", "hairbrush": "💇 Cepillo de pelo",
        "lip_balm": "💄 Bálsamo labial", "perfume": "🌸 Perfume", "pillow": "🛌 Almohada",
        "sheet": "🛏️ Sábana de seda", "handcream": "🧴 Crema de manos", "ice_cube_tray": "🧊 Cubitera",
        "ribbon": "🎀 Cinta", "flower": "💐 Flores frescas", "music": "🎵 Canción favorita",
        "cushion": "🪑 Cojín", "satin_glove": "🧤 Guante de satén", "warm_stone": "🪨 Piedra caliente",
        "paper_note": "📝 Nota manuscrita", "fan": "🪭 Abanico", "bell": "🔔 Campanita",
        "bracelet": "📿 Pulsera",
    },
    "values-fr": {
        "candle": "🕯️ Bougie", "silk_scarf": "🧣 Foulard en soie", "rose_petals": "🌹 Pétales de rose",
        "warm_blanket": "🛏️ Couverture douce", "soft_brush": "🖌️ Brosse douce", "chocolate": "🍫 Chocolat",
        "wine": "🍷 Verre de vin", "phone_timer": "⏱️ Minuteur", "hairbrush": "💇 Brosse à cheveux",
        "lip_balm": "💄 Baume à lèvres", "perfume": "🌸 Parfum", "pillow": "🛌 Oreiller",
        "sheet": "🛏️ Drap de soie", "handcream": "🧴 Crème pour les mains", "ice_cube_tray": "🧊 Bac à glaçons",
        "ribbon": "🎀 Ruban", "flower": "💐 Fleurs fraîches", "music": "🎵 Chanson préférée",
        "cushion": "🪑 Coussin", "satin_glove": "🧤 Gant en satin", "warm_stone": "🪨 Pierre chaude",
        "paper_note": "📝 Note manuscrite", "fan": "🪭 Éventail", "bell": "🔔 Petite cloche",
        "bracelet": "📿 Bracelet",
    },
    "values-ja": {
        "candle": "🕯️ キャンドル", "silk_scarf": "🧣 シルクのスカーフ", "rose_petals": "🌹 バラの花びら",
        "warm_blanket": "🛏️ 暖かい毛布", "soft_brush": "🖌️ 柔らかいブラシ", "chocolate": "🍫 チョコレート",
        "wine": "🍷 ワイン", "phone_timer": "⏱️ スマホのタイマー", "hairbrush": "💇 ヘアブラシ",
        "lip_balm": "💄 リップバーム", "perfume": "🌸 香水", "pillow": "🛌 枕",
        "sheet": "🛏️ シルクのシーツ", "handcream": "🧴 ハンドクリーム", "ice_cube_tray": "🧊 氷型",
        "ribbon": "🎀 リボン", "flower": "💐 生花", "music": "🎵 お気に入りの曲",
        "cushion": "🪑 クッション", "satin_glove": "🧤 サテン手袋", "warm_stone": "🪨 温石",
        "paper_note": "📝 手書きメモ", "fan": "🪭 扇子", "bell": "🔔 小さな鈴",
        "bracelet": "📿 ブレスレット",
    },
    "values-ko": {
        "candle": "🕯️ 캔들", "silk_scarf": "🧣 실크 스카프", "rose_petals": "🌹 장미 꽃잎",
        "warm_blanket": "🛏️ 따뜻한 담요", "soft_brush": "🖌️ 부드러운 브러시", "chocolate": "🍫 초콜릿",
        "wine": "🍷 와인 한 잔", "phone_timer": "⏱️ 휴대폰 타이머", "hairbrush": "💇 헤어브러시",
        "lip_balm": "💄 립밤", "perfume": "🌸 향수", "pillow": "🛌 베개",
        "sheet": "🛏️ 실크 시트", "handcream": "🧴 핸드크림", "ice_cube_tray": "🧊 얼음틀",
        "ribbon": "🎀 리본", "flower": "💐 생화", "music": "🎵 좋아하는 노래",
        "cushion": "🪑 쿠션", "satin_glove": "🧤 새틴 장갑", "warm_stone": "🪨 따뜻한 돌",
        "paper_note": "📝 손편지 메모", "fan": "🪭 접부채", "bell": "🔔 작은 방울",
        "bracelet": "📿 팔찌",
    },
    "values-pt-rBR": {
        "candle": "🕯️ Vela", "silk_scarf": "🧣 Lenço de seda", "rose_petals": "🌹 Pétalas de rosa",
        "warm_blanket": "🛏️ Manta quentinha", "soft_brush": "🖌️ Pincel macio", "chocolate": "🍫 Chocolate",
        "wine": "🍷 Taça de vinho", "phone_timer": "⏱️ Cronômetro do celular", "hairbrush": "💇 Escova de cabelo",
        "lip_balm": "💄 Balm labial", "perfume": "🌸 Perfume", "pillow": "🛌 Travesseiro",
        "sheet": "🛏️ Lençol de seda", "handcream": "🧴 Creme de mãos", "ice_cube_tray": "🧊 Forma de gelo",
        "ribbon": "🎀 Fita", "flower": "💐 Flores frescas", "music": "🎵 Música favorita",
        "cushion": "🪑 Almofada", "satin_glove": "🧤 Luva de cetim", "warm_stone": "🪨 Pedra quente",
        "paper_note": "📝 Bilhete escrito à mão", "fan": "🪭 Leque", "bell": "🔔 Sinetinho",
        "bracelet": "📿 Pulseira",
    },
    "values-zh-rCN": {
        "candle": "🕯️ 蜡烛", "silk_scarf": "🧣 丝巾", "rose_petals": "🌹 玫瑰花瓣",
        "warm_blanket": "🛏️ 温暖毛毯", "soft_brush": "🖌️ 软毛刷", "chocolate": "🍫 巧克力",
        "wine": "🍷 一杯红酒", "phone_timer": "⏱️ 手机计时器", "hairbrush": "💇 发梳",
        "lip_balm": "💄 润唇膏", "perfume": "🌸 香水", "pillow": "🛌 枕头",
        "sheet": "🛏️ 丝质床单", "handcream": "🧴 护手霜", "ice_cube_tray": "🧊 冰格",
        "ribbon": "🎀 丝带", "flower": "💐 鲜花", "music": "🎵 最爱的歌",
        "cushion": "🪑 抱枕", "satin_glove": "🧤 缎面手套", "warm_stone": "🪨 暖石",
        "paper_note": "📝 手写便签", "fan": "🪭 折扇", "bell": "🔔 小铃铛",
        "bracelet": "📿 手链",
    },
    "values-zh-rTW": {
        "candle": "🕯️ 蠟燭", "silk_scarf": "🧣 絲巾", "rose_petals": "🌹 玫瑰花瓣",
        "warm_blanket": "🛏️ 溫暖毛毯", "soft_brush": "🖌️ 軟毛刷", "chocolate": "🍫 巧克力",
        "wine": "🍷 一杯紅酒", "phone_timer": "⏱️ 手機計時器", "hairbrush": "💇 髮梳",
        "lip_balm": "💄 潤唇膏", "perfume": "🌸 香水", "pillow": "🛌 枕頭",
        "sheet": "🛏️ 絲質床單", "handcream": "🧴 護手霜", "ice_cube_tray": "🧊 冰格",
        "ribbon": "🎀 絲帶", "flower": "💐 鮮花", "music": "🎵 最愛的歌",
        "cushion": "🪑 抱枕", "satin_glove": "🧤 緞面手套", "warm_stone": "🪨 暖石",
        "paper_note": "📝 手寫便箋", "fan": "🪭 摺扇", "bell": "🔔 小鈴鐺",
        "bracelet": "📿 手鍊",
    },
}


def esc(v):
    return v.replace("&", "&amp;").replace("<", "&lt;").replace("'", "\\'")


for folder, labels in LABELS.items():
    path = os.path.join(RES, folder, "strings.xml")
    with open(path, encoding="utf-8") as f:
        content = f.read()
    additions = []
    for key, value in labels.items():
        name = "prop_" + key
        if '<string name="%s"' % name in content:
            continue
        additions.append('    <string name="%s">%s</string>' % (name, esc(value)))
    if not additions:
        print("SKIP", folder, "(already present)")
        continue
    insert = "\n".join(additions) + "\n"
    content = content.replace("</resources>", insert + "</resources>")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("WROTE", folder, len(additions), "labels")
