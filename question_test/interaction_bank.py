#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
互动增强库：把生成题库对齐 app/assets/content/<lang>/couple_quiz.json 的互动维度。

只承载三类数据：
1. P1_WRAPPERS  —— 在 prompt 外层包裹 "{p1}" 玩家代入占位符（app 端
   CoupleQuizEngine 会把 {p1} 替换成被提问玩家的名字）。放在句首作状语，
   不改动原有 "哪一项/which one/..." 主谓结构，避免重蹈主谓错位。
2. TOPIC_INTERACTION —— 每个主题映射到 app 认识的 8 个互动标签之一，
   并指定一组"动作型"选项。app 的 ConsentFilter / TagDisplayMapper /
   IntimacyPreferenceManager 都按这些 tagKey 工作。
3. INTERACTIVE_OPTION_GROUPS —— 7 组带动作感、微撩但非露骨的选项，
   尺度对齐 app 现有 tier3/4（轻吻、凝视、蒙眼、轻度掌控、角色扮演、
   穿搭小心机、甜虐挑逗），保持"可跳过 / 可撤回"的低压力语气。

所有内容为原创改写，仅借鉴 app 现有题库的互动结构与标签体系，不复制原文。
"""

from typing import Dict, List, Tuple

# en, zh, zh_tw, ja, ko, pt_br, es
P1_WRAPPERS: Dict[str, str] = {
    "en": "For {p1}, ",
    "zh": "对{p1}来说，",
    "zh_tw": "對{p1}來說，",
    "ja": "{p1}にとって、",
    "ko": "{p1}에게 ",
    "pt_br": "Para {p1}, ",
    "es": "Para {p1}, ",
}

# app 认可的互动标签（ConsentRepository 初始规则）
#   YES:         deep_talk / playful / physical_light / bite_lick
#   SOFT_LIMIT:  clothing_dare / restraint_light / blindfold / roleplay
APP_TAGS = (
    "deep_talk", "playful", "physical_light", "bite_lick",
    "clothing_dare", "restraint_light", "blindfold", "roleplay",
)

# 主题代码 -> (app 互动标签, 选项组)
# 选项组既可以是本文件的互动组，也可以复用生成器的 OPTION_ARCHETYPES 组。
TOPIC_INTERACTION: Dict[str, Tuple[str, str]] = {
    # tier 1 —— 温柔连接
    "daily_rhythm": ("deep_talk", "timing"),
    "small_gesture": ("physical_light", "touch"),
    "morning_ritual": ("deep_talk", "comfort"),
    "shared_playlist": ("playful", "ambience"),
    "quiet_company": ("deep_talk", "comfort"),
    "inside_humor": ("playful", "words"),
    "weekend_walk": ("playful", "timing"),
    "comfort_food": ("deep_talk", "comfort"),
    "sleepy_talk": ("deep_talk", "words"),
    # tier 2 —— 调情与试探
    "date_vibe": ("clothing_dare", "clothing_flair"),
    "first_move": ("physical_light", "initiation"),
    "compliments": ("physical_light", "kiss_action"),
    "eye_contact": ("physical_light", "gaze_action"),
    "hand_holding": ("physical_light", "touch"),
    "surprise_note": ("playful", "words"),
    "dance_together": ("physical_light", "ambience"),
    "neck_kiss": ("bite_lick", "tease_body"),
    "public_affection": ("playful", "public"),
    # tier 3 —— 感官与角色
    "sensory_focus": ("bite_lick", "tease_body"),
    "anticipation": ("bite_lick", "tease_body"),
    "whisper_words": ("physical_light", "words"),
    "slow_touch": ("physical_light", "touch"),
    "lighting_scent": ("blindfold", "blindfold_play"),
    "playful_role": ("roleplay", "roleplay_line"),
    "timing_pace": ("playful", "pace"),
    "favorite_place": ("roleplay", "roleplay_line"),
    "fantasy_share": ("roleplay", "roleplay_line"),
    # tier 4 —— 边界、微刺激与收尾
    "boundaries": ("deep_talk", "consent"),
    "safe_signal": ("deep_talk", "consent"),
    "check_in": ("deep_talk", "consent"),
    "bold_wish": ("restraint_light", "restraint_play"),
    "aftercare": ("deep_talk", "care"),
    "revisit": ("deep_talk", "words"),
    "novelty": ("blindfold", "blindfold_play"),
    "energy_match": ("restraint_light", "restraint_play"),
    "privacy": ("roleplay", "roleplay_line"),
}

# 每组 4 项，元组顺序对应 LOCALES = (en, zh, zh_tw, ja, ko, pt_br, es)
INTERACTIVE_OPTION_GROUPS: Dict[str, List[Tuple[str, str, str, str, str, str, str]]] = {
    "kiss_action": [
        ("A slow kiss that lingers a little longer", "落在唇上多停两秒的慢吻", "落在唇上多停兩秒的慢吻", "唇に少し長く留まるゆっくりしたキス", "입술에 조금 더 머무는 느린 키스", "Um beijo lento que demora um pouco mais", "Un beso lento que se queda un poco más"),
        ("A soft kiss, then a pause to look at each other", "轻轻吻一下，再停下来对视", "輕輕吻一下，再停下來對視", "柔らかくキスしてから見つめ合う", "부드럽게 키스한 뒤 서로 쳐다보기", "Um beijo suave e uma pausa para se olharem", "Un beso suave y una pausa para mirarse"),
        ("A kiss on the corner of the mouth, waiting for a reply", "亲在唇角，等对方回应", "親在唇角，等對方回應", "唇の端にキスして反応を待つ", "입가에 키스하고 반응 기다리기", "Beijar o canto da boca e esperar uma resposta", "Besar la comisura y esperar una respuesta"),
        ("A quick kiss, then pull back just enough to tease", "飞快亲一下，再稍微退开逗一逗", "飛快親一下，再稍微退開逗一逗", "さっとキスして、少し離れて焦らす", "훌쩍 키스하고 살짝 떨어져 애태우기", "Um beijo rápido e recuar só um pouco para provocar", "Un beso rápido y apartarse un poco para provocar"),
        ("A kiss on the palm, then close their fingers over it", "吻一下掌心，再把手指轻轻合上", "吻一下掌心，再把手指輕輕合上", "手のひらにキスして指を閉じる", "손바닥에 키스하고 손가락을 감싸기", "Beijar a palma e fechar os dedos sobre ela", "Besar la palma y cerrar los dedos encima"),
        ("Kiss the forehead, then rest there a moment", "吻一下额头，再在那里靠一会儿", "吻一下額頭，再在那裡靠一會兒", "額にキスして少し寄り添う", "이마에 키스하고 잠시 기대기", "Beijar a testa e apoiar ali um instante", "Besar la frente y apoyarse un momento"),
        ("A kiss that starts at the wrist and travels up", "从手腕开始，一路往上吻", "從手腕開始，一路往上吻", "手首から始めて腕を伝うキス", "손목에서 시작해 팔을 따라 올라가는 키스", "Um beijo que começa no pulso e sobe", "Un beso que empieza en la muñeca y sube"),
        ("Kiss once, then ask quietly if they want more", "吻一下，再轻声问还想不想继续", "吻一下，再輕聲問還想不想繼續", "一度キスして、もっと欲しいか静かに聞く", "한 번 키스하고 더 원하는지 조용히 묻기", "Beijar uma vez e perguntar baixinho se quer mais", "Besar una vez y preguntar en voz baja si quiere más"),
    ],
    "gaze_action": [
        ("Hold eye contact for thirty seconds", "对视三十秒，谁也别先躲", "對視三十秒，誰也別先躲", "30秒間目を逸らさず見つめる", "30초 동안 눈을 피하지 않고 마주보기", "Manter o olhar por trinta segundos", "Mantener la mirada treinta segundos"),
        ("Look away only when the other says so", "对方说停，才移开视线", "對方說停，才移開視線", "相手が言うまで目を逸らさない", "상대가 말할 때까지 눈 돌리지 않기", "Desviar o olhar só quando o outro disser", "Apartar la mirada solo cuando el otro lo diga"),
        ("Find their eyes first in a crowded room", "在人群里先找到对方的眼睛", "在人群裡先找到對方的眼睛", "人混みでまず相手の目を探す", "사람들 속에서 먼저 상대의 눈 찾기", "Encontrar primeiro o olhar do outro na multidão", "Encontrar primero la mirada del otro entre la gente"),
        ("Keep looking until one of you laughs", "一直看着，直到谁先笑出来", "一直看著，直到誰先笑出來", "どちらかが笑うまで見つめ続ける", "둘 중 누가 먼저 웃을 때까지 보기", "Continuar olhando até um dos dois rir", "Seguir mirando hasta que uno de los dos se ría"),
        ("Glance at each other from across the room", "隔着房间偷偷对望一眼", "隔著房間偷偷對望一眼", "部屋の向こうからちらりと目を合わせる", "방 건너편에서 힐끗 눈 맞추기", "Trocar um olhar rápido do outro lado do quarto", "Intercambiar una mirada rápida desde el otro lado"),
        ("Let them catch you looking, and smile", "被抓到在看，就笑着不躲", "被抓到在看，就笑著不躲", "見つかっても笑って逸らさない", "들키면 웃으며 피하지 않기", "Deixe que te vejam olhando e sorria", "Déjate sorprender mirando y sonríe"),
        ("Look at them while they talk, without a word", "对方说话时，只是静静看着", "對方說話時，只是靜靜看著", "相手が話す間、言葉なく見つめる", "상대가 말할 때 말없이 쳐다보기", "Olhar para eles enquanto falam, sem dizer nada", "Mirarlos mientras hablan, sin decir nada"),
    ],
    "tease_body": [
        ("A feather-light trace along the neck", "羽毛一样轻轻扫过颈侧", "羽毛一樣輕輕掃過頸側", "羽根のように首筋をなぞる", "깃털처럼 목선을 가볍게 스치는 느낌", "Um toque leve como pena ao longo do pescoço", "Un roce leve como pluma por el cuello"),
        ("One word whispered close to the ear, then quiet", "贴着耳朵只说一个词，然后安静", "貼著耳朵只說一個詞，然後安靜", "耳もとで一言ささやいて黙る", "귓가에 한 단어 속삭이고 멈추기", "Uma palavra ao ouvido e depois silêncio", "Una palabra al oído y luego silencio"),
        ("Warm breath on the skin, just before the kiss", "吻落之前，先落在皮肤上的热气", "吻落之前，先落在皮膚上的熱氣", "キスの前に肌に触れる温かい息", "키스 전에 피부에 닿는 따뜻한 숨결", "Hálito quente na pele, logo antes do beijo", "Aliento cálido en la piel, justo antes del beso"),
        ("A playful nibble, then laughing against the skin", "轻轻咬一下，贴着皮肤笑出来", "輕輕咬一下，貼著皮膚笑出來", "遊び心で軽く噛んでから笑う", "장난스럽게 살짝 물고 웃기", "Uma mordidinha brincalhona e rir em seguida", "Un mordisco juguetón y reír contra la piel"),
        ("Fingertips tracing slow circles on the palm", "指尖在掌心慢慢画圈", "指尖在掌心慢慢畫圈", "指先で手のひらにゆっくり円を描く", "손끝으로 손바닥에 천천히 원 그리기", "Dedos traçando círculos lentos na palma", "Dedos trazando círculos lentos en la palma"),
        ("A hand resting warm on the lower back", "手掌温热地搭在后腰", "手掌溫熱地搭在後腰", "温かい手を腰にそっと置く", "따뜻한 손을 허리에 살짝 얹기", "Uma mão quente pousada na parte baixa das costas", "Una mano cálida apoyada en la zona baja de la espalda"),
        ("Brush hair aside, then let the hand linger", "拨开碎发，让手停在那里", "撥開碎髮，讓手停在這裡", "髪をかき上げて手をそのまま留める", "머리를 넘기고 손을 그대로 두기", "Afastar o cabelo e deixar a mão ali", "Apartar el cabello y dejar la mano ahí"),
    ],
    "blindfold_play": [
        ("Close both eyes and let touch lead the way", "闭上眼睛，只靠触感带路", "閉上眼睛，只靠觸感帶路", "目を閉じて触れる感覚だけを頼りにする", "눈을 감고 만지는 느낌에만 맡기기", "Fechar os olhos e deixar o toque guiar", "Cerrar los ojos y dejarse guiar por el tacto"),
        ("Cover the eyes and guess what is touching you", "蒙住眼睛，猜猜是什么在碰你", "蒙住眼睛，猜猜是什麼在碰你", "目を隠して何に触れられているか当てる", "눈을 가리고 무엇이 닿는지 맞히기", "Cobrir os olhos e adivinhar o que está tocando", "Cubrir los ojos y adivinar qué te está tocando"),
        ("Put on the blindfold first, then take it slow", "先蒙上眼，再慢慢开始", "先蒙上眼，再慢慢開始", "まず目隠しをして、ゆっくり始める", "먼저 안대를 쓰고 천천히 시작하기", "Cobrir os olhos primeiro e começar devagar", "Ponerse la venda primero y empezar despacio"),
        ("Keep eyes closed until the next soft kiss", "闭着眼，等下一个轻吻", "閉著眼，等下一個輕吻", "次のやさしいキスまで目を閉じている", "다음 부드러운 키스까지 눈 감고 있기", "Manter os olhos fechados até o próximo beijo suave", "Mantener los ojos cerrados hasta el próximo beso suave"),
        ("Guess the touch by its texture alone", "只凭质地猜是什么在碰你", "只憑質地猜是什麼在碰你", "触れたものの質感だけで当てる", "질감만으로 무엇이 닿는지 맞히기", "Adivinhar o toque apenas pela textura", "Adivinar el tacto solo por la textura"),
        ("Eyes covered, follow the sound of their voice", "蒙着眼，跟着声音走", "蒙著眼，跟著聲音走", "目を隠して声の方へ身を寄せる", "눈을 가리고 목소리를 따라가기", "De olhos cobertos, seguir a voz do outro", "Con los ojos cubiertos, seguir la voz"),
        ("Uncover the eyes together, slowly", "一起慢慢揭开眼罩", "一起慢慢揭開眼罩", "一緒にゆっくり目隠しを外す", "함께 천천히 안대를 벗기기", "Descobrir os olhos juntos, devagar", "Descubrir los ojos juntos, despacio"),
    ],
    "restraint_play": [
        ("Let the other set the pace for a while", "这一会儿把节奏交给对方", "這一會兒把節奏交給對方", "しばらく相手にペースを任せる", "잠시 상대에게 페이스를 맡기기", "Deixar o outro definir o ritmo por um instante", "Dejar que el otro marque el ritmo un momento"),
        ("Hold hands gently and do not let go yet", "轻轻握住手，先别松开", "輕輕握住手，先別鬆開", "手をやさしく握って離さない", "손을 부드럽게 잡고 놓지 않기", "Segurar a mão com carinho e não soltar ainda", "Tomar la mano con suavidad y no soltarla aún"),
        ("One leads, but checks in often", "一方带节奏，但常常确认", "一方帶節奏，但常常確認", "片方が主導しつつ確認を忘れない", "한쪽이 이끌되 자주 확인하기", "Um conduz, mas confirma com frequência", "Uno lleva la iniciativa, pero confirma a menudo"),
        ("Pause on a signal, then carry on together", "一个信号就停，之后再一起继续", "一個信號就停，之後再一起繼續", "合図で一度止めて、それから続ける", "신호에 맞춰 멈추고 다시 함께 이어가기", "Parar ao sinal e depois continuar juntos", "Parar ante una señal y continuar juntos después"),
        ("Take turns choosing what comes next", "轮流决定接下来做什么", "輪流決定接下來做什麼", "次に何をするか順番に決める", "다음에 할 일을 번갈아 정하기", "Alternar quem escolhe o próximo passo", "Turnarse para elegir el siguiente paso"),
        ("Agree on a word that means stop, and honor it", "约定一个停下的词，并遵守它", "約定一個停下的詞，並遵守它", "止める合図を決めて、きちんと守る", "멈춤 신호를 정하고 지키기", "Combinar uma palavra de parada e respeitá-la", "Acordar una palabra de alto y respetarla"),
        ("Let the other lead, but stay fully free to say no", "让对方主导，但依然可以随时拒绝", "讓對方主導，但依然可以隨時拒絕", "相手に任せつつ、いつでも断れる自由を保つ", "상대에게 맡기되 언제든 거절할 자유 유지", "Deixar o outro conduzir, mas livre para dizer não", "Dejar que el otro lidere, pero libre de decir no"),
    ],
    "clothing_flair": [
        ("A shirt with one button left undone", "故意留一颗扣子没系的衬衫", "故意留一顆扣子沒繫的襯衫", "ボタンを一つだけ外したシャツ", "단추 하나를 풀어둔 셔츠", "Uma camisa com um botão aberto", "Una camisa con un botón desabrochado"),
        ("A small necklace that draws the eye", "会引人目光的小项链", "會引人目光的小項鍊", "目を引く小さなネックレス", "시선을 끄는 작은 목걸이", "Um colar pequeno que chama o olhar", "Una cadena pequeña que atrae la mirada"),
        ("Their favorite color, worn on purpose", "特意穿上对方最喜欢的颜色", "特意穿上對方最喜歡的顏色", "相手の好きな色をわざと着る", "상대가 좋아하는 색을 일부러 입기", "Vestir de propósito a cor favorita do outro", "Vestir a propósito el color favorito del otro"),
        ("An outfit worth a slow second look", "值得被慢慢再看一眼的穿搭", "值得被慢慢再看一眼的穿搭", "もう一度ゆっくり見たくなる装い", "한 번 더 천천히 보고 싶은 차림", "Um look que merece um segundo olhar calmo", "Un atuendo que merece una segunda mirada tranquila"),
        ("A favorite sweater, borrowed and kept on", "借来披着不肯还的旧毛衣", "借來披著不肯還的舊毛衣", "借りたまま返さないお気に入りのセーター", "빌려 입고 돌려주지 않는 니트", "Um suéter emprestado que não volta", "Un suéter prestado que no se devuelve"),
        ("A ribbon tied where only you two notice", "系在只有你们注意到的地方的丝带", "繫在只有你們注意到的地方的絲帶", "二人だけが気づく場所に結んだリボン", "둘만 아는 곳에 묶은 리본", "Uma fita amarrada onde só vocês notam", "Una cinta atada donde solo ustedes notan"),
        ("Their shirt, worn just for the evening", "只为此刻穿上的对方衬衫", "只為此刻穿上的對方襯衫", "今夜だけ着る相手のシャツ", "오늘만 입는 상대의 셔츠", "A camisa do outro, vestida só por esta noite", "La camiseta del otro, puesta solo esta noche"),
    ],
    "roleplay_line": [
        ("A stranger at the hotel bar", "酒店酒廊里搭讪的陌生人", "酒店酒廊裡搭訕的陌生人", "ホテルのバーで声をかける見知らぬ人", "호텔 바에서 말을 거는 낯선 사람", "Um estranho no bar do hotel", "Un desconocido en el bar del hotel"),
        ("The spa therapist after closing time", "打烊后的专属芳疗师", "打烊後的專屬芳療師", "閉店後のプライベートセラピスト", "폐점 후의 전용 테라피스트", "O terapeuta do spa depois de fechar", "El terapeuta del spa después de cerrar"),
        ("The neighbor who never said hello", "从没打过招呼的邻居", "從沒打過招呼的鄰居", "一度も挨拶したことがない隣の人", "한 번도 인사하지 않은 이웃", "O vizinho que nunca cumprimentou", "El vecino que nunca saludó"),
        ("The rival who keeps winning", "总赢过你的那个对手", "總贏過你的那個對手", "いつも自分に勝つライバル", "자꾸만 나를 이기는 라이벌", "O rival que sempre ganha de você", "El rival que siempre te gana"),
        ("The old flame who still remembers everything", "还记得所有细节的旧识", "還記得所有細節的舊識", "すべてを覚えている昔の恋人", "모든 걸 기억하는 옛 연인", "O antigo amor que ainda se lembra de tudo", "El viejo amor que aún recuerda todo"),
        ("A travel companion on a delayed train", "误点列车上的同行旅人", "誤點列車上的同行旅人", "遅延列車で隣になった旅人", "연착된 기차에서 만난 동행자", "Um companheiro de viagem num trem atrasado", "Un compañero de viaje en un tren retrasado"),
        ("The stranger who keeps meeting you in dreams", "总在梦里遇见的陌生人", "總在夢裡遇見的陌生人", "夢の中で何度も会う見知らぬ人", "꿈에서 자꾸 만나는 낯선 사람", "O estranho que aparece sempre nos sonhos", "El desconocido que aparece siempre en los sueños"),
        ("A chef cooking only for the two of you", "只为你们两人下厨的厨师", "只為你們兩人下廚的廚師", "二人のためだけに料理するシェフ", "둘만을 위해 요리하는 셰프", "Um cozinheiro que cozinha só para vocês dois", "Un cocinero que cocina solo para ustedes dos"),
    ],
}


# ---------------------------------------------------------------------------
# tier3/4 微刺激题增强：代入式动作问句 + 强制动作选项。
# app 的 tier3/4 之所以"有互动感"，是因为问句把玩家放进句子里、问的是
# 具体动作/玩法，选项也全是可执行动作。之前的 tier3/4 仍是"关于X哪一项Y"
# 的偏好句，且选项有一半是静态氛围。下面两组数据专门修这两点。
# ---------------------------------------------------------------------------

# 动作类别名词（en, zh, zh_tw, ja, ko, pt_br, es）——填入问句的 {act}。
# 每种语言都用"类别"而非具体动作，避免和 4 个选项重复。
GROUP_ACT_NOUN: Dict[str, Tuple[str, str, str, str, str, str, str]] = {
    # 注意：en/es/pt 的类别名词不带冠词，模板里按语法需要补 a/un/um，
    # 避免出现 "which a way of kissing" / "elegir un un juego" 这类病句。
    "kiss_action": (
        "way of kissing", "亲吻方式", "親吻方式", "キスの仕方", "키스 방식",
        "forma de beijar", "forma de besar",
    ),
    "gaze_action": (
        "way of looking at each other", "对视方式", "對視方式", "見つめ合い方",
        "눈맞춤 방식", "forma de se olhar", "forma de mirarse",
    ),
    "tease_body": (
        "teasing touch", "撩人的小动作", "撩人的小動作", "焦らす触れ方",
        "애태우는 손길", "toque provocante", "contacto provocante",
    ),
    "blindfold_play": (
        "blindfold game", "蒙眼玩法", "蒙眼玩法", "目隠し遊び",
        "안대 놀이", "jogo de olhos vendados", "juego con los ojos vendados",
    ),
    "restraint_play": (
        "gentle power play", "轻度掌控玩法", "輕度掌控玩法", "軽い主導の遊び",
        "부드러운 주도권 놀이", "jogo de controle suave", "juego de control suave",
    ),
    "clothing_flair": (
        "clothing tease", "穿搭小心机", "穿搭小心機", "装いの工夫",
        "옷차림의 작은 장치", "detalhe no look", "detalle de la ropa",
    ),
    "roleplay_line": (
        "roleplay scene", "角色扮演剧本", "角色扮演劇本", "ロールプレイの場面",
        "역할극 장면", "cena de interpretação", "escena de rol",
    ),
}

# tier3/4 主题 -> 强制使用的动作选项组（覆盖原来的静态组）。
# 标签仍沿用 TOPIC_INTERACTION 的 app 标签，只有选项与问句被增强。
TIER34_ACTION: Dict[str, str] = {
    "sensory_focus": "tease_body", "anticipation": "tease_body",
    "whisper_words": "kiss_action", "slow_touch": "tease_body",
    "lighting_scent": "blindfold_play", "playful_role": "roleplay_line",
    "timing_pace": "restraint_play", "favorite_place": "roleplay_line",
    "fantasy_share": "roleplay_line",
    "boundaries": "restraint_play", "safe_signal": "restraint_play",
    "check_in": "restraint_play", "bold_wish": "restraint_play",
    "aftercare": "kiss_action", "revisit": "kiss_action",
    "novelty": "blindfold_play", "energy_match": "restraint_play",
    "privacy": "roleplay_line",
}

# 只用于 tier3/4 的代入式动作问句模板：内联 {p1}，并带 {topic}/{act}/{setting}。
# topic 保证同一动作组下的不同主题生成不同 prompt（避免去重门把 tier3/4 大量丢弃），
# act 是动作类别词，setting 是场景，{p1} 内联做玩家代入。
INTENSITY_TEMPLATES: Dict[str, List[str]] = {
    "en": [
        "When it comes to {topic}, which {act} would {p1} secretly want to try?",
        "{setting}, for {topic} — which {act} makes {p1} catch their breath?",
        "Talking about {topic} ({setting}), which {act} is at the top of {p1}'s list?",
        "If {p1} could pick just one {act} for {topic}, which would it be?",
        "{topic} meets {setting} — which {act} feels most like something {p1} would enjoy?",
        "Which {act} would {p1} lean into first, as a way into {topic}?",
    ],
    "zh": [
        "说到{topic}，哪一种{act}是{p1}私下最想试的？",
        "{setting}，说到{topic}，哪一种{act}最让{p1}心跳快一点？",
        "聊到{topic}（{setting}），哪一种{act}排在{p1}清单最前面？",
        "如果为{topic}只选一种{act}，{p1}会选哪个？",
        "{topic}配上{setting}，哪一种{act}最对{p1}的胃口？",
        "作为{topic}的开始，{p1}最想体验哪一种{act}？",
    ],
    "zh_tw": [
        "說到{topic}，哪一種{act}是{p1}私下最想試的？",
        "{setting}，說到{topic}，哪一種{act}最讓{p1}心跳快一點？",
        "聊到{topic}（{setting}），哪一種{act}排在{p1}清單最前面？",
        "如果為{topic}只選一種{act}，{p1}會選哪個？",
        "{topic}配上{setting}，哪一種{act}最對{p1}的胃口？",
        "作為{topic}的開始，{p1}最想體驗哪一種{act}？",
    ],
    "ja": [
        "{topic}について、どの{act}が{p1}がこっそり試してみたいもの？",
        "{setting}、{topic}ならどの{act}が{p1}を一番ドキッとさせる？",
        "{topic}の話（{setting}）で、どの{act}が{p1}のリストの一番上にある？",
        "{topic}のために{act}を一つだけ選ぶなら、{p1}はどれを選ぶ？",
        "{topic}と{setting}で、どの{act}が{p1}の好みに一番合う？",
        "{topic}の始めとして、{p1}が一番体験したい{act}はどれ？",
    ],
    # 韩语：topic/act 词尾辅音元音不定，模板一律不接 -은/-과/-을 等助词，
    # 改用 "어느 {act}인가요" 结构，避免 목소리과 / 놀이은 这类错配。
    "ko": [
        "{topic}, {p1}에게 가장 설레는 {act} 선택은 어느 쪽인가요?",
        "{setting}, {topic} 중 {p1}의 마음을 가장 두근거리게 하는 {act} 선택은?",
        "{topic} 이야기 ({setting}), {p1}의 위시리스트 맨 위에 있는 {act} 선택은?",
        "하나만 고른다면, {p1}에게 {topic}에서 가장 끌리는 {act} 선택은 무엇일까요?",
        "{topic}, {setting} 상황에서 {p1}의 취향에 가장 잘 맞는 {act} 선택은?",
        "{topic}의 시작으로, {p1}에게 가장 어울리는 {act} 선택은 무엇인가요?",
    ],
    "pt_br": [
        "Quando o assunto é {topic}, qual {act} {p1} mais secretamente quer experimentar?",
        "{setting}, para {topic} — qual {act} deixa {p1} mais ansioso?",
        "Falando de {topic} ({setting}), qual {act} está no topo da lista de {p1}?",
        "Se {p1} pudesse escolher só um {act} para {topic}, qual seria?",
        "{topic} — {setting}: qual {act} mais combina com {p1}?",
        "Como começo de {topic}, qual {act} {p1} mais gostaria de viver?",
    ],
    "es": [
        "Cuando se habla de {topic}, ¿qué {act} {p1} más secretamente quiere probar?",
        "{setting}, para {topic} — ¿qué {act} hace que {p1} se quede sin palabras?",
        "Hablando de {topic} ({setting}), ¿qué {act} está primero en la lista de {p1}?",
        "Si {p1} solo pudiera elegir un {act} para {topic}, ¿cuál sería?",
        "{topic} — {setting}: ¿qué {act} va más con {p1}?",
        "Como inicio de {topic}, ¿qué {act} {p1} más querría vivir?",
    ],
}


def validate_interaction_bank(expected_topics: set, locale_count: int = 7) -> None:
    """保证互动库结构完整，避免接入时静默错位。"""
    missing = expected_topics - set(TOPIC_INTERACTION)
    if missing:
        raise ValueError(f"TOPIC_INTERACTION 缺少主题: {sorted(missing)}")
    for topic, (tag, group) in TOPIC_INTERACTION.items():
        if tag not in APP_TAGS:
            raise ValueError(f"非法 app 互动标签: {topic} -> {tag}")
    for name, rows in INTERACTIVE_OPTION_GROUPS.items():
        if len(rows) < 4:
            raise ValueError(f"选项组 {name} 至少应有 4 项，实际 {len(rows)}")
        for row in rows:
            if len(row) != locale_count:
                raise ValueError(f"选项组 {name} 每行应有 {locale_count} 语言")
    if set(P1_WRAPPERS) == set():
        raise ValueError("P1_WRAPPERS 为空")
    # tier3/4 增强数据完整性
    for topic, group in TIER34_ACTION.items():
        if topic not in TOPIC_INTERACTION:
            raise ValueError(f"TIER34_ACTION 主题不在 TOPIC_INTERACTION: {topic}")
        if group not in INTERACTIVE_OPTION_GROUPS:
            raise ValueError(f"TIER34_ACTION 指向非动作组: {topic} -> {group}")
        if group not in GROUP_ACT_NOUN:
            raise ValueError(f"动作组缺类别名词: {group}")
    for group, noun in GROUP_ACT_NOUN.items():
        if len(noun) != locale_count:
            raise ValueError(f"GROUP_ACT_NOUN[{group}] 应有 {locale_count} 语言")
    expected_locales = set(P1_WRAPPERS)
    for lang, tmpls in INTENSITY_TEMPLATES.items():
        if lang not in expected_locales:
            raise ValueError(f"INTENSITY_TEMPLATES 多出语言: {lang}")
        if not tmpls:
            raise ValueError(f"INTENSITY_TEMPLATES[{lang}] 为空")
        for t in tmpls:
            if "{p1}" not in t or "{act}" not in t or "{topic}" not in t:
                raise ValueError("代入式模板缺 {p1}/{act}/{topic}: " + t)
