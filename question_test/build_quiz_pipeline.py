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
# 表述质量：编码丢失（重音字符变成 ?）、双空格、韩语玩家名后直接接主格助词
MOJIBAKE_RE = re.compile(r"[A-Za-zÀ-ÿ]\?[A-Za-zÀ-ÿ]|\s\?(?=\s|$)")
DOUBLE_SPACE_RE = re.compile(r" {2,}")
KO_PARTICLE_RE = re.compile(r"\{p1\}(이|가|은|는)")
# 葡语介词 + 定冠词必须缩合（para 除外，para o/a 是正确用法）
PT_UNCONTRACTED_RE = re.compile(r"\b(de|em|por|a) (o|a|os|as)\b", re.IGNORECASE)

# 人称视角防回归：题干必须以用户第一人称（我们/我）为基准，
# 不得出现把用户放到旁观者位置的第二人称复数（你们/vocês/ustedes/you both）。
POV_PLURAL_RE = {
    "en": re.compile(r"\b(?:you both|you two|yourselves)\b"),
    "zh": re.compile(r"你们"),
    "zh_tw": re.compile(r"你們"),
    "ja": re.compile(r"あなた達|あなたたち"),
    "ko": re.compile(r"여러분|당신들"),
    "pt_br": re.compile(r"\bvocês\b"),
    "es": re.compile(r"\b(?:ustedes|vosotros)\b"),
}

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
        ("daily_rhythm", "the moment we finally sit down after a long day", "忙了一整天终于坐下来的那一刻", "忙了一整天終於坐下來那一刻", "長い一日の終わりにやっと座る瞬間", "긴 하루 끝에 마침내 앉는 순간", "o momento em que finalmente nos sentamos após um longo dia", "el momento en que por fin nos sentamos tras un largo día", "timing"),
        ("small_gesture", "the blanket edge you quietly tuck in for me", "你顺手帮我掖好的被角", "你順手幫我掖好的被角", "あなたがさりげなく直してくれる掛け布団の端", "네가 슬쩍 정리해 주는 이불 끝자락", "a ponta da manta que você ajeita para mim discretamente", "la punta de la manta que me acomodas sin hacer ruido", "touch"),
        ("morning_ritual", "the first warm drink you hand me after we wake up", "醒来后你递给我的第一杯温水", "醒來後你遞給我的第一杯溫水", "目が覚めたあとあなたが手渡してくれる最初の温かい一杯", "눈을 뜬 뒤 네가 건네는 첫 따뜻한 물 한 잔", "a primeira bebida quente que você me entrega ao acordar", "la primera bebida caliente que me pasas al despertar", "comfort"),
        ("shared_playlist", "a playlist we share", "一起听的歌单", "一起聽的歌單", "二人で聴くプレイリスト", "함께 듣는 플레이리스트", "playlist compartilhada", "lista compartida", "ambience"),
        ("quiet_company", "the quiet minutes we spend side by side on the couch", "并排窝在沙发里不说话的那几分钟", "並排窩在沙發裡不說話的那幾分鐘", "ソファに並んで黙って過ごす静かな時間", "소파에 나란히 앉아 말없이 보내는 조용한 시간", "os minutos silenciosos que passamos lado a lado no sofá", "los minutos de silencio que pasamos juntos en el sofá", "comfort"),
        ("inside_humor", "inside jokes", "只有我们懂的梗", "只有我們懂的哏", "内輪ネタ", "우리만 아는 농담", "piadas internas", "bromas internas", "words"),
        ("weekend_walk", "a slow weekend walk", "周末慢慢散步", "週末慢慢散步", "週末のゆっくり散歩", "주말의 느린 산책", "caminhada lenta no fim de semana", "paseo lento de fin de semana", "timing"),
        ("comfort_food", "the last bite of a dish you saved for me", "你特意留给我最后一口的那盘菜", "你特意留給我最後一口的那盤菜", "あなたが私のために残しておいてくれた最後の一口", "네가 나를 위해 남겨둔 마지막 한 입", "a última garfada de um prato que você guardou para mim", "el último bocado de un plato que me guardaste", "comfort"),
        ("sleepy_talk", "bedtime pillow talk", "睡前轻声细语", "睡前輕聲細語", "寝る前のリラックス時間", "잠들기 전 도란도란한 시간", "conversa calma antes de dormir", "charla tranquila antes de dormir", "words"),
    ],
    2: [
        ("date_vibe", "the little shop in the alley you picked for our date", "你挑的那家巷子里的小店", "你挑的那家巷子裡的小店", "デートであなたが選んだ路地裏の小さなお店", "데이트로 네가 고른 골목 안의 작은 가게", "a pequena loja na ruela que você escolheu para o encontro", "la pequeña tienda en el callejón que elegiste para la cita", "ambience"),
        ("first_move", "the hand you reach out to me first", "你先向我伸出来的那只手", "你先向我伸出來的那隻手", "あなたが先に差し出してくれる手", "네가 먼저 내게 내밀어 주는 손", "a mão que você estende para mim primeiro", "la mano que me ofreces primero", "initiation"),
        ("compliments", "the sweet thing you say with a smile", "你笑着夸我的那句话", "你笑著誇我的那句話", "あなたが笑顔で褒めてくれる一言", "네가 웃으며 해주는 칭찬 한마디", "a coisa doce que você diz com um sorriso", "lo dulce que dices con una sonrisa", "words"),
        ("eye_contact", "lingering eye contact", "温柔的对视", "溫柔的對視", "長い見つめ合い", "오래 이어지는 눈맞춤", "um olhar demorado", "una mirada sostenida", "tease"),
        ("hand_holding", "our fingers laced together as we walk", "走路时十指扣在一起的手", "走路時十指扣在一起的手", "歩きながら指を絡め合う手", "걸으면서 손가락을 깍지 끼운 손", "nossos dedos entrelaçados enquanto caminhamos", "nuestros dedos entrelazados mientras caminamos", "touch"),
        ("surprise_note", "a surprise note", "意外的小纸条", "意外的小紙條", "思いがけないメモ", "뜻밖의 쪽지", "bilhete surpresa", "nota sorpresa", "words"),
        ("dance_together", "a slow dance together", "两人的慢舞", "兩人的慢舞", "二人のスローダンス", "함께 추는 느린 춤", "uma dança lenta juntos", "un baile lento juntos", "ambience"),
        ("neck_kiss", "a soft kiss on the neck", "落在颈侧的轻吻", "落在頸側的輕吻", "首筋へのやさしいキス", "목에 하는 부드러운 키스", "beijo suave no pescoço", "beso suave en el cuello", "tease"),
        ("public_affection", "the way you squeeze my hand in a crowd", "在人群里你握紧我的那一下", "在人群裡你握緊我的那一下", "人混みであなたが手を握りしめる瞬間", "사람들 속에서 네가 내 손을 꽉 쥐는 순간", "o modo como você aperta minha mão numa multidão", "la forma en que me aprietas la mano entre la gente", "public"),
    ],
    3: [
        ("sensory_focus", "the smell of laundry dried in the sun", "刚晒过被子的那股味道", "剛曬過被子的那股味道", "太陽に干した布の香り", "햇볕에 말린 이불 냄새", "o cheiro da roupa seca ao sol", "el olor de la ropa secada al sol", "sensory"),
        ("anticipation", "the two seconds you pause before the kiss", "吻落下来之前你停的那两秒", "吻落下來之前你停的那兩秒", "キスの前にあなたが一拍おく瞬間", "키스 직전에 네가 한 박자 멈추는 순간", "os dois segundos que você pausa antes do beijo", "los dos segundos que te detienes antes del beso", "tease"),
        ("whisper_words", "the words you say close to my ear", "贴着我耳边说的那句话", "貼著我耳邊說的那句話", "耳もとでささやいてくれる言葉", "귓가에 속삭여 주는 말", "as palavras que você diz bem perto do meu ouvido", "las palabras que me dices al oído", "words"),
        ("slow_touch", "the slow circle your palm traces on my back", "你掌心在我背上慢慢画出的圈", "你掌心在我背上慢慢畫出的圈", "あなたの手のひらが背中にゆっくり描く円", "네 손바닥이 내 등에 천천히 그리는 원", "o círculo lento que sua palma traça nas minhas costas", "el círculo lento que tu palma traza en mi espalda", "touch"),
        ("lighting_scent", "the room with just one small lamp left on", "只留一盏小灯的那间屋子", "只留一盞小燈的那間屋子", "小さなランプ一つだけが灯る部屋", "작은 램프 하나만 켜져 있는 방", "o quarto com apenas uma pequena luz acesa", "la habitación con solo una pequeña lámpara encendida", "ambience"),
        ("playful_role", "the line you say when you suddenly switch tone", "你忽然换个语气说的那句话", "你忽然換個語氣說的那句話", "あなたが突然口調を変えて言う一言", "네가 갑자기 말투를 바꿔 하는 한마디", "a fala que você diz quando muda de tom de repente", "la frase que dices cuando cambias de tono de repente", "fantasy"),
        ("timing_pace", "the dance we share when the music slows down", "音乐慢下来时我们跳的那支舞", "音樂慢下來時我們跳的那支舞", "音楽がゆっくりになったときの二人のダンス", "음악이 느려질 때 함께 추는 춤", "a dança que compartilhamos quando a música desacelera", "el baile que compartimos cuando la música baja el ritmo", "pace"),
        ("favorite_place", "our favorite private spot", "我们最喜欢的私密角落", "我們最喜歡的私密角落", "二人のお気に入りの場所", "둘만의 아늑한 공간", "nosso cantinho preferido", "nuestro rincón favorito", "ambience"),
        ("fantasy_share", "the one thing you said you'd like to do with me", "你说过想和我一起做的那件事", "你說過想和我一起做的那件事", "あなたが私としたいと言ってくれたあのこと", "네가 나와 함께 하고 싶다고 말한 그 일", "a única coisa que você disse querer fazer comigo", "lo único que dijiste que te gustaría hacer conmigo", "fantasy"),
    ],
    4: [
        ("boundaries", "the words you use when you don't want to go on", "你不想继续时说的那句话", "你不想繼續時說的那句話", "続けたくないときに言う一言", "계속하고 싶지 않을 때 하는 말", "as palavras que você usa quando não quer continuar", "las palabras que usas cuando no quieres continuar", "consent"),
        ("safe_signal", "a safe signal", "一个安全暗号", "一個安全暗號", "セーフサイン", "안전 신호", "sinal de segurança", "señal de seguridad", "consent"),
        ("check_in", "the soft 'are you okay' you ask me halfway through", "你中途轻声问的那句还好吗", "你中途輕聲問的那句還好嗎", "途中でそっと聞いてくれる『大丈夫？』", "도중에 조용히 묻는 '괜찮아?'", "o 'você está bem?' que você me pergunta no meio", "el '¿estás bien?' que me preguntas a mitad", "consent"),
        ("bold_wish", "the request you wrote on the sticky note", "你写在便签上的那个请求", "你寫在便籤上的那個請求", "付箋に書いてくれたお願い", "메모지에 적어준 그 부탁", "o pedido que você escreveu no bilhete adesivo", "la petición que escribiste en la nota adhesiva", "fantasy"),
        ("aftercare", "the blanket you pull over me afterward", "事后你盖在我身上的那条毯子", "事後你蓋在我身上的那條毯子", "あとでかけてくれる毛布", "끝나고 내 위에 덮어주는 담요", "a manta que você puxa sobre mim depois", "la manta que me echas encima después", "care"),
        ("revisit", "the moment that makes you smile when you recall it", "你一提起来就笑的那个瞬间", "你一提起來就笑的那個瞬間", "思い出すだけで笑ってしまう瞬間", "떠올리기만 해도 웃게 되는 순간", "o momento que faz você sorrir só de lembrar", "el momento que te hace sonreír con solo recordarlo", "words"),
        ("novelty", "the first new thing you ever tried with me", "你第一次带我试的那件新鲜事", "你第一次帶我試的那件新鮮事", "あなたが初めて私と試してくれた新しいこと", "네가 처음으로 나와 시도해 본 새로운 일", "a primeira coisa nova que você experimentou comigo", "lo primero nuevo que probaste conmigo", "fantasy"),
        ("energy_match", "the afternoon when neither of us is in a hurry", "我们都不用赶时间的那个下午", "我們都不用趕時間的那個下午", "お互い急がずに過ごした午後", "서로 서두르지 않았던 그 오후", "a tarde em que nenhum dos dois tem pressa", "la tarde en que ninguno de los dos tiene prisa", "pace"),
        ("privacy", "the time after the door closes when it's just us", "关上门后只剩我们俩的那段时间", "關上門後只剩我們倆的那段時間", "ドアを閉めたあと二人だけの時間", "문을 닫은 뒤 둘만 남은 시간", "o tempo depois que a porta se fecha e só ficamos nós", "el tiempo después de cerrar la puerta, cuando solo estamos nosotros", "consent"),
    ],
}

