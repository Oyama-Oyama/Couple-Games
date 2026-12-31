#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v21 静态牌重建用逐语言词条表。

每个槽位都是可直接嵌入句子的完整语义单元，避免旧版「动作动词 + 介词 + 身体槽」
在七语言里产生拼接病句。BODY 为裸名词（不含冠词/物主），由模板按语言加物主；
ES/PT 另附性别表以保证 un/una、seu/sua、meu/minha 一致。
"""

LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "pt")

# 身体区：F=正面可达，B=背面，N=侧面/不限
BODY_ZONE = {
    "lower_belly": "F", "hip_bone": "F", "nape": "B", "earlobe": "N",
    "collarbone": "F", "inner_wrist": "F", "shoulder": "F", "cheek": "F",
    "lower_back": "B", "spine": "B", "inner_thigh": "F", "chest": "F",
    "palm": "F", "mouth_corner": "F", "neck_side": "F", "temple": "F",
    "waist": "F", "jaw": "F",
}

# 西/葡语身体名词性别：m=阳性，f=阴性
BODY_GENDER = {
    "lower_belly": "m", "hip_bone": "m", "nape": "f", "earlobe": "m",
    "collarbone": "f", "inner_wrist": "m", "shoulder": "m", "cheek": "f",
    "lower_back": "f", "spine": "f", "inner_thigh": "f", "chest": "m",
    "palm": "f", "mouth_corner": "m", "neck_side": "m", "temple": "f",
    "waist": "f", "jaw": "m",
}

LEX = {}

# ---------------------------------------------------------------------------
# SPOT：完整地点状语（自带介词/助词），模板直接插入，不再叠加 at/en/で
# ---------------------------------------------------------------------------
LEX["SPOT"] = {
    "hallway": {
        "en": "at a dim hallway doorway", "zh": "在昏暗的门框旁", "zh_tw": "在昏暗的門框旁",
        "ja": "薄暗い廊下のドア枠で", "ko": "어두운 복도 문틀에서",
        "es": "en el umbral en penumbra", "pt": "no batente da porta na meia-luz",
    },
    "bed_foot": {
        "en": "at the foot of the bed", "zh": "在软软的床尾", "zh_tw": "在軟軟的床尾",
        "ja": "ベッドの足元で", "ko": "아늑한 침대 끝에서",
        "es": "al pie de la cama", "pt": "na ponta da cama",
    },
    "vanity": {
        "en": "at the softly lit vanity", "zh": "在暖光梳妆台前", "zh_tw": "在暖光梳妝臺前",
        "ja": "柔らかな灯りのドレッサー前で", "ko": "화장대 조명 앞에서",
        "es": "frente al tocador de luz tenue", "pt": "diante da penteadeira iluminada",
    },
    "counter": {
        "en": "at the kitchen counter", "zh": "在厨房吧台边", "zh_tw": "在廚房吧檯邊",
        "ja": "キッチンカウンターで", "ko": "주방 카운터에서",
        "es": "en la encimera de la cocina", "pt": "na bancada da cozinha",
    },
    "armrest": {
        "en": "by the couch armrest", "zh": "在沙发扶手旁", "zh_tw": "在沙發扶手旁",
        "ja": "ソファの肘掛けのそばで", "ko": "소파 팔걸이 옆에서",
        "es": "junto al brazo del sofá", "pt": "ao lado do braço do sofá",
    },
    "curtains": {
        "en": "behind the sheer curtains", "zh": "在落地窗帘后", "zh_tw": "在落地窗簾後",
        "ja": "カーテンの裏側で", "ko": "커튼 뒤에서",
        "es": "detrás de las cortinas", "pt": "atrás das cortinas leves",
    },
    "couch_corner": {
        "en": "in the corner of the couch", "zh": "在沙发角落", "zh_tw": "在沙發角落",
        "ja": "ソファの隅で", "ko": "소파 구석에서",
        "es": "en el rincón del sofá", "pt": "no canto do sofá",
    },
    "window_seat": {
        "en": "by the lamp-lit window seat", "zh": "在暖灯下的飘窗边", "zh_tw": "在暖燈下的飄窗邊",
        "ja": "暖色ライトの窓辺で", "ko": "무드등 아래 창가에서",
        "es": "junto al ventanal con lámpara cálida", "pt": "ao lado da janela com abajur",
    },
    "pillows": {
        "en": "on a pile of plush floor pillows", "zh": "在铺满抱枕的地毯上", "zh_tw": "在鋪滿抱枕的地毯上",
        "ja": "クッションの山の上で", "ko": "쿠션 가득한 러그 위에서",
        "es": "sobre un rincón lleno de cojines", "pt": "sobre um monte de almofadas macias",
    },
    "mirror": {
        "en": "in front of a full-length mirror", "zh": "在全身镜前", "zh_tw": "在全身鏡前",
        "ja": "全身鏡の前で", "ko": "전신 거울 앞에서",
        "es": "frente al espejo", "pt": "na frente do espelho",
    },
    "bed_edge": {
        "en": "at the edge of the bed", "zh": "在床沿边上", "zh_tw": "在床沿邊上",
        "ja": "ベッドの端で", "ko": "침대 가장자리에서",
        "es": "en el borde de la cama", "pt": "na beira da cama",
    },
    "rug": {
        "en": "on the candlelit bedroom rug", "zh": "在点着夜灯的地毯上", "zh_tw": "在點著夜燈的地毯上",
        "ja": "間接照明のラグの上で", "ko": "무드등 켜진 러그 위에서",
        "es": "sobre la alfombra iluminada con velas", "pt": "no tapete à luz de velas",
    },
    "entryway": {
        "en": "in the dim entryway", "zh": "在柔和灯光下的玄关", "zh_tw": "在柔和燈光下的玄關",
        "ja": "薄暗い玄関で", "ko": "어둑한 현관 앞에서",
        "es": "en la entrada en penumbra", "pt": "na entrada na meia-luz",
    },
    "wall": {
        "en": "by the bedroom wall", "zh": "在卧室墙边", "zh_tw": "在臥室牆邊",
        "ja": "寝室の壁際で", "ko": "침실 벽 앞에서",
        "es": "junto a la pared del dormitorio", "pt": "ao lado da parede do quarto",
    },
}

# ---------------------------------------------------------------------------
# SCENE：角色扮演情境名词短语
# ---------------------------------------------------------------------------
LEX["SCENE"] = {
    "strangers": {
        "en": "two strangers who lock eyes at a midnight hotel bar",
        "zh": "午夜酒店酒吧里眼神勾缠的两个陌生人",
        "zh_tw": "午夜飯店酒吧裡眼神勾纏的兩個陌生人",
        "ja": "真夜中のホテルバーで視線が絡む見知らぬ2人",
        "ko": "자정의 호텔 바에서 눈이 마주친 두 낯선 사람",
        "es": "dos desconocidos que se miran en un bar de hotel a medianoche",
        "pt": "dois estranhos que trocam olhares num bar de hotel à meia-noite",
    },
    "fake_names": {
        "en": "checking into a penthouse suite under fake names",
        "zh": "用假名溜进顶层套房的秘密私奔",
        "zh_tw": "用假名溜進頂層套房的秘密私奔",
        "ja": "偽名でペントハウスにチェックインする逃避行",
        "ko": "가명으로 펜트하우스에 체크인한 비밀 일탈",
        "es": "registrarse en una suite de lujo con nombres falsos",
        "pt": "fazer check-in numa suíte de luxo com nomes falsos",
    },
    "after_hours": {
        "en": "a boss and assistant locked in after everyone left",
        "zh": "全员下班后锁上办公室门的深夜加班",
        "zh_tw": "全員下班後鎖上辦公室門的深夜加班",
        "ja": "誰もいない深夜オフィスで鍵をかける上司とアシスタント",
        "ko": "모두 퇴근한 밤 문을 잠근 상사와 비서",
        "es": "un jefe y su asistente encerrados tras la salida de todos",
        "pt": "um chefe e sua assistente trancados depois que todos saíram",
    },
    "vip_massage": {
        "en": "a late-night VIP massage that crosses the line",
        "zh": "打烊后渐渐越界的 VIP 私密按摩",
        "zh_tw": "打烊後漸漸越界的 VIP 私密按摩",
        "ja": "閉店後に一線を越えるVIPプライベートマッサージ",
        "ko": "영업 종료 후 선을 넘는 VIP 프라이빗 마사지",
        "es": "un masaje VIP nocturno que cruza la línea",
        "pt": "uma massagem VIP noturna que passa do limite",
    },
    "ten_minutes": {
        "en": "a pact giving one partner the lead for ten minutes",
        "zh": "未来十分钟由一方主导的约定",
        "zh_tw": "未來十分鐘由一方主導的約定",
        "ja": "これから10分間だけ片方が主導権を握る約束",
        "ko": "앞으로 10분간 한 사람이 이끄는 약속",
        "es": "un pacto en el que uno lleva el mando durante diez minutos",
        "pt": "um pacto em que um dos dois assume a liderança por dez minutos",
    },
    "blindfold": {
        "en": "a midnight blindfold tasting guided only by touch",
        "zh": "蒙住双眼只靠触感品尝的秘密夜宴",
        "zh_tw": "矇住雙眼只靠觸感品嚐的秘密夜宴",
        "ja": "目隠しをして触覚だけで味わう深夜のテイスティング",
        "ko": "안대를 쓰고 촉각만으로 맛보는 심야 테이스팅",
        "es": "una cata nocturna a ciegas guiada solo por el tacto",
        "pt": "uma degustação noturna vendada guiada só pelo tato",
    },
    "fitting_room": {
        "en": "a private fitting room behind a velvet curtain",
        "zh": "天鹅绒帘后的私密试衣间",
        "zh_tw": "天鵝絨簾後的私密試衣間",
        "ja": "ベルベットのカーテンの奥の試着室",
        "ko": "벨벳 커튼 뒤의 단독 피팅룸",
        "es": "un probador privado tras una cortina de terciopelo",
        "pt": "um provador privado atrás de uma cortina de veludo",
    },
}

# ---------------------------------------------------------------------------
# DAYDREAM：异地幻想场景
# ---------------------------------------------------------------------------
LEX["DAYDREAM"] = {
    "cinema": {
        "en": "a cozy dim home cinema", "zh": "暖黄灯光的家庭影音房", "zh_tw": "暖黃燈光的家庭影音房",
        "ja": "薄暗いホームシアター", "ko": "아늑한 조명의 홈시어터",
        "es": "un cine privado acogedor a media luz", "pt": "um home theater aconchegante na meia-luz",
    },
    "moon_window": {
        "en": "a moonlit window seat", "zh": "洒满月光的飘窗", "zh_tw": "灑滿月光的飄窗",
        "ja": "月明かりの窓辺", "ko": "달빛 스민 창가",
        "es": "un rincón junto a la ventana bajo la luna", "pt": "um cantinho da janela ao luar",
    },
    "cabin": {
        "en": "a fireside mountain cabin", "zh": "壁炉噼啪作响的山间木屋", "zh_tw": "壁爐劈啪作響的山間木屋",
        "ja": "暖炉のある山のコテージ", "ko": "벽난로가 타는 산장",
        "es": "una cabaña de montaña con chimenea", "pt": "um chalé de montanha com lareira",
    },
    "rooftop": {
        "en": "a candlelit rooftop", "zh": "点着蜡烛的天台", "zh_tw": "點著蠟燭的天台",
        "ja": "ろうそくの灯る屋上", "ko": "촛불 켜진 옥상",
        "es": "una azotea iluminada con velas", "pt": "um terraço iluminado por velas",
    },
    "bath": {
        "en": "a candlelit warm bath", "zh": "点着蜡烛的温水浴", "zh_tw": "點著蠟燭的溫水浴",
        "ja": "ろうそくを灯した温かいお風呂", "ko": "촛불 켜진 따뜻한 목욕",
        "es": "un baño tibio a la luz de las velas", "pt": "um banho morno à luz de velas",
    },
    "hotel_bar": {
        "en": "a dim boutique hotel bar", "zh": "灯光昏暗的精品酒店吧台", "zh_tw": "燈光昏暗的精品飯店吧台",
        "ja": "薄暗いブティックホテルのバー", "ko": "어둑한 부티크 호텔 바",
        "es": "un bar de hotel boutique en penumbra", "pt": "um bar de hotel boutique na meia-luz",
    },
    "courtyard": {
        "en": "a starlit private courtyard", "zh": "挂满星星的私密小院", "zh_tw": "掛滿星星的私密小院",
        "ja": "星降る秘密の中庭", "ko": "별빛 가득한 비밀 정원",
        "es": "un patio privado bajo las estrellas", "pt": "um pátio particular sob as estrelas",
    },
    "balcony": {
        "en": "a midnight ocean balcony", "zh": "深夜面海的阳台", "zh_tw": "深夜面海的陽台",
        "ja": "真夜中の海辺のバルコニー", "ko": "한밤의 바다가 보이는 발코니",
        "es": "un balcón frente al mar de madrugada", "pt": "uma varanda de frente para o mar à meia-noite",
    },
    "attic": {
        "en": "a rain-tapped attic bed", "zh": "雨点轻敲的阁楼床铺", "zh_tw": "雨點輕敲的閣樓床鋪",
        "ja": "雨音が響く屋根裏のベッド", "ko": "빗소리가 닿는 다락방 침대",
        "es": "una cama en el ático bajo la lluvia", "pt": "uma cama no sótão sob a chuva",
    },
    "terrace": {
        "en": "a private hot-spring terrace", "zh": "只属于两人的温泉露台", "zh_tw": "只屬於兩人的溫泉露台",
        "ja": "二人きりの温泉テラス", "ko": "둘만의 온천 테라스",
        "es": "una terraza privada con aguas termales", "pt": "um terraço privado com águas termais",
    },
}

# ---------------------------------------------------------------------------
# BODY：裸身体名词（按语言添加物主）
# ---------------------------------------------------------------------------
LEX["BODY"] = {
    "lower_belly": {
        "en": "lower belly", "zh": "小腹", "zh_tw": "小腹",
        "ja": "下腹部", "ko": "아랫배", "es": "bajo vientre", "pt": "baixo-ventre",
    },
    "hip_bone": {
        "en": "hip bone", "zh": "胯骨", "zh_tw": "胯骨",
        "ja": "腰骨のあたり", "ko": "골반선", "es": "cadera", "pt": "quadril",
    },
    "nape": {
        "en": "nape of the neck", "zh": "后颈发际", "zh_tw": "後頸髮際",
        "ja": "うなじの生え際", "ko": "뒷목 헤어라인", "es": "nuca", "pt": "nuca",
    },
    "earlobe": {
        "en": "earlobe", "zh": "耳垂", "zh_tw": "耳垂",
        "ja": "耳たぶ", "ko": "귓불", "es": "lóbulo", "pt": "lóbulo da orelha",
    },
    "collarbone": {
        "en": "collarbone", "zh": "锁骨", "zh_tw": "鎖骨",
        "ja": "鎖骨", "ko": "쇄골", "es": "clavícula", "pt": "clavícula",
    },
    "inner_wrist": {
        "en": "inner wrist", "zh": "手腕内侧", "zh_tw": "手腕內側",
        "ja": "手首の内側", "ko": "손목 안쪽", "es": "muñeca", "pt": "pulso",
    },
    "shoulder": {
        "en": "shoulder", "zh": "肩头", "zh_tw": "肩頭",
        "ja": "肩", "ko": "어깨", "es": "hombro", "pt": "ombro",
    },
    "cheek": {
        "en": "cheek", "zh": "脸颊", "zh_tw": "臉頰",
        "ja": "頬", "ko": "볼", "es": "mejilla", "pt": "bochecha",
    },
    "lower_back": {
        "en": "lower back", "zh": "后腰", "zh_tw": "後腰",
        "ja": "腰", "ko": "허리 뒤", "es": "zona lumbar", "pt": "parte baixa das costas",
    },
    "spine": {
        "en": "spine", "zh": "后背脊柱", "zh_tw": "後背脊柱",
        "ja": "背骨", "ko": "등줄기", "es": "espalda", "pt": "coluna",
    },
    "inner_thigh": {
        "en": "inner thigh", "zh": "大腿内侧", "zh_tw": "大腿內側",
        "ja": "太ももの内側", "ko": "허벅지 안쪽", "es": "muslo", "pt": "parte interna da coxa",
    },
    "chest": {
        "en": "chest", "zh": "胸口", "zh_tw": "胸口",
        "ja": "胸元", "ko": "가슴", "es": "pecho", "pt": "peito",
    },
    "palm": {
        "en": "palm", "zh": "掌心", "zh_tw": "掌心",
        "ja": "手のひら", "ko": "손바닥", "es": "palma", "pt": "palma da mão",
    },
    "mouth_corner": {
        "en": "corner of the mouth", "zh": "唇角", "zh_tw": "唇角",
        "ja": "口元", "ko": "입가", "es": "comisura", "pt": "canto dos lábios",
    },
    "neck_side": {
        "en": "side of the neck", "zh": "颈侧", "zh_tw": "頸側",
        "ja": "首筋", "ko": "목 옆선", "es": "cuello", "pt": "pescoço",
    },
    "temple": {
        "en": "temple", "zh": "太阳穴", "zh_tw": "太陽穴",
        "ja": "こめかみ", "ko": "관자놀이", "es": "sien", "pt": "têmpora",
    },
    "waist": {
        "en": "waistline", "zh": "腰线", "zh_tw": "腰線",
        "ja": "ウエスト", "ko": "허리선", "es": "cintura", "pt": "cintura",
    },
    "jaw": {
        "en": "jawline", "zh": "下颌线", "zh_tw": "下頜線",
        "ja": "顎のライン", "ko": "턱선", "es": "mandíbula", "pt": "maxilar",
    },
}

# ---------------------------------------------------------------------------
# ACTION：动作短语。按语言采用最自然的谓语形态：
#   en/es/pt 名词短语（focus {action} on {body}）
#   zh 动词短语（在{body}上{action}）
#   ja て形（{body}を{action}）
#   ko 动词原形（{body}에 {action} 해 주세요）
# 韩语不使用「~하는 것」名词化：那类形式接在「해 주세요」后会变成病句。
# ---------------------------------------------------------------------------
LEX["ACTION"] = {
    "warm_palm": {
        "en": "a slow, warm palm massage", "zh": "用温热掌心慢慢焐热", "zh_tw": "用溫熱掌心慢慢焐熱",
        "ja": "温かな手のひらでじっくり温めて", "ko": "따뜻한 손바닥으로 천천히 감싸 주세요",
        "es": "un masaje lento con las palmas cálidas", "pt": "uma massagem lenta com as palmas quentes",
    },
    "soft_kiss": {
        "en": "a soft kiss", "zh": "轻轻吻一下", "zh_tw": "輕輕吻一下",
        "ja": "やさしくキスして", "ko": "부드럽게 키스해 주세요",
        "es": "un beso suave", "pt": "um beijo suave",
    },
    "finger_trace": {
        "en": "a slow trail with the fingertips", "zh": "用指尖缓缓描摹", "zh_tw": "用指尖緩緩描摹",
        "ja": "指先でゆっくりなぞって", "ko": "손끝으로 천천히 그려 주세요",
        "es": "un recorrido lento con la yema de los dedos", "pt": "um traço lento com a ponta dos dedos",
    },
    "lingering_kiss": {
        "en": "a long, lingering kiss", "zh": "落下一个绵长流连的吻", "zh_tw": "落下一個綿長流連的吻",
        "ja": "じっくり長くキスして", "ko": "오래 머물게 키스해 주세요",
        "es": "un beso largo y persistente", "pt": "um beijo longo e demorado",
    },
    "warm_breath": {
        "en": "a brush of warm breath", "zh": "用温热气息轻轻拂过", "zh_tw": "用溫熱氣息輕輕拂過",
        "ja": "温かい息でそっと包んで", "ko": "따뜻한 숨결이 스치게 해 주세요",
        "es": "un roce de aliento cálido", "pt": "um roçar de hálito quente",
    },
    "lip_caress": {
        "en": "a gentle caress with the lips", "zh": "用唇瓣温柔蹭过", "zh_tw": "用唇瓣溫柔蹭過",
        "ja": "唇でそっと触れて", "ko": "입술로 다정하게 스치게 해 주세요",
        "es": "una caricia suave con los labios", "pt": "uma carícia suave com os lábios",
    },
    "light_massage": {
        "en": "a gentle massage", "zh": "轻柔地揉按", "zh_tw": "輕柔地揉按",
        "ja": "やさしくほぐして", "ko": "부드럽게 주무려 주세요",
        "es": "un masaje suave", "pt": "uma massagem suave",
    },
    "lip_finger_tease": {
        "en": "a slow tease with lips and fingertips", "zh": "用唇与指尖交替挑逗", "zh_tw": "用唇與指尖交替挑逗",
        "ja": "唇と指先で交互に焦らして", "ko": "입술과 손끝으로 번갈아 애태워 주세요",
        "es": "una provocación lenta alternando labios y dedos", "pt": "uma provocação lenta alternando lábios e dedos",
    },
}

# ---------------------------------------------------------------------------
# STYLE：开场动作 / 全程约束
# ---------------------------------------------------------------------------
LEX["STYLE"] = {
    "kiss_breath": {
        "en": "one soft kiss, then a slow breath together",
        "zh": "先轻轻吻一下，再一起慢慢呼吸", "zh_tw": "先輕輕吻一下，再一起慢慢呼吸",
        "ja": "やさしいキスのあと、ゆっくり息を合わせて", "ko": "부드러운 키스 후 함께 천천히 호흡하기",
        "es": "un beso suave y después respirar juntos despacio", "pt": "um beijo suave e depois respirar juntos devagar",
    },
    "hand_kiss": {
        "en": "a gentle squeeze of the hand, then unhurried soft kisses",
        "zh": "先轻轻握一下手，再慢慢落下温柔的吻", "zh_tw": "先輕輕握一下手，再慢慢落下溫柔的吻",
        "ja": "手をそっと握ってから、ゆっくりやさしいキスを", "ko": "손을 살짝 감싼 뒤 천천히 부드러운 키스하기",
        "es": "apretar suavemente la mano y después besar sin prisa", "pt": "apertar a mão de leve e depois beijar sem pressa",
    },
    "warm_palms": {
        "en": "warm palms resting lightly, unhurried",
        "zh": "温热掌心轻轻贴着，不慌不忙", "zh_tw": "溫熱掌心輕輕貼著，不慌不忙",
        "ja": "温かな手のひらをそっと添えて、急がずに", "ko": "따뜻한 손바닥을 살짝 얹고 서두르지 않기",
        "es": "apoyar las palmas cálidas con suavidad, sin prisa", "pt": "apoiar as palmas quentes com leveza, sem pressa",
    },
    "hover_1cm": {
        "en": "pause a breath away before each new spot",
        "zh": "每换一个地方前，都在呼吸可及处停一下", "zh_tw": "每換一個地方前，都在呼吸可及處停一下",
        "ja": "次の場所へ移るたび、息の届く距離で一度止まる", "ko": "다음 자리로 옮기기 전마다 숨이 닿는 거리에서 멈칫하기",
        "es": "detenerse a un centímetro antes de cada nuevo punto", "pt": "parar a um centímetro antes de cada novo ponto",
    },
    "eye_contact": {
        "en": "keep your eyes on mine the whole time",
        "zh": "全程不移开视线", "zh_tw": "全程不移開視線",
        "ja": "最後まで視線を逸らさないで", "ko": "끝까지 시선을 거두지 않기",
        "es": "no apartar la mirada en ningún momento", "pt": "não desviar o olhar em nenhum momento",
    },
    "fingers_laced": {
        "en": "keep your fingers laced with mine",
        "zh": "十指始终扣在一起", "zh_tw": "十指始終扣在一起",
        "ja": "指を絡めたままにして", "ko": "손가락을 깍지 낀 채로 있기",
        "es": "mantener los dedos entrelazados", "pt": "manter os dedos entrelaçados",
    },
    "foreheads": {
        "en": "rest your forehead against mine",
        "zh": "额头轻轻抵着我的额头", "zh_tw": "額頭輕輕抵著我的額頭",
        "ja": "額をそっと合わせて", "ko": "이마를 살짝 맞대기",
        "es": "apoyar la frente contra la mía", "pt": "encostar a testa na minha",
    },
    "silence": {
        "en": "stay quiet and let the touch speak",
        "zh": "不出声，只让触碰说话", "zh_tw": "不出聲，只讓觸碰說話",
        "ja": "言葉を出さず、触れ合いに任せる", "ko": "말없이 손길에 맡기기",
        "es": "guardar silencio y dejar que el contacto hable", "pt": "ficar em silêncio e deixar o toque falar",
    },
    "match_breath": {
        "en": "match each other's breathing",
        "zh": "跟着彼此的呼吸同步", "zh_tw": "跟著彼此的呼吸同步",
        "ja": "二人の呼吸を合わせて", "ko": "서로 호흡을 맞추기",
        "es": "acompasar la respiración", "pt": "acompanhar a respiração",
    },
    "whisper_name": {
        "en": "whisper their name before each new spot",
        "zh": "每换一处前，先轻声念对方的名字", "zh_tw": "每換一處前，先輕聲念對方的名字",
        "ja": "次の場所の前に名前をささやいて", "ko": "다음 자리 전에 상대의 이름을 속삭이기",
        "es": "susurrar su nombre antes de cada nuevo punto", "pt": "sussurrar o nome antes de cada novo ponto",
    },
}

# ---------------------------------------------------------------------------
# RULE：引号内的节奏规则
# ---------------------------------------------------------------------------
LEX["RULE"] = {
    "half_speed": {
        "en": "slow down to half-speed whenever their breath hitches",
        "zh": "呼吸一乱就把动作放慢一倍", "zh_tw": "呼吸一亂就把動作放慢一倍",
        "ja": "息が乱れたら動きを半分の速さに落とす", "ko": "호흡이 빨라지면 속도를 절반으로 늦추기",
        "es": "bajar a mitad de velocidad cuando se agite su aliento", "pt": "diminuir o ritmo pela metade quando o ar falhar",
    },
    "freeze_3s": {
        "en": "freeze for three seconds every time they gasp",
        "zh": "每次轻轻喘气时就停住三秒", "zh_tw": "每次輕輕喘氣時就停住三秒",
        "ja": "息をのむたびに3秒動かないでいる", "ko": "숨이 멎을 때마다 3초 멈추기",
        "es": "quedarse quieto tres segundos cada vez que suspire", "pt": "ficar imóvel três segundos cada vez que suspirar",
    },
    "alternate": {
        "en": "alternate feather-light strokes with firm pressure",
        "zh": "在羽毛般轻抚与稳稳用力之间切换", "zh_tw": "在羽毛般輕撫與穩穩用力之間切換",
        "ja": "羽のような優しいタッチとしっかりした圧力を交互に", "ko": "깃털 같은 터치와 단단한 압력을 번갈아 쓰기",
        "es": "alternar roces de pluma con presión firme", "pt": "alternar toques de pena com pressão firme",
    },
    "pause_1cm": {
        "en": "pause one centimetre from their lips before returning",
        "zh": "在离唇一厘米处停住，再慢慢靠近", "zh_tw": "在離唇一厘米處停住，再慢慢靠近",
        "ja": "唇から1cm手前で止まってから戻る", "ko": "입술에서 1cm 앞에서 멈췄다가 다시 다가가기",
        "es": "detenerse a un centímetro de los labios antes de volver", "pt": "parar a um centímetro dos lábios antes de voltar",
    },
    "eye_hold": {
        "en": "hold eye contact as long as it feels good",
        "zh": "对视多久都好，舒服就好", "zh_tw": "對視多久都好，舒服就好",
        "ja": "心地よいだけ視線を合わせ続ける", "ko": "기분 좋을 때까지 눈을 맞추기",
        "es": "mantener la mirada todo lo que resulte cómodo", "pt": "manter o olhar enquanto for confortável",
    },
    "follow_pace": {
        "en": "follow each other's pace",
        "zh": "跟着彼此的节奏走", "zh_tw": "跟著彼此的節奏走",
        "ja": "お互いのペースに合わせる", "ko": "서로의 속도에 맞추기",
        "es": "seguir el ritmo del otro", "pt": "seguir o ritmo um do outro",
    },
}

# ---------------------------------------------------------------------------
# POSE：姿势与束缚（避开西/葡阳性或阴性形容词）
# ---------------------------------------------------------------------------
LEX["POSE"] = {
    "hands_free": {
        "en": "a comfortable pose with your hands free",
        "zh": "双手自由、舒服放松的姿势", "zh_tw": "雙手自由、舒服放鬆的姿勢",
        "ja": "手を自由に動かせる心地よい体勢", "ko": "손을 자유롭게 둔 편안한 자세",
        "es": "una postura cómoda con las manos libres", "pt": "uma posição confortável com as mãos livres",
    },
    "face_to_face": {
        "en": "sitting close, face to face",
        "zh": "面对面靠近坐着", "zh_tw": "面對面靠近坐著",
        "ja": "向かい合わせで寄り添って座る", "ko": "마주 보고 가까이 앉기",
        "es": "sentados cerca, cara a cara", "pt": "sentados perto, de frente",
    },
    "kneeling": {
        "en": "kneeling face-to-face on the bed",
        "zh": "在床上膝盖相抵面对面跪坐", "zh_tw": "在床上膝蓋相抵面對面跪坐",
        "ja": "ベッドの上で膝を合わせて向き合う", "ko": "침대 위에서 무릎을 맞대고 마주 앉기",
        "es": "de rodillas, frente a frente en la cama", "pt": "de joelhos, de frente na cama",
    },
    "against_wall": {
        "en": "pressed softly against the wall",
        "zh": "轻轻靠在墙边", "zh_tw": "輕輕靠在牆邊",
        "ja": "壁にもたれてゆっくり寄り添う", "ko": "벽에 기대어 천천히 가까이하기",
        "es": "apoyados suavemente contra la pared", "pt": "encostados de leve na parede",
    },
    "arched": {
        "en": "with the body gently arched over a pillow",
        "zh": "垫着枕头微微弓背", "zh_tw": "墊著枕頭微微弓背",
        "ja": "枕に腰を預けて軽く反らす", "ko": "베개를 허리에 받치고 살짝 젖히기",
        "es": "con el cuerpo ligeramente arqueado sobre una almohada",
        "pt": "com o corpo levemente arqueado sobre um travesseiro",
    },
    "reclined": {
        "en": "leaning back at the edge of the bed",
        "zh": "半靠在床沿", "zh_tw": "半靠在床沿",
        "ja": "ベッドの端にもたれて", "ko": "침대 가장자리에 기대어",
        "es": "con la espalda apoyada en el borde de la cama",
        "pt": "com as costas apoiadas na beira da cama",
    },
    "eyes_closed": {
        "en": "lying back with eyes closed, letting go",
        "zh": "仰躺着闭上眼，把节奏交出来", "zh_tw": "仰躺著閉上眼，把節奏交出來",
        "ja": "仰向けに目を閉じて身を任せる", "ko": "누워 눈을 감고 리드에 맡기기",
        "es": "boca arriba, con los ojos cerrados y el cuerpo suelto",
        "pt": "de costas, de olhos fechados e o corpo solto",
    },
    "chin_tilted": {
        "en": "with the chin gently tilted up so they can only watch",
        "zh": "轻托下巴微微抬起，只能看着我", "zh_tw": "輕托下巴微微抬起，只能看著我",
        "ja": "顎をそっと持ち上げて見つめるだけにする", "ko": "턱을 부드럽게 들어 올려 나만 보게 하기",
        "es": "con el mentón suavemente elevado para que solo te mire",
        "pt": "com o queixo erguido de leve para que só olhe para você",
    },
    "hands_behind": {
        "en": "with fingers laced behind the head",
        "zh": "双手十指交叉扣在脑后", "zh_tw": "雙手十指交叉扣在腦後",
        "ja": "頭の後ろで指を組ませる", "ko": "손가락을 머리 뒤로 깍지 끼고",
        "es": "con los dedos entrelazados tras la nuca", "pt": "com os dedos entrelaçados atrás da nuca",
    },
    "hands_at_sides": {
        "en": "with hands resting quietly at their sides",
        "zh": "双手安静放在身侧", "zh_tw": "雙手安靜放在身側",
        "ja": "両手を静かに体の横に置いて", "ko": "두 손을 조용히 옆에 두고",
        "es": "con las manos quietas a los lados del cuerpo", "pt": "com as mãos quietas ao lado do corpo",
    },
}

# ---------------------------------------------------------------------------
# CLOTHING：衣物/配饰短语
# ---------------------------------------------------------------------------
LEX["CLOTHING"] = {
    "one_layer": {
        "en": "one accessory and one layer", "zh": "一件配饰和一层外衣", "zh_tw": "一件配飾和一層外衣",
        "ja": "アクセサリー1点と上の1枚", "ko": "액세서리 1개와 겉옷 1겹",
        "es": "una pieza de joyería y una capa", "pt": "um acessório e uma camada",
    },
    "zipper": {
        "en": "a zipper or waistband", "zh": "拉链或腰头", "zh_tw": "拉鏈或腰頭",
        "ja": "ファスナーかウエストの縁", "ko": "지퍼나 허리밴드",
        "es": "una cremallera o el borde de la cintura", "pt": "um zíper ou a borda da cintura",
    },
    "top_hem": {
        "en": "the hem of a top", "zh": "上衣下摆", "zh_tw": "上衣下擺",
        "ja": "トップスの裾", "ko": "상의 자락",
        "es": "el bajo de una camiseta", "pt": "a barra de uma blusa",
    },
    "two_buttons": {
        "en": "two shirt buttons", "zh": "衬衫的两颗扣子", "zh_tw": "襯衫的兩顆扣子",
        "ja": "シャツのボタン2つ", "ko": "셔츠 단추 두 개",
        "es": "dos botones de la camisa", "pt": "dois botões da camisa",
    },
    "shoulder_strap": {
        "en": "a shoulder strap or outer layer", "zh": "肩带或外层衣物", "zh_tw": "肩帶或外層衣物",
        "ja": "肩ひもかアウター", "ko": "어깨끈이나 겉옷",
        "es": "un tirante o una capa exterior", "pt": "uma alça ou uma camada externa",
    },
    "one_garment": {
        "en": "one piece of clothing", "zh": "一件衣物", "zh_tw": "一件衣物",
        "ja": "衣類1点", "ko": "옷 한 벌", "es": "una prenda", "pt": "uma peça de roupa",
    },
}

# ---------------------------------------------------------------------------
# WHISPER：轻声聊起的话题
# ---------------------------------------------------------------------------
LEX["WHISPER"] = {
    "hug": {
        "en": "the hug you never wanted to end",
        "zh": "那次久久不愿松开的拥抱", "zh_tw": "那次久久不願鬆開的擁抱",
        "ja": "ずっと離したくなかったハグ", "ko": "놓기 싫었던 그 포옹",
        "es": "el abrazo que nunca quisiste soltar", "pt": "o abraço que você nunca quis soltar",
    },
    "naughty_thought": {
        "en": "one naughty thought you had today",
        "zh": "今天偷偷冒出的一个坏念头", "zh_tw": "今天偷偷冒出的一個壞念頭",
        "ja": "今日ふと頭をよぎった少し意地悪な妄想", "ko": "오늘 문득 떠오른 살짝 장난스러운 상상",
        "es": "un pensamiento travieso que tuviste hoy", "pt": "um pensamento travieso que teve hoje",
    },
    "next_kiss": {
        "en": "the exact place you want to be kissed next",
        "zh": "接下来最想被吻的地方", "zh_tw": "接下來最想被吻的地方",
        "ja": "次にキスしてほしい場所", "ko": "다음에 키스받고 싶은 곳",
        "es": "el lugar exacto donde quieres que te bese después",
        "pt": "o lugar exato onde quer ser beijado depois",
    },
    "before_sunrise": {
        "en": "one secret wish for before sunrise",
        "zh": "天亮前想一起实现的一个小愿望", "zh_tw": "天亮前想一起實現的一個小願望",
        "ja": "朝までに叶えたい小さな願望", "ko": "해가 뜨기 전에 이루고 싶은 작은 소원",
        "es": "un deseo secreto para antes del amanecer", "pt": "um desejo secreto para antes do amanecer",
    },
    "sound": {
        "en": "the sound of your voice that undoes me",
        "zh": "让我一下子软下来的你的声音", "zh_tw": "讓我一下子軟下來的你的聲音",
        "ja": "思わず力が抜けるあなたの声", "ko": "나를 순간 무르게 만드는 네 목소리",
        "es": "el tono de tu voz que me desarma", "pt": "o tom da sua voz que me desarma",
    },
    "boldest_place": {
        "en": "the boldest place you want to pull me into",
        "zh": "最想把我带去的那个大胆角落", "zh_tw": "最想把我帶去的那個大膽角落",
        "ja": "一番大胆に連れて行きたい場所", "ko": "가장 대담하게 데려가고 싶은 곳",
        "es": "el lugar más atrevido al que quieres llevarme",
        "pt": "o lugar mais ousado para onde quer me levar",
    },
    "outfit": {
        "en": "what you want me to wear tonight",
        "zh": "今晚想让我穿什么", "zh_tw": "今晚想讓我穿什麼",
        "ja": "今夜どんな格好をしてほしいか", "ko": "오늘 밤 어떤 옷을 입었으면 하는지",
        "es": "qué quieres que me ponga esta noche", "pt": "o que você quer que eu vista hoje",
    },
    "lights_out": {
        "en": "how you want to be touched when the lights go out",
        "zh": "关灯后你希望被怎样触碰", "zh_tw": "關燈後你希望被怎樣觸碰",
        "ja": "明かりを消したらどう触れてほしいか", "ko": "불을 끄면 어떻게 만져 주길 바라는지",
        "es": "cómo quieres que te toque cuando se apaguen las luces",
        "pt": "como você quer ser tocado quando as luzes se apagam",
    },
    "loss_of_control": {
        "en": "the exact moment you stopped thinking straight",
        "zh": "今晚彻底没法冷静的那一秒", "zh_tw": "今晚徹底沒法冷靜的那一秒",
        "ja": "今夜いちばん理性が揺らいだ瞬間", "ko": "오늘 밤 이성이 흔들린 바로 그순간",
        "es": "el instante exacto en que dejaste de pensar con calma",
        "pt": "o instante exato em que você perdeu a calma",
    },
    "tiny_detail": {
        "en": "one tiny detail about me that still makes you blush",
        "zh": "我身上还让你脸红的一个小细节", "zh_tw": "我身上還讓你臉紅的一個小細節",
        "ja": "今も照れてしまう私の小さな一つ", "ko": "아직도 나를 부끄럽게 하는 작은 디테일",
        "es": "un pequeño detalle mío que aún te sonroja", "pt": "um pequeno detalhe meu que ainda te faz corar",
    },
    "clingy_habit": {
        "en": "the habit of mine that melts you fastest",
        "zh": "我最先让你心软的那个小习惯", "zh_tw": "我最先讓你心軟的那個小習慣",
        "ja": "いちばん先に効く私の小さな癖", "ko": "나를 가장 빠르게 무르게 만드는 습관",
        "es": "el hábito mío que más rápido te derrite", "pt": "o meu hábito que mais rápido te derrete",
    },
    "held_before_sleep": {
        "en": "how you secretly want to be held before sleep",
        "zh": "睡前你偷偷想被怎样抱住", "zh_tw": "睡前你偷偷想被怎樣抱住",
        "ja": "寝る前にこっそり抱かれたい方法", "ko": "잠들기 전 몰래 안기고 싶은 방식",
        "es": "cómo te gustaría ser abrazado en secreto antes de dormir",
        "pt": "como você gostaria de ser abraçado em segredo antes de dormir",
    },
}

# ---------------------------------------------------------------------------
# TAIL / HAND
# ---------------------------------------------------------------------------
LEX["TAIL"] = {
    "rest_can_wait": {
        "en": "The rest can wait; stop whenever you want.",
        "zh": "别的事放一边，随时可以停。", "zh_tw": "別的事放一邊，隨時可以停。",
        "ja": "他はおいておこう。いつでもやめていいよ。", "ko": "다른 건 나중에. 원할 때 언제든 멈출 수 있어.",
        "es": "El resto puede esperar; para cuando quieras.", "pt": "O resto pode esperar: pare quando quiser.",
    },
    "only_us": {
        "en": "Only us here — say the word and we stop.",
        "zh": "只剩我们，你说停就停。", "zh_tw": "只剩我們，你說停就停。",
        "ja": "ここは二人だけ。言ってくれれば止めるよ。", "ko": "여긴 우리뿐이야. 그만하라고 하면 멈출게.",
        "es": "Solo nosotros aquí: dilo y paramos.", "pt": "Só a gente aqui: diga e a gente para.",
    },
}

LEX["HAND"] = {
    "knuckles_then_mouth": {
        "en": "the back of your knuckles first, then your mouth",
        "zh": "先用手背轻擦，再换上嘴唇", "zh_tw": "先用手背輕擦，再換上嘴唇",
        "ja": "まず手の甲でなぞってから唇へ", "ko": "먼저 손등으로 스친 뒤 입술로",
        "es": "primero el dorso de los nudillos y después los labios",
        "pt": "primeiro o dorso dos dedos e depois os lábios",
    },
    "one_hand_eye_contact": {
        "en": "one hand only, without looking away",
        "zh": "只用一只手，视线不离开", "zh_tw": "只用一隻手，視線不離開",
        "ja": "片手だけ、視線を逸らさずに", "ko": "한 손만 사용하고 시선을 거두지 않고",
        "es": "con una sola mano, sin apartar la mirada", "pt": "com uma só mão, sem desviar o olhar",
    },
}


def your_body(lang: str, key: str) -> str:
    """返回「你的<身体部位>」的逐语言自然表达。"""
    noun = LEX["BODY"][key][lang]
    if lang == "en":
        return "your " + noun
    if lang in ("zh", "zh_tw"):
        return "你的" + noun
    if lang == "ja":
        return "あなたの" + noun
    if lang == "ko":
        return "네 " + noun
    if lang == "es":
        return "tu " + noun
    if lang == "pt":
        return ("sua " if BODY_GENDER[key] == "f" else "seu ") + noun
    raise ValueError(lang)


def my_body(lang: str, key: str) -> str:
    """返回「我的<身体部位>」的逐语言自然表达。"""
    noun = LEX["BODY"][key][lang]
    if lang == "en":
        return "my " + noun
    if lang in ("zh", "zh_tw"):
        return "我的" + noun
    if lang == "ja":
        return "僕の" + noun
    if lang == "ko":
        return "내 " + noun
    if lang == "es":
        return "mi " + noun
    if lang == "pt":
        return ("minha " if BODY_GENDER[key] == "f" else "meu ") + noun
    raise ValueError(lang)
