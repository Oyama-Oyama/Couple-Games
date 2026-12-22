#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
离线情侣题库批量生成管线 v2.1（支持 en, zh, zh_tw, ja, ko, pt_br, es）。
"""

from __future__ import annotations

import argparse
import gzip
import itertools
import json
import random
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple

from open_source_bank import SOURCES, SOURCE_ITEMS, SOURCE_OPTIONS, validate_source_bank
from interaction_bank import (
    INTERACTIVE_OPTION_GROUPS,
    TOPIC_INTERACTION,
    validate_interaction_bank,
)

LOCALES: Tuple[str, ...] = ("en", "zh", "zh_tw", "ja", "ko", "pt_br", "es")

LANG_FILENAMES: Dict[str, str] = {
    "en": "couple_quiz_en.json",
    "zh": "couple_quiz_zh.json",
    "zh_tw": "couple_quiz_zh_tw.json",
    "ja": "couple_quiz_ja.json",
    "ko": "couple_quiz_ko.json",
    "pt_br": "couple_quiz_pt_br.json",
    "es": "couple_quiz_es.json",
}

# {p1} 是 app 端 CoupleQuizEngine 会替换的玩家名占位符，属于合法占位符，
# 其余 {xxx} 一律视为未解析内部 KEY 拦截。
RAW_KEY_LEAK_RE = re.compile(r"(\{(?!p1\})[a-zA-Z0-9_]+\}|[A-Z]{4,}_[A-Z0-9_]{3,})")
ZH_TW_SIMPLIFIED_RE = re.compile(r"[几这们发后个觉体对说关开闭为与过还进]")
JA_SIMPLIFIED_RE = re.compile(r"[这们发觉对说关开闭为过还进个几后]")
CANTONESE_LEAK_RE = re.compile(r"(望住|唔该|嘅|咗|冇|啲|喺)")
HANGUL_RE = re.compile(r"[가-힣]")
PORTUGUESE_ONLY_RE = re.compile(r"[ãõç]", re.IGNORECASE)
SPANISH_ONLY_RE = re.compile(r"[ñ¿¡]", re.IGNORECASE)

GRAMMAR_RE = {
    "en": re.compile(r"(\bwhat (we would|feels safest as)\b|\bways of (who|the way|how|our|a)\b)"),
    "zh": re.compile(r"(什么(累了|最想再做|第一次尝试|最好奇想试)|时的时候|(谁先主动靠近|时机与节奏|我们牵手的方式)里|也好.{0,30}也好)"),
    "zh_tw": re.compile(r"(什麼(累了|最想再做|第一次嘗試|最好奇想試)|時的時候|(誰先主動靠近|時機與節奏|我們牽手的方式)裡|也好.{0,30}也好)"),
    "ja": re.compile(r"(にで|をを|がが|にに|を試すなら|と.{0,20}と、)"),
    "ko": re.compile(r"(에에|에서에서|고에|이이라면|다이라면|에이 떠오른다|[가-힣]{1,6}을 시도한다면|[가-힣]{1,6}을 고른다면)"),
    "pt_br": re.compile(r"((mesmo cansados|um pouco ousado|mais seguro para começar) em |\bcompartir\b|\ben la relación\b|\bgostaste\b|\bconta-me\b)"),
    "es": re.compile(r"((incluso cansados|algo atrevido|más seguro para empezar) en )"),
}

TOPICS_BY_TIER: Dict[int, List[Tuple[str, str, str, str, str, str, str, str, str]]] = {
    1: [
        ("daily_rhythm", "daily rhythm", "日常节奏", "日常節奏", "毎日のリズム", "일상 리듬", "ritmo do dia a dia", "ritmo diario", "timing"),
        ("small_gesture", "small everyday gestures", "日常小举动", "日常小舉動", "ささやかな気遣い", "작은 일상 배려", "pequenos gestos", "pequeños gestos", "touch"),
        ("morning_ritual", "morning rituals", "早晨的小仪式", "早晨的小儀式", "朝の小さな習慣", "아침의 작은 의식", "rituais da manhã", "rituales matutinos", "comfort"),
        ("shared_playlist", "a playlist we share", "一起听的歌单", "一起聽的歌單", "二人で聴くプレイリスト", "함께 듣는 플레이리스트", "playlist compartilhada", "lista compartida", "ambience"),
        ("quiet_company", "quiet company", "安静的陪伴", "安靜的陪伴", "静かな寄り添い", "조용히 함께하는 시간", "companhia silenciosa", "compañía silenciosa", "comfort"),
        ("inside_humor", "inside jokes", "只有我们懂的梗", "只有我們懂的哏", "内輪ネタ", "우리만 아는 농담", "piadas internas", "bromas internas", "words"),
        ("weekend_walk", "a slow weekend walk", "周末慢慢散步", "週末慢慢散步", "週末のゆっくり散歩", "주말의 느린 산책", "caminhada lenta no fim de semana", "paseo lento de fin de semana", "timing"),
        ("comfort_food", "small comforts we share", "彼此照顾的小事", "彼此照顧的小事", "二人でほっとする時間", "서로를 편안하게 해주는 작은 배려", "pequenos gestos de carinho", "pequeños gestos de cariño", "comfort"),
        ("sleepy_talk", "bedtime pillow talk", "睡前轻声细语", "睡前輕聲細語", "寝る前のリラックス時間", "잠들기 전 도란도란한 시간", "conversa calma antes de dormir", "charla tranquila antes de dormir", "words"),
    ],
    2: [
        ("date_vibe", "date-night atmosphere", "约会氛围", "約會氛圍", "デートの雰囲気", "데이트 분위기", "clima de encontro", "ambiente de cita", "ambience"),
        ("first_move", "making the first move", "主动靠近的方式", "主動靠近的方式", "先に近づくタイミング", "먼저 다가가는 방식", "dar o primeiro passo", "dar el primer paso", "initiation"),
        ("compliments", "compliments and flirting", "夸奖与轻撩", "誇獎與輕撩", "褒め方と軽い駆け引き", "칭찬과 가벼운 플러팅", "elogios e flerte leve", "elogios y coqueteo", "words"),
        ("eye_contact", "lingering eye contact", "温柔的对视", "溫柔的對視", "長い見つめ合い", "오래 이어지는 눈맞춤", "um olhar demorado", "una mirada sostenida", "tease"),
        ("hand_holding", "holding hands", "牵手的方式", "牽手的方式", "手のつなぎ方", "손잡는 방식", "o jeito de dar as mãos", "la forma de darse la mano", "touch"),
        ("surprise_note", "a surprise note", "意外的小纸条", "意外的小紙條", "思いがけないメモ", "뜻밖의 쪽지", "bilhete surpresa", "nota sorpresa", "words"),
        ("dance_together", "a slow dance together", "两人的慢舞", "兩人的慢舞", "二人のスローダンス", "함께 추는 느린 춤", "uma dança lenta juntos", "un baile lento juntos", "ambience"),
        ("neck_kiss", "a soft kiss on the neck", "落在颈侧的轻吻", "落在頸側的輕吻", "首筋へのやさしいキス", "목에 하는 부드러운 키스", "beijo suave no pescoço", "beso suave en el cuello", "tease"),
        ("public_affection", "affection in public", "公开场合的亲密", "公開場合的親密", "人前でのスキンシップ", "공개적인 애정 표현", "carinho em público", "cariño en público", "public"),
    ],
    3: [
        ("sensory_focus", "sensory details", "感官细节", "感官細節", "感覚の細部", "감각적인 순간", "detalhes sensoriais", "detalles sensoriales", "sensory"),
        ("anticipation", "build-up and teasing", "铺垫与悬念", "鋪墊與懸念", "焦らしと前振り", "기대감과 밀당", "antecipação e provocação", "anticipación y juego", "tease"),
        ("whisper_words", "whispers and low voice", "低语与轻声", "低語與輕聲", "ささやきと低い声", "속삭임과 낮은 목소리", "sussurros e voz baixa", "susurros y voz baja", "words"),
        ("slow_touch", "slow, unhurried touch", "不慌不忙的触碰", "不慌不忙的觸碰", "ゆっくりした触れ方", "서두르지 않는 다정한 손길", "toque devagar", "contacto despacio", "touch"),
        ("lighting_scent", "the mood of a shared space", "两个人相处时的氛围", "兩個人相處時的氛圍", "二人で過ごす空間の雰囲気", "둘이 함께하는 공간의 분위기", "o clima de um espaço a dois", "el ambiente de un espacio compartido", "ambience"),
        ("playful_role", "a playful role switch", "玩笑式的角色对调", "玩笑式的角色對調", "遊び心のある役割交代", "장난스러운 역할 교대", "troca de papéis brincalhona", "cambio de roles juguetón", "fantasy"),
        ("timing_pace", "timing and pace", "时机与节奏", "時機與節奏", "タイミングとテンポ", "타이밍과 템포", "timing e ritmo", "tiempo y ritmo", "pace"),
        ("favorite_place", "our favorite private spot", "我们最喜欢的私密角落", "我們最喜歡的私密角落", "二人のお気に入りの場所", "둘만의 아늑한 공간", "nosso cantinho preferido", "nuestro rincón favorito", "ambience"),
        ("fantasy_share", "a shared fantasy", "心底的小心愿", "心底的小心願", "二人で分かち合う小さな願い", "함께 나누는 작은 상상", "um desejo compartilhado", "un deseo compartido", "fantasy"),
    ],
    4: [
        ("boundaries", "clear and soft boundaries", "清楚而柔和的边界", "清楚而柔和的界線", "はっきりした境界線", "명확하지만 부드러운 경계", "limites claros e suaves", "límites claros y suaves", "consent"),
        ("safe_signal", "a safe signal", "一个安全暗号", "一個安全暗號", "セーフサイン", "안전 신호", "sinal de segurança", "señal de seguridad", "consent"),
        ("check_in", "a quick check-in", "中途的贴心确认", "中途的貼心確認", "途中のやさしい確認", "중간 상태 확인", "uma pausa para confirmar", "una breve pausa para confirmar", "consent"),
        ("bold_wish", "a slightly bolder wish", "一个稍微大胆的愿望", "一個稍微大膽的願望", "少し大胆な願い", "조금 대담한 소망", "desejo um pouco ousado", "deseo algo atrevido", "fantasy"),
        ("aftercare", "aftercare and winding down", "收尾与情绪照料", "收尾與情緒照料", "アフターケア", "마무리 케어", "cuidado depois", "cuidado posterior", "care"),
        ("revisit", "our favorite moments", "心动瞬间的回味", "心動瞬間的回味", "お気に入りの思い出", "좋았던 순간 회상", "nossos momentos favoritos", "nuestros momentos favoritos", "words"),
        ("novelty", "a safe new experiment", "安全感满满的新尝试", "安全感滿滿的新嘗試", "安心できる新しい試み", "안전한 새로운 시도", "uma novidade segura", "una novedad segura", "fantasy"),
        ("energy_match", "a comfortable pace together", "两个人都舒服的相处节奏", "兩個人都舒服的相處步調", "二人に合ったペース", "서로 맞춰 가는 속도", "um ritmo confortável para os dois", "un ritmo cómodo para ambos", "pace"),
        ("privacy", "our private intimacy", "只属于两人的私密感", "只屬於兩人的私密感", "二人だけの秘密の時間", "둘만의 비밀 시간", "nossa intimidade a sós", "nuestra intimidad a solas", "consent"),
    ],
}

SETTINGS: List[Tuple[str, str, str, str, str, str, str]] = [
    ("when you have a quiet moment together", "你们安静地待在一起时", "你們安靜地待在一起時", "二人で静かに過ごせるとき", "둘이 조용히 함께할 때", "quando vocês têm um momento tranquilo juntos", "cuando comparten un momento tranquilo"),
    ("when you both feel playful", "你们都想轻松玩闹时", "你們都想輕鬆玩鬧時", "二人とも少し遊び心があるとき", "둘 다 장난스러운 기분일 때", "quando vocês estão com vontade de brincar", "cuando a los dos les apetece jugar"),
    ("when you're winding down together", "你们一起放松下来时", "你們一起放鬆下來時", "二人でくつろいでいるとき", "함께 느긋하게 쉴 때", "quando vocês estão relaxando juntos", "cuando se relajan juntos"),
    ("when you have time to yourselves", "你们有独处时间时", "你們有獨處時間時", "二人きりで過ごせるとき", "둘만의 시간을 보낼 때", "quando vocês têm um tempo só para vocês", "cuando tienen un rato a solas"),
    ("when you can take your time together", "你们可以不慌不忙地相处时", "你們可以不慌不忙地相處時", "二人でゆっくり過ごせるとき", "서두르지 않고 함께 있을 때", "quando vocês podem aproveitar o tempo sem pressa", "cuando pueden disfrutar sin prisa"),
    ("when you feel especially close", "你们格外亲近时", "你們格外親近時", "いつもより親密に感じるとき", "유난히 가까워졌다고 느낄 때", "quando vocês se sentem especialmente próximos", "cuando se sienten especialmente unidos"),
    ("when you're catching up at the end of the day", "你们在一天结束时聊聊近况", "你們在一天結束時聊聊近況", "一日の終わりに近況を話すとき", "하루를 마무리하며 이야기를 나눌 때", "quando vocês conversam no fim do dia", "cuando se ponen al día al final del día"),
    ("when you'd like to make each other smile", "你们想逗对方开心时", "你們想逗對方開心時", "二人で笑い合いたいとき", "서로를 웃게 해주고 싶을 때", "quando vocês querem fazer o outro sorrir", "cuando quieren sacarse una sonrisa"),
    ("when you're enjoying a little closeness", "你们享受亲密相伴时", "你們享受親密相伴時", "寄り添って過ごすとき", "다정하게 기대어 있을 때", "quando vocês estão curtindo a proximidade", "cuando disfrutan de estar cerca"),
    ("when you're in the mood to talk", "你们想聊聊天时", "你們想聊聊天時", "ゆっくり話したいとき", "편하게 이야기를 나누고 싶을 때", "quando vocês estão com vontade de conversar", "cuando les apetece conversar"),
    ("when you're reconnecting after time apart", "你们分别一阵后重新靠近时", "你們分開一陣後重新靠近時", "久しぶりに一緒に過ごすとき", "한동안 떨어져 있다가 다시 만났을 때", "quando vocês se reconectam depois de um tempo separados", "cuando vuelven a conectar tras pasar un tiempo separados"),
    ("when you're open to trying something new", "你们愿意一起尝试新鲜事时", "你們願意一起嘗試新鮮事時", "新しいことを一緒に試してみたいとき", "새로운 것을 함께 시도해보고 싶을 때", "quando vocês estão abertos a experimentar algo novo", "cuando les apetece probar algo nuevo"),
]

OPTION_ARCHETYPES: Dict[str, List[Tuple[str, str, str, str, str, str, str]]] = {
    "open": [
        ("Tell me the first thing that comes to mind", "先说你第一个想到的答案", "先說你第一個想到的答案", "まず思いついたことを教えて", "먼저 떠오르는 걸 말해줘", "Diga o que vem à mente primeiro", "Di lo primero que se te ocurra"),
        ("Give me the little story behind it", "讲讲背后的小故事", "講講背後的小故事", "その背景の小さな話を聞かせて", "그 뒤의 작은 이야기를 들려줘", "Conte a história por trás disso", "Cuéntame la pequeña historia detrás de eso"),
        ("Answer in one word, then explain", "用一个词回答，再解释一下", "用一個詞回答，再解釋一下", "一言で答えてから、理由を話して", "한 단어로 답한 뒤 설명해줘", "Responda em uma palavra e explique", "Responde con una palabra y luego explica"),
        ("Ask me the same question back", "把同一个问题也抛给我", "把同一個問題也拋給我", "同じ質問を私にも返して", "같은 질문을 나에게도 해줘", "Faça a mesma pergunta de volta para mim", "Hazme la misma pregunta a mí"),
    ],
    "pace": [
        ("Slow, with room to breathe", "慢一点，留点呼吸的空间", "慢一點，留點呼吸的空間", "ゆっくり、間を大切に", "천천히, 숨 고를 틈 두기", "Devagar, com espaço para respirar", "Despacio, con espacio para respirar"),
        ("Playful and a little unpredictable", "带点俏皮，不按常理", "帶點俏皮，不按常理", "軽やかに、少し意外性を", "장난기 있게, 조금은 뜻밖에", "Brincalhão e um pouco imprevisível", "Juguetón y algo imprevisible"),
        ("Build slowly, then let go", "慢慢铺垫，再顺势放开", "慢慢鋪墊，再順勢放開", "徐々に高めて、あとは流れに", "서서히 끌어올리고 흐르는 대로", "Aquecer aos poucos e depois soltar", "Calentar poco a poco y luego soltarse"),
        ("Follow whatever the moment asks for", "跟着当下的感觉走", "跟著當下的感覺走", "その時の空気に任せる", "그 순간의 느낌에 맡기기", "Seguir o que o momento pedir", "Seguir lo que pida el momento"),
    ],
    "consent": [
        ("A simple yes-or-no check", "简单确认一句要不要", "簡單確認一句要不要", "イエス・ノーでサクッと確認", "짧은 예/아니오로 확인", "Confirmar com um sim ou não", "Confirmar con un sí o no"),
        ("Agree on a safe word first", "先约好一个安全暗号", "先約好一個安全暗號", "先にセーフワードを決める", "먼저 안전 신호 정하기", "Combinar antes uma palavra de segurança", "Acordar antes una palabra de seguridad"),
        ("Make it easy to pause anytime", "让随时暂停变得很容易", "讓隨時暫停變得很容易", "いつでも止めやすくしておく", "언제든 멈추기 쉽게 하기", "Deixar fácil pausar quando quiser", "Hacer fácil pausar cuando quiera"),
        ("Talk about the limit before we start", "开始前先把界限说清", "開始前先把界線說清", "始める前に境界を話しておく", "시작 전에 경계 얘기하기", "Falar dos limites antes de começar", "Hablar de los límites antes de empezar"),
    ],
    "comfort": [
        ("Stay close and cuddle quietly", "靠在一起安静抱一会儿", "靠在一起安靜抱一會兒", "静かに寄り添ってハグする", "조용히 가까이 안아주기", "Ficar juntinho num abraço calmo", "Quedarse abrazados en calma"),
        ("Share warm tea or coffee slowly", "慢慢分享一杯热茶或咖啡", "慢慢分享一杯熱茶或咖啡", "温かいお茶やコーヒーをゆっくり楽しむ", "따뜻한 차나 커피를 천천히 나눠 마시기", "Tomar um chá ou café quentinho sem pressa", "Compartir un té o café tibio sin prisa"),
        ("Share one honest highlight", "各自说一个最喜欢的瞬间", "各自說一個最喜歡的瞬間", "良かった瞬間を一つずつ話す", "좋았던 순간 하나씩 나누기", "Contar um ponto alto cada um", "Compartir un momento favorito"),
        ("Rest side by side, no talk", "并排躺着，什么也不用说", "並排躺著，什麼也不用說", "何も話さず並んで休む", "말없이 나란히 누워 쉬기", "Descansar lado a lado em silêncio", "Descansar uno al lado del otro en silencio"),
    ],
    "morning": [
        ("Stay in bed a few extra minutes together", "赖在被窝里多靠几分钟", "賴在被窩裡多靠幾分鐘", "もう少しだけベッドの中で寄り添う", "이불 속에서 몇 분만 더 껴안고 있기", "Ficar na cama mais alguns minutos juntinhos", "Quedarse en la cama unos minutos más juntos"),
        ("Make warm coffee or tea for each other", "为彼此泡一杯温热的咖啡或茶", "為彼此泡一杯溫熱的咖啡或茶", "温かいコーヒーやお茶をいれ合う", "서로를 위해 따뜻한 커피나 차 내리기", "Preparar um café ou chá quentinho para o outro", "Preparar un café o té tibio para el otro"),
        ("A soft forehead kiss before getting up", "起床前先落下一个早安额头吻", "起床前先落下一個早安額頭吻", "起きる前におでこへやさしいキス", "일어나기 전에 이마에 부드러운 모닝 키스", "Um beijo suave na testa antes de levantar", "Un beso suave en la frente antes de levantarse"),
        ("Share the first thought on your mind today", "说说今天醒来想到的第一件事", "說說今天醒來想到的第一件事", "今日最初に浮かんだことを話す", "오늘 눈 뜨자마자 떠오른 생각 나누기", "Contar o primeiro pensamento do dia", "Contar el primer pensamiento del día"),
    ],
    "walk": [
        ("Stroll hand in hand down a quiet street", "牵着手走一条安静的小路", "牽著手走一條安靜的小路", "静かな通りを手をつないで歩く", "조용한 골목을 손잡고 천천히 걷기", "Andar de mãos dadas por uma rua tranquila", "Pasear de la mano por una calle tranquila"),
        ("Stop for warm drinks and sit close", "停下来买杯热饮靠着坐一会儿", "停下來買杯熱飲靠著坐一會兒", "温かい飲み物を買って隣でひと休み", "따뜻한 음료를 사서 나란히 앉아 쉬기", "Parar para uma bebida quente e sentar pertinho", "Parar por una bebida tibia y sentarse cerca"),
        ("Share earbuds and listen to one song together", "戴着同一副耳机听一首歌", "戴著同一副耳機聽一首歌", "イヤホンを片方ずつ分けて一曲聴く", "이어폰을 한쪽씩 나눠 끼고 노래 듣기", "Dividir o fone e ouvir uma música juntos", "Compartir auriculares y escuchar una canción"),
        ("Head back early just to cuddle at home", "早点回家躲进被窝抱在一起", "早點回家躲進被窩抱在一起", "早めに帰って家でゆっくり寄り添う", "일찍 집에 돌아와 편하게 껴안고 쉬기", "Voltar mais cedo só para ficar agarradinhos em casa", "Volver pronto solo para abrazarse en casa"),
    ],
    "care": [
        ("A warm towel and a glass of water", "一条温毛巾和一杯水", "一條溫毛巾和一杯水", "温かいタオルとコップの水", "따뜻한 수건과 물 한 잔", "Toalha morna e um copo d'água", "Toalla tibia y un vaso de agua"),
        ("Stay close, no words needed", "靠在一起，不用说话", "靠在一起，不用說話", "言わずに寄り添う", "말없이 가까이 있기", "Ficar por perto, sem palavras", "Quedarse cerca, sin palabras"),
        ("Tell me one thing you loved", "告诉我一个你喜欢的瞬间", "告訴我一個你喜歡的瞬間", "良かった瞬間を一つ教えて", "좋았던 순간 하나 말해줘", "Me conta um momento de que você gostou", "Cuéntame un momento que te gustó"),
        ("Rest until we feel normal again", "一起休息到缓过来", "一起休息到緩過來", "一緒に休んで平常に戻る", "함께 쉬며 원래대로 돌아오기", "Descansar até voltar ao normal", "Descansar hasta volver a lo normal"),
    ],
    "touch": [
        ("Fingers brushing hair back", "指尖轻轻拨开碎发", "指尖輕輕撥開碎髮", "指先で髪をなぞる", "손끝으로 머리카락 쓸어주기", "Dedos afastando o cabelo", "Dedos apartando el pelo"),
        ("A hand resting on the lower back", "手掌轻轻搭在后腰", "手掌輕輕搭在後腰", "手を腰にそっと添える", "손을 허리에 살짝 얹기", "Mão pousada na parte baixa das costas", "Mano apoyada en la parte baja de la espalda"),
        ("Slow circles on the palm", "在掌心慢慢画圈", "在掌心慢慢畫圈", "手のひらにゆっくり円を描く", "손바닥에 천천히 원 그리기", "Círculos lentos na palma da mão", "Círculos lentos en la palma"),
        ("Foreheads touching for a while", "额头靠着额头待一会儿", "額頭靠著額頭待一會兒", "額を合わせて少しいる", "이마 맞대고 잠시 있기", "Testas encostadas por um instante", "Frentes juntas un instante"),
    ],
    "sensory": [
        ("Soft fabric against skin", "柔软面料贴着皮肤", "柔軟面料貼著皮膚", "やわらかい布が肌に触れる", "부드러운 천이 피부에 닿는 느낌", "Tecido macio contra a pele", "Tela suave contra la piel"),
        ("Warm breath on the neck", "温热的气息落在颈侧", "溫熱的氣息落在頸側", "温かい息が首に触れる", "따뜻한 숨결이 목에 닿기", "Hálito quente no pescoço", "Aliento cálido en el cuello"),
        ("The smell of fresh laundry", "刚晒过被子的味道", "剛曬過被子的味道", "洗いたての布の香り", "빨래한 이불 냄새", "Cheiro de roupa limpa", "Olor a ropa limpia"),
        ("A low voice close to my ear", "贴近耳边压低的声音", "貼近耳邊壓低的聲音", "耳もとで低い声", "귓가에 낮은 목소리", "Voz baixa bem perto do ouvido", "Voz baja junto al oído"),
    ],
    "words": [
        ("Say it straight, no pressure", "直接说出来，不施加压力", "直接說出來，不施加壓力", "そのまま言う、プレッシャーなしで", "부담 없이 솔직하게 말하기", "Dizer direto, sem pressão", "Decirlo directo, sin presión"),
        ("Leave a short note to find later", "留张小纸条，等会儿再发现", "留張小紙條，等會兒再發現", "小さなメモを残して後で見つける", "쪽지 남겨 나중에 보게 하기", "Deixar um bilhete para achar depois", "Dejar una nota para encontrar después"),
        ("Whisper it, just for the two of us", "只说给我们两个人听", "只說給我們兩個人聽", "二人だけにささやく", "우리 둘만 듣게 속삭이기", "Sussurrar só para nós dois", "Susurrar solo para los dos"),
        ("Show it instead of saying it", "不用说，用行动表示", "不用說，用行動表示", "言葉ではなく動作で示す", "말 대신 행동으로 보이기", "Mostrar em vez de dizer", "Mostrar en lugar de decir"),
    ],
    "ambience": [
        ("Dim the lights and slow the music", "调暗灯光，放慢音乐", "調暗燈光，放慢音樂", "照明を落として音楽をゆっくりに", "조명 낮추고 음악 느리게", "Luz baixa e música mais lenta", "Luz baja y música más lenta"),
        ("A candle and a clean, quiet room", "一支蜡烛，干净安静的房间", "一支蠟燭，乾淨安靜的房間", "ろうそくと静かな部屋", "촛불 켜고 조용한 방", "Vela e um quarto limpo e silencioso", "Vela y una habitación limpia y tranquila"),
        ("Warm blankets and no screens", "暖毯子，不看屏幕", "暖毯子，不看螢幕", "温かい毛布と画面なし", "따뜻한 담요에 화면 없이", "Mantas quentes e sem telas", "Mantas cálidas y sin pantallas"),
        ("Open the window, let the night in", "打开窗，让夜色进来", "打開窗，讓夜色進來", "窓を開けて夜を入れる", "창 열고 밤을 들이다", "Abrir a janela para a noite entrar", "Abrir la ventana y dejar entrar la noche"),
    ],
    "initiation": [
        ("Close the distance first", "先靠近一点", "先靠近一點", "まず距離を縮める", "먼저 가까이 다가가기", "Chegar mais perto primeiro", "Acercarse primero"),
        ("Wait for a small signal", "等一个小信号", "等一個小訊號", "小さな合図を待つ", "작은 신호 기다리기", "Esperar um pequeno sinal", "Esperar una pequeña señal"),
        ("Ask permission in a playful way", "用玩笑的方式征得同意", "用玩笑的方式徵得同意", "遊び心で許可を尋ねる", "장난스럽게 허락 구하기", "Pedir permissão de forma brincalhona", "Pedir permiso de forma juguetona"),
        ("Let them come to me", "等对方主动", "等對方主動", "相手から来るのを待つ", "상대가 먼저 오게 두기", "Deixar que venha até mim", "Dejar que venga hacia mí"),
    ],
    "tease": [
        ("Hold back a little, then give in", "先忍一下，再顺势回应", "先忍一下，再順勢回應", "少し焦らしてから応じる", "조금 애태우고 반응하기", "Segurar um pouco e depois ceder", "Contener un poco y luego ceder"),
        ("A pause before the kiss", "在吻之前停一下", "在吻之前停一下", "キスの前に一拍おく", "키스 전에 한 박자 멈추기", "Uma pausa antes do beijo", "Una pausa antes del beso"),
        ("Laugh together and try again", "一起笑出来，再来一次", "一起笑出來，再來一次", "一緒に笑ってもう一度", "함께 웃고 다시 해보기", "Rir juntos e tentar de novo", "Reírse juntos e intentarlo de nuevo"),
        ("Say half and let them guess", "只说一半，让对方猜", "只說一半，讓對方猜", "半分だけ言ってあとは推させる", "절반만 말하고 맞히게 하기", "Dizer metade e deixar adivinhar", "Decir la mitad y dejar adivinar"),
    ],
    "public": [
        ("A hand held where others can see", "在别人看得见的地方牵手", "在別人看得見的地方牽手", "人前で手をつなぐ", "사람들 앞에서 손 잡기", "Mãos dadas onde todos veem", "Manos tomadas donde todos ven"),
        ("A quick kiss, then act casual", "飞快亲一下，然后装没事", "飛快親一下，然後裝沒事", "さっとキスして平常を装う", "훌쩍 키스하고 태연하게", "Beijo rápido e fingir normalidade", "Beso rápido y actuar con normalidad"),
        ("Whisper where only they hear", "凑到只有对方听得见的地方", "湊到只有對方聽得見的地方", "相手だけ聞こえる位置でささやく", "상대만 듣게 귓가에 속삭이기", "Sussurrar onde só ele ouve", "Susurrar donde solo él oye"),
        ("Save it for when we are alone", "留到只剩我们俩的时候", "留到只剩我們倆的時候", "二人きりの時に取っておく", "둘만 있을 때 아껴두기", "Guardar para quando estivermos sozinhos", "Guardarlo para cuando estemos solos"),
    ],
    "fantasy": [
        ("Share one small wish out loud", "说出一个小小的愿望", "說出一個小小的願望", "小さな願望を一つ口にする", "작은 소원 하나 말하기", "Compartir um pequeno desejo", "Compartir un pequeño deseo"),
        ("Write it down and reveal together", "写下来，再一起揭晓", "寫下來，再一起揭曉", "書いてから一緒に見る", "적어두고 함께 보기", "Escrever e revelar juntos", "Escribirlo y revelarlo juntos"),
        ("Pick a scene from a film", "挑一个电影里的场景", "挑一個電影裡的場景", "映画の一場面を選ぶ", "영화 장면 하나 고르기", "Escolher uma cena de filme", "Elegir una escena de película"),
        ("Start with something new but simple", "从简单又新鲜的事开始", "從簡單又新鮮的事開始", "新しくて簡単なことから", "새롭고 쉬운 것부터", "Começar com algo novo e simples", "Empezar con algo nuevo y sencillo"),
    ],
    "timing": [
        ("Right after a good dinner", "刚吃完一顿好饭", "剛吃完一頓好飯", "おいしい夕食のあと", "맛있는 저녁 식사 뒤", "Logo após um bom jantar", "Justo después de una buena cena"),
        ("On a slow, quiet morning", "在不赶时间的早晨", "在不趕時間的早晨", "ゆっくりした朝に", "여유로운 아침에", "Numa manhã sem pressa", "En una mañana sin prisa"),
        ("Late at night, before sleep", "深夜入睡前", "深夜入睡前", "眠る前の夜更けに", "잠들기 전 밤늦게", "Noite alta, antes de dormir", "De noche, antes de dormir"),
        ("Whenever the mood arrives", "等兴致来的时候", "等興致來的時候", "気分が来た時に", "기분이 오면 그때", "Quando o clima chegar", "Cuando llegue el momento"),
    ],
    "hand_holding": [
        ("Lace fingers and take a slow walk", "十指相扣，慢慢散步", "十指相扣，慢慢散步", "指を絡めてゆっくり歩く", "손가락을 깍지 끼고 천천히 걷기", "Entrelaçar os dedos e caminhar sem pressa", "Entrelazar los dedos y pasear sin prisa"),
        ("Hold hands and trace a thumb over their palm", "牵着手，用拇指轻轻摩挲对方掌心", "牽著手，用拇指輕輕摩挲對方掌心", "手をつないで、親指で手のひらをそっとなぞる", "손을 잡고 엄지로 손바닥을 부드럽게 쓸기", "Dar as mãos e acariciar a palma com o polegar", "Tomarse de la mano y acariciar la palma con el pulgar"),
        ("Give their hand a gentle squeeze while you talk", "聊天时轻轻握一下对方的手", "聊天時輕輕握一下對方的手", "話しながら相手の手をそっと握る", "이야기하며 상대의 손을 살며시 쥐기", "Apertar a mão da pessoa com carinho enquanto conversam", "Apretar suavemente la mano de tu pareja mientras hablan"),
        ("Sit close with your hands intertwined", "靠在一起坐着，十指交握", "靠在一起坐著，十指交握", "寄り添って座り、指を絡める", "가까이 앉아 손가락을 깍지 끼기", "Sentar juntinhos com os dedos entrelaçados", "Sentarse juntos con los dedos entrelazados"),
    ],
    "dance": [
        ("Put on one song and sway close together", "放一首歌，靠在一起轻轻摇摆", "放一首歌，靠在一起輕輕搖擺", "一曲かけて、寄り添いながら揺れる", "노래 한 곡에 맞춰 가까이서 천천히 흔들리기", "Colocar uma música e dançar bem juntinhos", "Poner una canción y bailar muy cerca"),
        ("Let one choose the song and the other lead", "一个人选歌，另一个人带着跳", "一個人選歌，另一個人帶著跳", "一人が曲を選び、もう一人がリードする", "한 사람이 노래를 고르고 다른 사람이 이끌기", "Uma pessoa escolhe a música e a outra conduz", "Una persona elige la canción y la otra guía"),
        ("Try a playful dance together in the kitchen", "在厨房里一起随意跳一段", "在廚房裡一起隨意跳一段", "キッチンで二人で気軽に踊る", "주방에서 함께 가볍게 춤추기", "Dançar juntos de brincadeira na cozinha", "Bailar juntos de forma divertida en la cocina"),
        ("Slow dance without worrying about the steps", "慢慢跳，不用在意舞步", "慢慢跳，不用在意舞步", "ステップを気にせずゆっくり踊る", "동작은 신경 쓰지 말고 천천히 춤추기", "Dançar devagar sem se preocupar com os passos", "Bailar despacio sin preocuparse por los pasos"),
    ],
    "note": [
        ("Leave a handwritten note where they will find it", "手写一张小纸条，放在对方会发现的地方", "手寫一張小紙條，放在對方會發現的地方", "相手が見つける場所に手書きのメモを残す", "상대가 발견할 곳에 손편지 남기기", "Deixar um bilhete escrito à mão onde a pessoa vai encontrar", "Dejar una nota escrita a mano donde la encontrará"),
        ("Write one thing you would love to do together", "写下一件你们想一起做的事", "寫下一件你們想一起做的事", "一緒にしたいことを一つ書く", "함께 하고 싶은 일을 하나 적기", "Escrever algo que vocês gostariam de fazer juntos", "Escribir algo que les gustaría hacer juntos"),
        ("Hide a playful message in their pocket", "在对方口袋里藏一张俏皮的小纸条", "在對方口袋裡藏一張俏皮的小紙條", "相手のポケットに遊び心のあるメモを忍ばせる", "상대 주머니에 장난스러운 쪽지 숨겨두기", "Esconder um recado brincalhão no bolso da pessoa", "Esconder un mensaje juguetón en el bolsillo de tu pareja"),
        ("Send a short voice note with a sweet thought", "发一段简短语音，说句贴心的话", "傳一段簡短語音，說句貼心的話", "優しい一言を短いボイスメッセージで送る", "다정한 말을 짧은 음성 메시지로 보내기", "Enviar um áudio curto com uma mensagem carinhosa", "Enviar una nota de voz breve con un mensaje cariñoso"),
    ],
}

TOPIC_OPTION_GROUPS: Dict[str, str] = {
    "daily_rhythm": "timing",
    "small_gesture": "touch",
    "morning_ritual": "morning",
    "shared_playlist": "ambience",
    "quiet_company": "comfort",
    "inside_humor": "words",
    "weekend_walk": "walk",
    "comfort_food": "comfort",
    "sleepy_talk": "words",
    "date_vibe": "clothing_flair",
    "first_move": "initiation",
    "compliments": "words",
    "eye_contact": "gaze_action",
    "hand_holding": "hand_holding",
    "surprise_note": "note",
    "dance_together": "dance",
    "neck_kiss": "tease_body",
    "public_affection": "public",
    "sensory_focus": "sensory",
    "anticipation": "tease_body",
    "whisper_words": "words",
    "slow_touch": "touch",
    "lighting_scent": "ambience",
    "playful_role": "roleplay_line",
    "timing_pace": "pace",
    "favorite_place": "ambience",
    "fantasy_share": "fantasy",
    "boundaries": "consent",
    "safe_signal": "consent",
    "check_in": "consent",
    "bold_wish": "fantasy",
    "aftercare": "care",
    "revisit": "words",
    "novelty": "fantasy",
    "energy_match": "pace",
    "privacy": "consent",
}

PROMPT_TEMPLATES: Dict[str, List[str]] = {
    "en": [
        "{setting}, which choice about {topic} would {p1} enjoy most?",
        "{setting}, what about {topic} would feel most natural to {p1}?",
        "{setting}, which part of {topic} would {p1} enjoy most?",
        "{setting}, what would make {topic} feel meaningful to {p1}?",
        "{setting}, how would {p1} prefer to approach {topic}?",
        "{setting}, which option about {topic} would {p1} choose first?",
        "{setting}, what would help {p1} feel at ease with {topic}?",
        "{setting}, which choice about {topic} feels most like {p1}?",
        "{setting}, what small detail about {topic} would {p1} notice most?",
        "{setting}, what about {topic} could help you and {p1} feel closer?",
        "{setting}, what would {p1} like you to understand about {topic}?",
        "{setting}, where would you and {p1} begin with {topic}?",
    ],
    "zh": [
        "{setting}，聊到{topic}，哪种选择最合{p1}心意？",
        "{setting}，关于{topic}，{p1}最在意的是什么？",
        "{setting}，如果由{p1}来选，{topic}会是什么样子？",
        "{setting}，聊起{topic}，{p1}最期待哪一部分？",
        "{setting}，关于{topic}，怎样做会让{p1}更安心？",
        "{setting}，{p1}会怎样描述理想中的{topic}？",
        "{setting}，在{topic}这件事上，{p1}希望你留意什么？",
        "{setting}，关于{topic}，{p1}最先在意什么？",
        "{setting}，哪种关于{topic}的选择最符合{p1}的心意？",
        "{setting}，怎样安排{topic}，会让{p1}觉得舒服自在？",
        "{setting}，关于{topic}，{p1}更喜欢怎样的节奏？",
        "{setting}，如果能一起决定{topic}，{p1}会先选什么？",
    ],
    "zh_tw": [
        "{setting}，聊到{topic}，哪種選擇最合{p1}心意？",
        "{setting}，關於{topic}，{p1}最在意的是什麼？",
        "{setting}，如果由{p1}來選，{topic}會是什麼樣子？",
        "{setting}，聊起{topic}，{p1}最期待哪一部分？",
        "{setting}，關於{topic}，怎麼做會讓{p1}更安心？",
        "{setting}，{p1}會怎麼描述理想中的{topic}？",
        "{setting}，在{topic}這件事上，{p1}希望你留意什麼？",
        "{setting}，關於{topic}，{p1}最先在意什麼？",
        "{setting}，哪種關於{topic}的選擇最符合{p1}的心意？",
        "{setting}，怎麼安排{topic}，會讓{p1}覺得舒服自在？",
        "{setting}，關於{topic}，{p1}更喜歡怎樣的步調？",
        "{setting}，如果能一起決定{topic}，{p1}會先選什麼？",
    ],
    "ja": [
        "{setting}、{topic}について{p1}が心地よく感じるのはどれ？",
        "{setting}、{topic}の中で{p1}が大切にしたいのは？",
        "{setting}、{p1}なら{topic}をどう楽しみたい？",
        "{setting}、{topic}について{p1}が一番楽しみにするのは？",
        "{setting}、{topic}で{p1}が安心できるのはどんな形？",
        "{setting}、{p1}にとって理想の{topic}はどんな感じ？",
        "{setting}、{topic}について{p1}が気にかけてほしいことは？",
        "{setting}、{topic}なら{p1}は何を選びたい？",
        "{setting}、{topic}について{p1}が最初に思い浮かべるのは？",
        "{setting}、{p1}にとって{topic}が心地よくなる工夫は？",
        "{setting}、二人らしい{topic}にするなら、{p1}は何を選ぶ？",
        "{setting}、{topic}について{p1}があなたに知ってほしいのは？",
    ],
    "ko": [
        "{setting}, {topic}에 관해 {p1}에게 가장 잘 맞는 선택은 무엇일까?",
        "{setting}, {topic}에 관한 선택 중 {p1}의 마음에 가장 드는 것은?",
        "{setting}, {topic}에 대해 {p1}에게 가장 중요한 건 무엇일까?",
        "{setting}, {topic}에 관해 {p1}에게 가장 편안한 방식은 무엇일까?",
        "{setting}, {p1}의 취향에 가장 가까운 {topic}의 모습은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}에게 부담이 적은 시작은 무엇일까?",
        "{setting}, {topic}에서 {p1}에게 가장 기대되는 부분은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}에게 가장 자연스러운 선택은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}의 마음을 가장 잘 보여 주는 선택은?",
        "{setting}, {topic}에 관해 {p1}에게 작은 설렘을 줄 선택은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}에게 가장 편안한 속도는 어느 쪽일까?",
        "{setting}, {topic}에 관해 {p1}의 마음을 읽으려면 무엇을 살펴야 할까?",
    ],
    "pt_br": [
        "{setting}, qual escolha sobre {topic} combina mais com {p1}?",
        "{setting}, o que parece mais natural para {p1} em relação a {topic}?",
        "{setting}, de qual parte de {topic} {p1} gostaria mais?",
        "{setting}, o que tornaria {topic} especialmente significativo para {p1}?",
        "{setting}, de que maneira {p1} preferiria aproveitar {topic}?",
        "{setting}, qual opção {p1} escolheria primeiro ao falar de {topic}?",
        "{setting}, o que ajudaria {p1} a se sentir à vontade com {topic}?",
        "{setting}, qual opção sobre {topic} parece mais a cara de {p1}?",
        "{setting}, que pequeno detalhe de {topic} chamaria mais a atenção de {p1}?",
        "{setting}, o que em {topic} poderia aproximar você e {p1}?",
        "{setting}, o que {p1} gostaria que você entendesse sobre {topic}?",
        "{setting}, por onde você e {p1} começariam com {topic}?",
    ],
    "es": [
        "{setting}, ¿qué opción sobre {topic} encaja mejor con {p1}?",
        "{setting}, ¿qué le resultaría más natural a {p1} respecto a {topic}?",
        "{setting}, ¿qué parte de {topic} disfrutaría más {p1}?",
        "{setting}, ¿qué haría que {topic} fuera especialmente significativo para {p1}?",
        "{setting}, ¿qué manera de disfrutar {topic} preferiría {p1}?",
        "{setting}, ¿qué opción elegiría primero {p1} al hablar de {topic}?",
        "{setting}, ¿qué ayudaría a {p1} a sentirse a gusto con {topic}?",
        "{setting}, ¿qué opción sobre {topic} se parece más a lo que prefiere {p1}?",
        "{setting}, ¿qué pequeño detalle de {topic} llamaría más la atención de {p1}?",
        "{setting}, ¿qué aspecto de {topic} podría acercarte más a {p1}?",
        "{setting}, ¿qué le gustaría a {p1} que entendieras sobre {topic}?",
        "{setting}, ¿por dónde empezarías con {p1} al hablar de {topic}?",
    ],
}


@dataclass
class QuizItem:
    id: str
    tier: int
    tags: List[str]
    prompt: str
    options: List[str]
    source: str = ""
    source_id: str = ""
    license: str = ""
    license_url: str = ""
    source_url: str = ""


def normalize_text(text: str) -> str:
    return re.sub(r"[\s\W_]+", "", text.lower().strip())


def char_ngrams(text: str, n: int = 4) -> Set[str]:
    norm = normalize_text(text)
    if len(norm) < n:
        return {norm} if norm else set()
    return {norm[i : i + n] for i in range(len(norm) - n + 1)}


def jaccard_similarity(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return (len(a & b) / union) if union else 0.0


def passes_quality_gate(prompts: Dict[str, str], options: Dict[str, List[str]]) -> bool:
    for lang in LOCALES:
        opts = options.get(lang, [])
        if len(opts) != 4 or len(set(opts)) != 4:
            return False
        blob = prompts[lang] + " " + " ".join(opts)
        if RAW_KEY_LEAK_RE.search(blob):
            return False
        if GRAMMAR_RE[lang].search(prompts[lang]):
            return False
        if lang == "es" and PORTUGUESE_ONLY_RE.search(blob):
            return False
        if lang == "pt_br" and SPANISH_ONLY_RE.search(blob):
            return False
    ja_blob = prompts["ja"] + " " + " ".join(options["ja"])
    zh_blob = prompts["zh"] + " " + " ".join(options["zh"])
    zh_tw_blob = prompts["zh_tw"] + " " + " ".join(options["zh_tw"])
    ko_blob = prompts["ko"] + " " + " ".join(options["ko"])
    if JA_SIMPLIFIED_RE.search(ja_blob) or ZH_TW_SIMPLIFIED_RE.search(zh_tw_blob):
        return False
    if CANTONESE_LEAK_RE.search(zh_blob) or CANTONESE_LEAK_RE.search(zh_tw_blob):
        return False
    if not HANGUL_RE.search(ko_blob):
        return False
    return True


def build_source_items() -> Tuple[Dict[str, List[QuizItem]], int]:
    """把带开源许可的原题转成七语对齐的 QuizItem 列表，并按 option_group 匹配选项。"""
    validate_source_bank(expected_locales_count=len(LOCALES))
    bundles: Dict[str, List[QuizItem]] = {lang: [] for lang in LOCALES}
    rejected = 0
    rejected_ids: List[str] = []
    seq = 0

    for item in SOURCE_ITEMS:
        meta = SOURCES[item["source"]]
        custom_opts = item.get("options") or SOURCE_OPTIONS.get(item["source_id"])
        if custom_opts:
            options = {lang: [row[i] for row in custom_opts] for i, lang in enumerate(LOCALES)}
        else:
            group_key = item.get("option_group", "open")
            group = OPTION_ARCHETYPES.get(group_key, OPTION_ARCHETYPES["open"])
            options = {lang: [row[i] for row in group] for i, lang in enumerate(LOCALES)}

        prompts = {lang: item["prompts"][i] for i, lang in enumerate(LOCALES)}

        if not passes_quality_gate(prompts, options):
            rejected += 1
            rejected_ids.append(item["source_id"])
            continue

        seq += 1
        for lang in LOCALES:
            bundles[lang].append(
                QuizItem(
                    id=f"src_{seq:03d}",
                    tier=int(item["tier"]),
                    tags=list(item["tags"]),
                    prompt=prompts[lang],
                    options=options[lang],
                    source=item["source"],
                    source_id=item["source_id"],
                    license=meta["license"],
                    license_url=meta["license_url"],
                    source_url=meta["source_url"],
                )
            )
    if rejected_ids:
        raise ValueError("源题库条目未通过语言质量检查: " + ", ".join(rejected_ids))
    return bundles, rejected


def build_matrix_candidates(target_count: int, seed: int = 2026):
    all_topics = {t[0] for rows in TOPICS_BY_TIER.values() for t in rows}
    validate_interaction_bank(expected_topics=all_topics, locale_count=len(LOCALES))

    rng = random.Random(seed)
    topics = [(tier, t) for tier, rows in TOPICS_BY_TIER.items() for t in rows]
    combos = list(itertools.product(topics, SETTINGS, range(len(PROMPT_TEMPLATES["en"]))))
    rng.shuffle(combos)

    candidates = []
    lang_index = {lang: i for i, lang in enumerate(LOCALES)}
    idx = 0

    while len(candidates) < target_count * 8 and idx < len(combos):
        (tier, topic), setting, tmpl_idx = combos[idx]
        idx += 1
        s_idx = SETTINGS.index(setting)
        # Avoid time-of-day contradictions (e.g. morning rituals at the end of the day).
        if topic[0] == "morning_ritual" and s_idx in (2, 6):
            continue
        app_tag, _ = TOPIC_INTERACTION[topic[0]]
        option_group = TOPIC_OPTION_GROUPS[topic[0]]
        if option_group in INTERACTIVE_OPTION_GROUPS:
            raw_opts = INTERACTIVE_OPTION_GROUPS[option_group]
        else:
            raw_opts = OPTION_ARCHETYPES[option_group]

        # 动作组已扩充到 >4 项：随机抽 4 项，让同一动作组下的不同题
        # 拿到不同选项组合，避免"题干不同但四个选项完全一样"被去重门拦截。
        if len(raw_opts) > 4:
            order = rng.sample(range(len(raw_opts)), 4)
        else:
            order = [0, 1, 2, 3]
            rng.shuffle(order)

        prompts: Dict[str, str] = {}
        options: Dict[str, List[str]] = {}
        for lang in LOCALES:
            pos = lang_index[lang]
            prompts[lang] = PROMPT_TEMPLATES[lang][tmpl_idx].format(
                p1="{p1}",
                topic=topic[pos + 1],
                setting=setting[pos],
            )
            if lang in ("en", "pt_br", "es"):
                core = prompts[lang]
                for ci, ch in enumerate(core):
                    if ch.isalpha():
                        prompts[lang] = core[:ci] + ch.upper() + core[ci + 1:]
                        break
            options[lang] = [raw_opts[i][pos] for i in order]

        scene_code = f"s{s_idx:02d}"
        # tags[0] 保留主题码（供分布统计）；app 互动标签放在末位，
        # ConsentFilter/TagDisplayMapper 会对全部 tags 做匹配。
        tags = [
            topic[0], f"a{tmpl_idx:02d}", scene_code,
            f"tier_{tier}", app_tag,
        ]
        candidates.append((tier, tags, prompts, options))

    return candidates


def deduplicate_and_select(
    candidates,
    target_total: int,
    sim_threshold: float,
    base_count: int = 30,
    existing_bundles: Dict[str, List[QuizItem]] | None = None,
    source_rejected: int = 0,
):
    accepted: Dict[str, List[QuizItem]] = {
        lang: list((existing_bundles or {}).get(lang, [])) for lang in LOCALES
    }
    seed_count = len(accepted["en"])
    seen_exact: Set[str] = {normalize_text(x.prompt) for x in accepted["en"]}
    accepted_ngrams: List[Tuple[Set[str], Set[str]]] = [
        (char_ngrams(x.prompt, n=4), char_ngrams(" ".join(sorted(x.options)), n=4))
        for x in accepted["en"]
    ]
    stats = {
        "candidates_scanned": 0,
        "dropped_exact_dup": 0,
        "dropped_near_dup": 0,
        "dropped_quality_gate": source_rejected,
        "source_items": seed_count,
    }

    for tier, tags, prompts, options in candidates:
        if len(accepted["en"]) >= target_total:
            break
        stats["candidates_scanned"] += 1

        if not passes_quality_gate(prompts, options):
            stats["dropped_quality_gate"] += 1
            continue

        exact_key = normalize_text(prompts["en"])
        if exact_key in seen_exact:
            stats["dropped_exact_dup"] += 1
            continue

        p_grams = char_ngrams(prompts["en"], n=4)
        opt_grams = char_ngrams(" ".join(sorted(options["en"])), n=4)
        if any(
            jaccard_similarity(p_grams, prev_p) >= sim_threshold
            or (
                jaccard_similarity(p_grams, prev_p) >= sim_threshold * 0.8
                and jaccard_similarity(opt_grams, prev_opt) >= 0.75
            )
            for prev_p, prev_opt in accepted_ngrams
        ):
            stats["dropped_near_dup"] += 1
            continue

        gen_idx = len(accepted["en"]) - seed_count + 1
        qid = f"qz_{gen_idx:02d}" if gen_idx <= base_count else f"curated_qz_{gen_idx - base_count:03d}"
        for lang in LOCALES:
            accepted[lang].append(
                QuizItem(id=qid, tier=tier, tags=tags, prompt=prompts[lang], options=options[lang])
            )
        seen_exact.add(exact_key)
        accepted_ngrams.append((p_grams, opt_grams))

    return accepted, stats


def validate_bundles(bundles: Dict[str, List[QuizItem]], min_per_locale: int = 1000) -> Dict:
    errors: List[str] = []
    warnings: List[str] = []
    base_ids = [x.id for x in bundles["en"]]

    for lang, items in bundles.items():
        ids = [x.id for x in items]
        if len(items) < min_per_locale:
            errors.append(f"[{lang}] 题量 {len(items)} 低于 {min_per_locale}")
        if ids != base_ids:
            errors.append(f"[{lang}] ID 序列与 en 不对齐")
        if len(ids) != len(set(ids)):
            errors.append(f"[{lang}] 存在重复 ID")
        for it in items:
            if it.tier not in (1, 2, 3, 4):
                errors.append(f"[{lang}] {it.id} 非法 tier={it.tier}")
            if not it.prompt.strip():
                errors.append(f"[{lang}] {it.id} prompt 为空")
            if len(it.options) != 4 or len(set(it.options)) != 4:
                errors.append(f"[{lang}] {it.id} options 非 4 个独立项")
            blob = it.prompt + " " + " ".join(it.options)
            if RAW_KEY_LEAK_RE.search(blob):
                errors.append(f"[{lang}] {it.id} 检测到未解析占位符/内部 KEY")
            if GRAMMAR_RE[lang].search(it.prompt):
                warnings.append(f"[{lang}] {it.id} 命中语法检查规则")
            if lang == "es" and PORTUGUESE_ONLY_RE.search(blob):
                errors.append(f"[{lang}] {it.id} 疑似混入葡萄牙语字符")
            if lang == "pt_br" and SPANISH_ONLY_RE.search(blob):
                errors.append(f"[{lang}] {it.id} 疑似混入西班牙语字符")
            if lang == "ko" and not HANGUL_RE.search(blob):
                warnings.append(f"[ko] {it.id} 缺少韩文字符")
            if lang == "zh_tw" and ZH_TW_SIMPLIFIED_RE.search(blob):
                warnings.append(f"[zh_tw] {it.id} 疑似混入简体中文字符")
            if lang == "ja" and JA_SIMPLIFIED_RE.search(blob):
                warnings.append(f"[ja] {it.id} 疑似混入简体中文字符")

    source_items = [x for x in bundles["en"] if x.source]
    from interaction_bank import APP_TAGS
    interaction_distribution = {
        tag: sum(1 for x in bundles["en"] if tag in x.tags)
        for tag in APP_TAGS
    }
    p1_coverage = {
        lang: sum(1 for x in items if "{p1}" in x.prompt)
        for lang, items in bundles.items()
    }
    return {
        "status": "PASS" if not errors else "FAIL",
        "total_per_locale": len(bundles["en"]),
        "min_required_per_locale": min_per_locale,
        "locales": list(LOCALES),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors[:50],
        "warnings": warnings[:50],
        "tier_distribution": dict(sorted(Counter(x.tier for x in bundles["en"]).items())),
        "topic_distribution": dict(Counter(x.tags[0] for x in bundles["en"] if x.tags).most_common()),
        "interaction_tag_distribution": interaction_distribution,
        "p1_placeholder_coverage": p1_coverage,
        "source_stats": {
            "total_source_items": len(source_items),
            "by_source": dict(Counter(x.source for x in source_items)),
            "by_license": dict(Counter(x.license for x in source_items)),
            "notices_file": "THIRD_PARTY_NOTICES.md",
        },
    }


def write_third_party_notices(out_dir: Path) -> None:
    lines = [
        "# Third-Party Notices",
        "",
        "以下第三方开源题源仅作署名与许可追踪（离线包内对应条目已记录 `source`、`source_id`、`license` 与 `license_url`）：",
        "",
    ]
    for key, meta in SOURCES.items():
        lines.append(
            f"- **{meta['name']}** (`{key}`): `{meta['license']}` — {meta['copyright']} "
            f"([source]({meta['source_url']}), [license]({meta['license_url']}))"
        )
    (out_dir / "THIRD_PARTY_NOTICES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_outputs(out_dir: Path, bundles: Dict[str, List[QuizItem]], report: Dict, dedup_stats: Dict):
    out_dir.mkdir(parents=True, exist_ok=True)
    shards_dir = out_dir / "shards"
    shards_dir.mkdir(parents=True, exist_ok=True)

    for lang in LOCALES:
        payload = [asdict(x) for x in bundles[lang]]
        (out_dir / LANG_FILENAMES[lang]).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        by_tier: Dict[int, List[dict]] = defaultdict(list)
        for row in payload:
            by_tier[row["tier"]].append(row)
        for tier, rows in by_tier.items():
            shard_bytes = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            (shards_dir / f"{lang}_tier{tier}.json.gz").write_bytes(gzip.compress(shard_bytes))

    write_third_party_notices(out_dir)

    (out_dir / "validation_report.json").write_text(
        json.dumps({"dedup_stats": dedup_stats, "validation": report}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=int, default=1080)
    parser.add_argument("--min", type=int, default=1000, help="每种语言最少题量")
    parser.add_argument("--sim-threshold", type=float, default=0.74)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    if args.target < args.min:
        args.target = args.min

    source_bundles, source_rejected = build_source_items()
    candidates = build_matrix_candidates(target_count=args.target, seed=args.seed)
    bundles, dedup_stats = deduplicate_and_select(
        candidates,
        args.target,
        args.sim_threshold,
        existing_bundles=source_bundles,
        source_rejected=source_rejected,
    )
    report = validate_bundles(bundles, min_per_locale=args.min)
    write_outputs(args.out, bundles, report, dedup_stats)
    print(
        f"[{report['status']}] locales={','.join(LOCALES)} "
        f"items={report['total_per_locale']} min={args.min} "
        f"candidates={dedup_stats['candidates_scanned']}"
    )
    if report["error_count"] > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()