# 西/葡语主题词的带冠词形式。模板里 {topic} 出现在介词之后，
# 缺少冠词会出现 "sobre beso suave en el cuello" 这类不自然表述。
# 这里只列出需要补冠词的主題；已有冠词或动词短语的主题保持原样。
TOPIC_ARTICLE: Dict[str, Dict[str, str]] = {
    "daily_rhythm": {"es": "el momento en que por fin nos sentamos tras un largo día", "pt_br": "o momento em que finalmente nos sentamos após um longo dia"},
    "small_gesture": {"es": "la punta de la manta que me acomodas sin hacer ruido", "pt_br": "a ponta da manta que você ajeita para mim discretamente"},
    "morning_ritual": {"es": "la primera bebida caliente que me pasas al despertar", "pt_br": "a primeira bebida quente que você me entrega ao acordar"},
    "shared_playlist": {"es": "la lista compartida", "pt_br": "a playlist compartilhada"},
    "quiet_company": {"es": "los minutos de silencio que pasamos juntos en el sofá", "pt_br": "os minutos silenciosos que passamos lado a lado no sofá"},
    "inside_humor":    {"es": "las bromas internas", "pt_br": "as piadas internas"},
    "weekend_walk":    {"es": "el paseo lento de fin de semana", "pt_br": "a caminhada lenta no fim de semana"},
    "comfort_food": {"es": "el último bocado de un plato que me guardaste", "pt_br": "a última garfada de um prato que você guardou para mim"},
    "sleepy_talk":     {"es": "la charla tranquila antes de dormir", "pt_br": "a conversa calma antes de dormir"},
    "date_vibe": {"es": "la pequeña tienda en el callejón que elegiste para la cita", "pt_br": "a pequena loja na ruela que você escolheu para o encontro"},
    "compliments": {"es": "lo dulce que dices con una sonrisa", "pt_br": "a coisa doce que você diz com um sorriso"},
    "surprise_note":   {"es": "la nota sorpresa", "pt_br": "o bilhete surpresa"},
    "neck_kiss":       {"es": "el beso suave en el cuello", "pt_br": "o beijo suave no pescoço"},
    "public_affection": {"es": "la forma en que me aprietas la mano entre la gente", "pt_br": "o modo como você aperta minha mão numa multidão"},
    "sensory_focus": {"es": "el olor de la ropa secada al sol", "pt_br": "o cheiro da roupa seca ao sol"},
    "anticipation": {"es": "los dos segundos que te detienes antes del beso", "pt_br": "os dois segundos que você pausa antes do beijo"},
    "whisper_words": {"es": "las palabras que me dices al oído", "pt_br": "as palavras que você diz bem perto do meu ouvido"},
    "slow_touch": {"es": "el círculo lento que tu palma traza en mi espalda", "pt_br": "o círculo lento que sua palma traça nas minhas costas"},
    "playful_role": {"es": "la frase que dices cuando cambias de tono de repente", "pt_br": "a fala que você diz quando muda de tom de repente"},
    "timing_pace": {"es": "el baile que compartimos cuando la música baja el ritmo", "pt_br": "a dança que compartilhamos quando a música desacelera"},
    "boundaries": {"es": "las palabras que usas cuando no quieres continuar", "pt_br": "as palavras que você usa quando não quer continuar"},
    "safe_signal":     {"es": "la señal de seguridad", "pt_br": "o sinal de segurança"},
    "bold_wish": {"es": "la petición que escribiste en la nota adhesiva", "pt_br": "o pedido que você escreveu no bilhete adesivo"},
    "aftercare": {"es": "la manta que me echas encima después", "pt_br": "a manta que você puxa sobre mim depois"},
}


