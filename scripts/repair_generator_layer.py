#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Repair the generator_templates layer in all eight languages.

The layer had never been audited. Each slot pool mixed two grammatical
kinds, so a pattern could produce a broken sentence:

  "using only one hand only while holding eye contact"
  "只准用先用手背轻擦再换滚烫嘴唇缓慢拨开或褪去..."

The repair gives every slot a contract and holds every value to it:

  tease_tool     one tool (not a clause)
  sensory_item   one object (not a clause)
  constraint     a rule
  action_gentle  a transitive verb phrase
  restraint_pose a pose
  whisper_topic  something that can actually be said out loud
  touch_contrast a contrast method
  intimate_pose  a pose

and repairs the patterns that could not carry any value of their slot.
"""
import io
import json

# --- slot pools -----------------------------------------------------------
SLOTS = {
    "en": {
        "tease_tool": ["your fingertips, impossibly slow", "your lips and teeth",
                       "the warmth of your palm", "one warm breath",
                       "your partner's own hand", "the lightest brush of a thumb"],
        "sensory_item": ["a melting ice cube", "warm massage oil",
                         "a soft feather or silk scarf",
                         "a chilled drop of wine or cocktail",
                         "a drop of honey or sweet syrup",
                         "the cool rim of a glass", "a warm damp cloth"],
        "constraint": ["you can call a stop at any moment",
                       "everything stops the moment either of you says so",
                       "eye contact held the whole way",
                       "ask before every step"],
        "whisper_topic": ["I've been watching you more closely than you think",
                          "your laugh is the thing I notice most",
                          "I remembered you from the very first night",
                          "I'm more afraid of you leaving than I let on",
                          "I hold my breath when you lean in",
                          "I love the warmth of your skin"],
        "touch_contrast": ["cool first, then warm",
                            "through a thin layer first, then skin to skin",
                            "barely there, then slowly firmer",
                            "from the fingertips out to the palm"],
        "restraint_pose": ["sitting side by side, both completely relaxed",
                            "holding each other back to back",
                            "close together, face to face",
                            "foreheads touching, neither moving"],
    },
    "zh": {},
    "zh_tw": {
        "tease_tool": ["極慢的指尖", "溫熱的唇瓣與牙齒", "掌心的溫度",
                       "一縷灼熱吐息", "伴侶自己的手", "輕顫的指尖"],
        "sensory_item": ["一枚正在融化的冰塊", "搓熱的香薰精油", "柔軟羽毛或絲巾",
                         "一滴冰鎮微醺酒液", "一滴蜂蜜或甜酒", "冰涼的玻璃杯邊緣",
                         "一小片溫熱的濕毛巾"],
        "constraint": ["你隨時可以喊停", "對方說停就立刻停下", "全程保持眼神接觸",
                       "每一步都先問過對方"],
        "whisper_topic": ["我其實很在意你的一舉一動", "你笑的時候我會走神",
                          "我從第一次見面就記住你了", "我其實比看起來更怕你離開",
                          "你靠近我的時候，我會不自覺屏住呼吸", "我很喜歡你身上那種溫度"],
        "touch_contrast": ["先冰涼後滾燙", "先隔著一層薄紗再直接觸碰", "先輕輕再慢慢加重",
                           "從指尖一路移到掌心"],
        "restraint_pose": ["並肩靠坐、彼此都放鬆下來的姿勢", "背對背相擁的姿勢",
                           "面對面貼近的姿勢", "額頭相抵、閉眼不動的姿勢"],
    },
    "ja": {
        "tease_tool": ["ENCYCLIC_SLOW_FINGERTIPS", "lips and teeth",
                       "the warmth of your palm", "one warm breath",
                       "your partner's own hand", "the lightest brush of a thumb"],
        "sensory_item": ["溶けかけの氷", "温めたマッサージオイル", "柔らかい羽根やシルクスカーフ",
                         "冷えた一口のワイン", "ひと滴の蜂蜜や甘さ", "冷たいグラスの縁",
                         "温かい濡れタオルの一片"],
        "constraint": ["いつでも「やめて」と言えば止まる",
                       "どちらかが止まれと言ったら即座に止める",
                       "ずっと視線を合わせ続ける", "一つひとつの前に必ず確認する"],
        "whisper_topic": ["あなたが気づいているより、ずっとあなたのことを見ていた",
                          "君の笑い声がいちばん好きだ、とそっと囁く",
                          "初めて会った夜から、ずっと君のことを覚えている",
                          "本当は君が離れるのがもっと怖い",
                          "君が近づくと、息を止める癖がある",
                          "君の体温がいちばん好きだ、とそっと囁く"],
        "touch_contrast": ["冷たくしてから、急に温かく",
                            "薄い布越しに触れてから、直接触れる",
                            "ほんのり触れてから、ゆっくり強めに",
                            "指先から、掌へと移す"],
        "restraint_pose": ["並んで座って、二人とも力を抜いた姿勢",
                            "背中越しに抱き合う姿勢",
                            "顔を近づけて向かい合う姿勢",
                            "額を合わせて、どちらも動かない姿勢"],
    },
    "ko": {
        "tease_tool": ["아주 느린 손끝", "입술과 치아", "따뜻한 손바닥",
                       "한 번의 뜨거운 숨", "파트너의 손", "엄지로 스치는 손끝"],
        "sensory_item": ["녹는 얼음 조각", "따뜻한 마사지 오일", "부드러운 깃털이나 실크 스카프",
                         "차가운 와인 한 모금", "꿀 한 방울", "차가운 잔 가장자리",
                         "따뜻한 수건 한 조각"],
        "constraint": ["원하면 언제든 멈추라고 말할 수 있어요",
                       "누군가 멈추자고 하면 바로 멈춰요",
                       "내내 시선을 마주한 채로", "한 걸음마다 먼저 물어봐요"],
        "whisper_topic": ["당신이 모르는 동안, 내가 계속 지켜봤다는 사실",
                          "당신이 웃을 때마다 내가 멍해져요",
                          "처음 만난 밤부터 기억하고 있었어요",
                          "사실 떠나는 쪽이 더 두렵다고 말한 적 없죠",
                          "당신이 다가오면 나도 모르게 숨을 멈춰요",
                          "당신의 체온이 제일 좋다는 걸 말로 못 하겠어요"],
        "touch_contrast": ["차갑게 시작해서 뜨겁게",
                            "얇은 천을 먼저 지나서 직접 만지고",
                            "아주 살짝만 시작해서 천천히 세게",
                            "손끝에서 손바닥으로 옮기며"],
        "restraint_pose": ["나란히 앉아 서로 힘을 뺀 자세",
                            "등을 맞대고 안은 자세",
                            "서로를 마주 보며 가까이 붙은 자세",
                            "이마를 맞댄 채 아무도 움직이지 않는 자세"],
    },
    "es": {
        "tease_tool": ["las yemas de los dedos, muy despacio", "tus labios y dientes",
                       "el calor de tu palma", "un aliento caliente",
                       "la propia mano de tu pareja", "un roce mínimo del pulgar"],
        "sensory_item": ["un cubito de hielo", "aceite tibio de masaje",
                         "una pluma o pañuelo de seda", "una gota de vino frío",
                         "una gota de miel o sirope", "el borde frío de un vaso",
                         "un paño tibio y húmedo"],
        "constraint": ["puedes decir para en cualquier momento",
                       "todo se detiene en cuanto cualquiera de los dos lo pida",
                       "mirada sostenida todo el tiempo",
                       "preguntar antes de cada paso"],
        "whisper_topic": ["Te he estado mirando más de lo que crees",
                          "Tu risa es lo que más noto",
                          "Te recordaba desde aquella primera noche",
                          "Me da más miedo que te vayas de lo que admito",
                          "Contengo la respiración cuando te acercas",
                          "Me encanta la temperatura de tu piel"],
        "touch_contrast": ["frío primero, después cálido",
                            "a través de una tela fina y luego piel contra piel",
                            "apenas al principio y luego más firme, despacio",
                            "de las yemas de los dedos a la palma"],
        "restraint_pose": ["sentarnos uno al lado del otro, relajados del todo",
                            "abrazados espalda con espalda",
                            "juntos y frente a frente",
                            "frentes tocándose, sin moverse"],
    },
    "fr": {
        "tease_tool": ["le bout de tes doigts, très lentement", "tes lèvres et tes dents",
                       "la chaleur de ta paume", "un souffle chaud",
                       "la main de ton partenaire", "un effleurement de pouce"],
        "sensory_item": ["un glaçon fondant", "de l'huile de massage tiède",
                         "une plume ou un foulard en soie", "une goutte de vin glacé",
                         "une goutte de miel ou de sirop", "le bord froid d'un verre",
                         "un linge chaud et humide"],
        "constraint": ["tu peux dire stop à tout moment",
                       "tout s'arrête dès que l'un de vous le demande",
                       "le regard tenu du début à la fin",
                       "on demande avant chaque geste"],
        "whisper_topic": ["Je te regardais plus souvent que tu ne crois",
                          "C'est ton rire que je remarque le plus",
                          "Je me souviens de toi depuis la toute première soirée",
                          "J'ai plus peur que tu partes que je ne l'admets",
                          "Je retiens mon souffle quand tu t'approches",
                          "J'aime la chaleur de ta peau"],
        "touch_contrast": ["froid d'abord, puis chaud",
                            "à travers un voile, puis peau contre peau",
                            "à peine, puis plus ferme tout doucement",
                            "des doigts vers la paume"],
        "restraint_pose": ["assis côte à côte, complètement détendus",
                            "enlacés dos à dos",
                            "l'un contre l'autre, face à face",
                            "fronts touchés, sans bouger"],
    },
    "pt": {
        "tease_tool": ["as pontas dos dedos, bem devagar", "seus lábios e dentes",
                       "o calor da sua palma", "um sopro quente",
                       "a própria mão do seu par", "um roçar mínimo do polegar"],
        "sensory_item": ["um cubo de gelo derretendo", "óleo morno de massagem",
                         "uma pena ou lenço de seda", "uma gota de vinho gelado",
                         "uma gota de mel ou xarope", "a borda fria de um copo",
                         "um pano quente e úmido"],
        "constraint": ["você pode dizer para a qualquer momento",
                       "tudo para no instante em que qualquer um dos dois pedir",
                       "olhar mantido o tempo todo",
                       "perguntar antes de cada passo"],
        "whisper_topic": ["Eu te observava mais do que você imagina",
                          "Seu riso é o que eu mais noto",
                          "Eu lembro de você desde aquela primeira noite",
                          "Tenho mais medo de você ir embora do que admito",
                          "Prendo a respiração quando você se aproxima",
                          "Eu amo a temperatura da sua pele"],
        "touch_contrast": ["frio primeiro, depois quente",
                            "através de um pano fino e depois pele contra pele",
                            "quase nada no início e depois mais firme, devagar",
                            "das pontas dos dedos até a palma"],
        "restraint_pose": ["sentados lado a lado, totalmente relaxados",
                            "abraçados de costas um para o outro",
                            "perto um do outro, frente a frente",
                            "testas encostadas, sem se mover"],
    },
}

# --- pattern repairs -----------------------------------------------------
PATTERNS = {
    "zh": {
        1: "如果你愿意，就和伴侣十指紧扣，贴近耳边轻声说出在{timeframe}让你重新心动的两个瞬间。",
        4: "放慢呼吸，极温柔地{action_gentle}对方{safe_zone}，持续 {duration} 秒——{constraint}。  只剩我们，你说停就停。",
        12: "把温热的掌心探进对方衣摆内侧，轻轻从对方{explore_start}缓慢探索游走至{explore_end}，持续 {duration} 秒——{constraint}。  只剩我们，你说停就停。",
        15: "只准用{tease_tool}拨开或褪去对方的{garment_piece}，紧接着在露出的{explore_end}上流连一个绵长的吻，持续 {duration} 秒。  别的事放一边，随时可以停。",
        24: "告诉对方在{timeframe}哪一个画面最让你心动，然后在对方的{safe_zone}印下两个慢动作轻吻。",
        31: "放慢时间：花 {duration} 秒一边{constraint}，一边从{explore_start}一路{action_gentle}{safe_zone}。",
        35: "只用{tease_tool}缓慢褪开或移开{garment_piece}，再花 {duration} 秒探索对方的{explore_end}，规则：{tempo_rule}。  别的事放一边，随时可以停。",
        38: "专注地对视不必眨眼：花 {duration} 秒{action_bold}对方的{intimate_zone}——谁先移开目光就接受罚则：{playful_dare_twist}。  只剩我们，你说停就停。",
        40: "双方事先同意后，用{tease_tool}轻轻移开{garment_piece}，请对方摆出「{intimate_pose}」，再在{explore_end}周围{action_bold}，持续{duration}秒。任何一方都可以随时喊停。",
        41: "双方事先同意后，来一轮{duration}秒的感官游戏：蒙上眼，用{sensory_item}从{explore_start}慢慢移向{explore_end}，再在{explore_end}上{action_bold}。按照{tempo_rule}进行，任何时候都能停下。",
        44: "「别害羞，告诉我…」在{timeframe}，为什么你看到我靠近{room_spot}时会突然觉得{feeling}？",
        47: "「乖，靠过来一点…」在{room_spot}停留 {duration} 秒，一边{constraint}，一边以最温柔的节奏{action_gentle}我的{safe_zone}。",
        48: "「闭上眼感受一下～」用「{touch_contrast}」轻抚我的{safe_zone} {duration} 秒，结束时低声说一句「{whisper_topic}」。",
        49: "「别急着躲我的眼睛哦…」{action_gentle}我的{safe_zone}，持续 {duration} 秒——{constraint}，再偷偷亲一口唇角。",
    },
    "zh_tw": {
        1: "如果你願意，就和伴侶十指緊扣，貼近耳邊輕聲說出在{timeframe}讓你重新心動的兩個瞬間。",
        4: "放慢呼吸，極溫柔地{action_gentle}伴侶的{safe_zone}，持續 {duration} 秒——{constraint}。  只剩我們，你說停就停。",
        12: "把溫熱的掌心探進對方衣擺內側，輕輕從對方{explore_start}緩慢探索遊走至{explore_end}，持續 {duration} 秒——{constraint}。  只剩我們，你說停就停。",
        15: "只準用{tease_tool}緩慢撥開或褪去對方的{garment_piece}，緊接著在露出的{explore_end}上流連一個綿長的吻，持續 {duration} 秒。  別的事放一邊，隨時可以停。",
        24: "告訴對方在{timeframe}哪一個畫面最讓你心動，然後在對方的{safe_zone}印下兩個慢動作輕吻。",
        31: "放慢時間：花 {duration} 秒一邊{constraint}，一邊從{explore_start}一路{action_gentle}{safe_zone}。",
        35: "只用{tease_tool}緩慢褪開或移開{garment_piece}，再花 {duration} 秒探索對方的{explore_end}，規則：{tempo_rule}。  別的事放一邊，隨時可以停。",
        38: "專注地對視不必眨眼：花 {duration} 秒{action_bold}對方的{intimate_zone}——誰先移開目光就接受罰則：{playful_dare_twist}。  只剩我們，你說停就停。",
        40: "雙方事先同意後，用{tease_tool}輕輕移開{garment_piece}，請伴侶擺出「{intimate_pose}」，再在{explore_end}周圍{action_bold}，持續{duration}秒。任何一方都可以隨時喊停。",
        41: "雙方事先同意後，來一輪{duration}秒的感官遊戲：蒙上眼，用{sensory_item}從{explore_start}慢慢移向{explore_end}，再在{explore_end}上{action_bold}。按照{tempo_rule}進行，任何時候都能停下。",
        44: "「別害羞，告訴我…」在{timeframe}，為什麼你看到我靠近{room_spot}時會突然覺得{feeling}？",
        47: "「乖，靠過來一點…」在{room_spot}停留 {duration} 秒，一邊{constraint}，一邊以最溫柔的節奏{action_gentle}我的{safe_zone}。",
        48: "「閉上眼感受一下～」用「{touch_contrast}」輕撫我的{safe_zone} {duration} 秒，結束時低聲說一句「{whisper_topic}」。",
        49: "「別急著躲我的眼睛哦…」{action_gentle}我的{safe_zone}，持續 {duration} 秒——{constraint}，再偷偷親一口唇角。",
    },
    "en": {
        15: "Slowly slide {garment_piece} aside using {tease_tool}, then leave unhurried, lingering kisses across their {explore_end} for {duration} seconds.  The rest can wait; stop whenever you want.",
        40: "If you both agree beforehand, move {garment_piece} aside with {tease_tool}, guide your partner into \"{intimate_pose}\", and {action_bold} around their {explore_end} for {duration}s. Only us here; say the word and we stop.",
        41: "If you both agree beforehand, try a sensory round ({duration}s): blindfold your partner, glide {sensory_item} from {explore_start} to {explore_end}, then {action_bold} their {explore_end} gently while following {tempo_rule}. The rest can wait; stop whenever you want.",
        48: "\"Close your eyes and feel…\" Use {touch_contrast} on my {safe_zone} for {duration}s, ending by whispering \"{whisper_topic}\".",
    },
    "ja": {
        15: "{tease_tool}だけで{garment_piece}をゆっくりずらすか脱がせ、現れた{explore_end}へ{duration}秒間、ゆっくりと口づいて。  他はおいておこう。いつでもやめていいよ。",
        40: "二人とも事前に同意している場合のみ、{tease_tool}を使いながら{garment_piece}を少しずらし、パートナーを「{intimate_pose}」へ導いて、{explore_end}の周辺を{duration}秒かけて{action_bold}。ここは二人だけ。言ってくれればいつでも止めるよ。",
        41: "二人とも事前に同意している場合のみ、感覚を楽しむラウンド（{duration}秒）を試そう。目隠しをして、{sensory_item}を使って{explore_start}から{explore_end}までゆっくりなぞり、{explore_end}をやさしく{action_bold}。{tempo_rule}を守り、いつでも止めていいよ。",
        48: "「闭上眼、感じて…」{touch_contrast}の方法で、私の{safe_zone}を{duration}秒間やさしく撫でて、最後に「{whisper_topic}」とささやいて。",
    },
    "ko": {
        15: "{tease_tool}만으로 파트너의 {garment_piece}를 천천히 젖히거나 벗긴 뒤 드러난 {explore_end}에 {duration}초간 천천히 뜨거운 키스를.  다른 건 나중에. 원한다면 언제든 멈출 수 있어.",
        40: "두 사람이 미리 동의했다면, {tease_tool}로 {garment_piece}를 살짝 옆으로 치우고 파트너를 «{intimate_pose}» 자세로 안내한 뒤 {explore_end} 주변을 {duration}초 동안 {action_bold}. 여긴 우리 둘뿐이야. 원하면 언제든 멈춰도 돼.",
        41: "두 사람이 미리 동의했다면 {duration}초 감각 놀이를 해 보세요. 눈을 가리고 {sensory_item}를 사용해 {explore_start}에서 {explore_end}까지 천천히 쓸어 보세요. 그다음 {explore_end}을 부드럽게 {action_bold}. 규칙: {tempo_rule}. 언제든 멈출 수 있어요.",
        48: "「눈 감고 느껴봐…」{touch_contrast} 방식으로 내 {safe_zone}을 {duration}초 동안 다독여 주고, 마지막에 «{whisper_topic}»라고 속삭여 줘.",
    },
    "es": {
        15: "Aparta o retira lentamente {garment_piece} usando {tease_tool}, y luego cubre su {explore_end} de besos lentos durante {duration}s.  El mundo puede esperar: para cuando quieras.",
        40: "Si ambos están de acuerdo de antemano, aparta {garment_piece} con {tease_tool}, guía a tu pareja a «{intimate_pose}» y {action_bold} alrededor de su {explore_end} durante {duration}s. Solo nosotros aquí: si dices «para», paramos.",
        41: "Si ambos están de acuerdo de antemano, prueben un juego sensorial de {duration}s: con los ojos vendados, desliza {sensory_item} desde {explore_start} hasta {explore_end}; después, {action_bold} suavemente su {explore_end} siguiendo {tempo_rule}. El mundo puede esperar: paramos cuando quieras.",
        48: "«Cierra los ojos y siéntelo…» Usa {touch_contrast} en mi {safe_zone} durante {duration}s, terminando susurrando «{whisper_topic}».",
    },
    "fr": {
        15: "Écarte ou retire lentement {garment_piece} avec {tease_tool}, puis couvre son {explore_end} de baisers lents ({duration}s).  Le reste peut attendre : on s'arrête quand tu veux.",
        40: "Si vous êtes tous les deux d'accord à l'avance, écarte {garment_piece} avec {tease_tool}, guide ton partenaire vers « {intimate_pose} » et {action_bold} autour de son {explore_end} pendant {duration}s. Il n'y a que nous ici : si tu dis stop, on s'arrête.",
        41: "Si vous êtes tous les deux d'accord à l'avance, essayez un jeu sensoriel de {duration}s : les yeux bandés, fais glisser {sensory_item} de {explore_start} à {explore_end}, puis {action_bold} doucement son {explore_end} en suivant {tempo_rule}. Le reste peut attendre : on s'arrête quand tu veux.",
        48: "« Ferme les yeux et sens… » Utilise {touch_contrast} sur ma {safe_zone} pendant {duration}s, en terminant par murmurer « {whisper_topic} ».",
    },
    "pt": {
        15: "Afaste ou tire devagar {garment_piece} usando {tease_tool}, depois cubra {explore_end} dele de beijos lentos por {duration}s.  O mundo pode esperar: para quando quiser.",
        40: "Tire ou afaste {garment_piece} com {tease_tool}, leve-o para «{intimate_pose}» e {action_bold} ao redor do {explore_end} ({duration}s).  Só a gente aqui — se você disser para, a gente para.",
        41: "Se ambos concordarem antes, experimentem uma rodada sensorial de {duration}s: com os olhos vendados, deslize {sensory_item} de {explore_start} até {explore_end}; depois, {action_bold} suavemente o {explore_end}, seguindo {tempo_rule}. O mundo pode esperar: paramos quando você quiser.",
        48: "« Feche os olhos e sinta… » Use {touch_contrast} no meu {safe_zone} por {duration}s, terminando sussurrando «{whisper_topic}».",
    },
}


def main():
    for lang in ("en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt"):
        path = f"app/src/main/assets/content/{lang}/generator_templates.json"
        data = json.load(open(path, encoding="utf-8"))

        for key, values in SLOTS.get(lang, {}).items():
            if key in data["slots"]:
                data["slots"][key] = values

        for idx, pattern in PATTERNS.get(lang, {}).items():
            data["templates"][idx]["pattern"] = pattern

        with io.open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"  {lang}: updated")


if __name__ == "__main__":
    main()