def fix_article_contractions(text: str, lang: str) -> str:
    """介词 + 定冠词缩合：de el -> del, de o -> do 等。"""
    pairs = {
        "es": [(r"\bde el\b", "del"), (r"\ba el\b", "al")],
        "pt_br": [
            (r"\bde o\b", "do"), (r"\bde a\b", "da"),
            (r"\bde os\b", "dos"), (r"\bde as\b", "das"),
            (r"\bem o\b", "no"), (r"\bem a\b", "na"),
            (r"\bem os\b", "nos"), (r"\bem as\b", "nas"),
            (r"\bpor o\b", "pelo"), (r"\bpor a\b", "pela"),
            (r"\bpor os\b", "pelos"), (r"\bpor as\b", "pelas"),
            (r"\ba o\b", "ao"), (r"\ba a\b", "à"),
            (r"\ba os\b", "aos"), (r"\ba as\b", "às"),
        ],
    }
    for pattern, repl in pairs.get(lang, []):
        text = re.sub(pattern, repl, text)
    return text


# 全语言统一使用「我们/我们」的第一人称视角：题库是用户在双人同屏时
# 阅读的，第二人称复数（你们 / vocês / ustedes / you both）会把用户
# 放到旁观者位置，与同句里的「我 / 我方 / {p1}」冲突。
SETTINGS: List[Tuple[str, str, str, str, str, str, str]] = [
    ("when we have a quiet moment together", "我们安静地待在一起时", "我們安靜地待在一起時", "二人で静かに過ごせるとき", "둘이 조용히 함께할 때", "quando a gente tem um momento tranquilo juntos", "cuando compartimos un momento tranquilo"),
    ("when we both feel playful", "我们都想轻松玩闹时", "我們都想輕鬆玩鬧時", "二人とも少し遊び心があるとき", "둘 다 장난스러운 기분일 때", "quando a gente está com vontade de brincar", "cuando a los dos nos apetece jugar"),
    ("when we're winding down together", "我们一起放松下来时", "我們一起放鬆下來時", "二人でくつろいでいるとき", "함께 느긋하게 쉴 때", "quando a gente está relaxando juntos", "cuando nos relajamos juntos"),
    ("when we have time to ourselves", "我们有独处时间时", "我們有獨處時間時", "二人きりで過ごせるとき", "둘만의 시간을 보낼 때", "quando a gente tem um tempo só para nós", "cuando tenemos un rato a solas"),
    ("when we can take our time together", "我们可以不慌不忙地相处时", "我們可以不慌不忙地相處時", "二人でゆっくり過ごせるとき", "서두르지 않고 함께 있을 때", "quando a gente pode aproveitar o tempo sem pressa", "cuando podemos disfrutar sin prisa"),
    ("when we feel especially close", "我们格外亲近时", "我們格外親近時", "いつもより親密に感じるとき", "유난히 가까워졌다고 느낄 때", "quando a gente se sente especialmente próximos", "cuando nos sentimos especialmente unidos"),
    ("when we're catching up at the end of the day", "我们在一天结束时聊聊近况", "我們在一天結束時聊聊近況", "一日の終わりに近況を話すとき", "하루를 마무리하며 이야기를 나눌 때", "quando a gente conversa no fim do dia", "cuando nos ponemos al día al final del día"),
    ("when we want to make each other smile", "我们想逗对方开心时", "我們想逗對方開心時", "二人で笑い合いたいとき", "서로를 웃게 해주고 싶을 때", "quando a gente quer fazer o outro sorrir", "cuando queremos sacarnos una sonrisa"),
    ("when we're enjoying a little closeness", "我们享受亲密相伴时", "我們享受親密相伴時", "寄り添って過ごすとき", "다정하게 기대어 있을 때", "quando a gente está curtindo a proximidade", "cuando disfrutamos de estar cerca"),
    ("when we're in the mood to talk", "我们想聊聊天时", "我們想聊聊天時", "ゆっくり話したいとき", "편하게 이야기를 나누고 싶을 때", "quando a gente está com vontade de conversar", "cuando nos apetece conversar"),
    ("when we're reconnecting after time apart", "我们分别一阵后重新靠近时", "我們分開一陣後重新靠近時", "久しぶりに一緒に過ごすとき", "한동안 떨어져 있다가 다시 만났을 때", "quando a gente se reconecta depois de um tempo separados", "cuando volvemos a conectar tras pasar un tiempo separados"),
    ("when we're open to trying something new", "我们愿意一起尝试新鲜事时", "我們願意一起嘗試新鮮事時", "新しいことを一緒に試してみたいとき", "새로운 것을 함께 시도해보고 싶을 때", "quando a gente se abre para experimentar algo novo", "cuando nos apetece probar algo nuevo"),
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
        ("Write one thing we would love to do together", "写下一件我们想一起做的事", "寫下一件我們想一起做的事", "一緒にしたいことを一つ書く", "함께 하고 싶은 일을 하나 적기", "Escrever algo que a gente gostaria de fazer juntos", "Escribir algo que nos gustaría hacer juntos"),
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
        "{setting}, which option for {topic} would {p1} enjoy most?",
        "{setting}, what about {topic} would feel most natural to {p1}?",
        "{setting}, which part of {topic} would {p1} like most?",
        "{setting}, what would make {topic} feel meaningful to {p1}?",
        "{setting}, how would {p1} like to start with {topic}?",
        "{setting}, which option for {topic} would {p1} pick first?",
        "{setting}, what would help {p1} feel at ease with {topic}?",
        "{setting}, which option for {topic} feels most like {p1}?",
        "{setting}, what small detail about {topic} would {p1} notice first?",
        "{setting}, what about {topic} could bring you and {p1} closer?",
        "{setting}, what would {p1} like you to understand about {topic}?",
        "{setting}, where would you and {p1} begin with {topic}?",
    ],
    "zh": [
        "{setting}，说到{topic}，哪个选择最合{p1}心意？",
        "{setting}，关于{topic}，{p1}觉得最自然的是什么？",
        "{setting}，关于{topic}，{p1}最喜欢其中哪一点？",
        "{setting}，怎样做会让{topic}对{p1}更有意义？",
        "{setting}，关于{topic}，{p1}想怎么开始？",
        "{setting}，关于{topic}，{p1}会先选哪一个？",
        "{setting}，在{topic}这件事上，怎样做会让{p1}更安心？",
        "{setting}，关于{topic}，哪个选择最像{p1}的风格？",
        "{setting}，关于{topic}，{p1}最先注意到什么小细节？",
        "{setting}，关于{topic}，做什么会让你和{p1}更亲近？",
        "{setting}，关于{topic}，{p1}最想让你明白什么？",
        "{setting}，关于{topic}，你和{p1}会从哪里开始？",
    ],
    "zh_tw": [
        "{setting}，說到{topic}，哪個選擇最合{p1}心意？",
        "{setting}，關於{topic}，{p1}覺得最自然的是什麼？",
        "{setting}，關於{topic}，{p1}最喜歡其中哪一點？",
        "{setting}，怎麼做會讓{topic}對{p1}更有意義？",
        "{setting}，關於{topic}，{p1}想怎麼開始？",
        "{setting}，關於{topic}，{p1}會先選哪一個？",
        "{setting}，在{topic}這件事上，怎麼做會讓{p1}更安心？",
        "{setting}，關於{topic}，哪個選擇最像{p1}的風格？",
        "{setting}，關於{topic}，{p1}最先注意到什麼小細節？",
        "{setting}，關於{topic}，做什麼會讓你和{p1}更親近？",
        "{setting}，關於{topic}，{p1}最想讓你明白什麼？",
        "{setting}，關於{topic}，你和{p1}會從哪裡開始？",
    ],
    "ja": [
        "{setting}、{topic}について{p1}が一番心地よいと感じるのはどれ？",
        "{setting}、{topic}について{p1}が最も自然だと感じるのは？",
        "{setting}、{topic}の中で{p1}が一番気に入っているのはどこ？",
        "{setting}、何があれば{topic}が{p1}にとって意味のあるものになる？",
        "{setting}、{p1}は{topic}をどう始めたい？",
        "{setting}、{topic}について{p1}が最初に選ぶのはどれ？",
        "{setting}、{topic}について{p1}が安心できるのはどんなとき？",
        "{setting}、{topic}について{p1}らしい選び方はどれ？",
        "{setting}、{topic}について{p1}がまず気づく小さなポイントは？",
        "{setting}、{topic}について何があなたと{p1}の距離を縮めてくれる？",
        "{setting}、{topic}について{p1}があなたに伝えたいことは？",
        "{setting}、{topic}を二人で始めるなら、まずどこから？",
    ],
    "ko": [
        "{setting}, {topic}에 관해 {p1}의 마음에 가장 드는 선택은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}에게 가장 자연스러운 것은 무엇일까?",
        "{setting}, {topic}에서 {p1}의 마음이 가장 끌리는 부분은 어디일까?",
        "{setting}, {topic}에 관해 무엇이 {p1}에게 더 의미 있게 느껴질까?",
        "{setting}, {topic}에 관해 어떤 방식을 먼저 떠올리게 될까?",
        "{setting}, {topic}에 관해 {p1}의 손이 가장 먼저 가는 선택은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}에게 편안함을 주는 것은 무엇일까?",
        "{setting}, {topic}에 관해 {p1}다운 선택은 무엇일까?",
        "{setting}, {topic}에서 {p1}의 눈에 가장 먼저 들어오는 작은 부분은?",
        "{setting}, {topic}에 관해 당신과 {p1}의 거리가 더 가까워지려면 무엇이 필요할까?",
        "{setting}, {topic}에 관해 {p1}에게 전하고 싶은 진심은 무엇일까?",
        "{setting}, {topic}에 관해 당신과 {p1}의 첫걸음은 어디일까?",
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
        if MOJIBAKE_RE.search(blob) or DOUBLE_SPACE_RE.search(blob):
            return False
        if lang == "ko" and KO_PARTICLE_RE.search(prompts[lang]):
            return False
        if GRAMMAR_RE[lang].search(prompts[lang]):
            return False
        if POV_PLURAL_RE[lang].search(blob):
            return False
        if lang == "es" and PORTUGUESE_ONLY_RE.search(blob):
            return False
        if lang == "pt_br" and SPANISH_ONLY_RE.search(blob):
            return False
        if lang == "pt_br" and PT_UNCONTRACTED_RE.search(prompts[lang]):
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
            topic_text = TOPIC_ARTICLE.get(topic[0], {}).get(lang, topic[pos + 1])
            prompts[lang] = PROMPT_TEMPLATES[lang][tmpl_idx].format(
                p1="{p1}",
                topic=topic_text,
                setting=setting[pos],
            )
            prompts[lang] = fix_article_contractions(prompts[lang], lang)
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
            if POV_PLURAL_RE[lang].search(blob):
                errors.append(f"[{lang}] {it.id} 人称视角错误：出现第二人称复数")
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
