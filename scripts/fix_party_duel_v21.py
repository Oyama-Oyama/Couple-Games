# -*- coding: utf-8 -*-
"""Rewrite the Spanish and Portuguese party_duel v21 entries.

The Spanish and Portuguese party_duel v21 cards were machine-translated from
the English source and read badly ("rozar tu el hombro", "hacer recorre",
"Alza su mentón"). The Chinese source has unambiguous slot boundaries, so
this script parses the Chinese entries and rebuilds the Spanish and
Portuguese ones from per-language slot vocabularies and templates.

Each language gets its own wording: the Spanish and Portuguese sentences are
not translations of each other, they are built from their own slot tables.

Run:  python scripts/fix_party_duel_v21.py [--dry]
"""
import argparse
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "app", "src", "main", "assets", "content")

# ---------------------------------------------------------------------------
# Slot vocabulary, per language.
# ---------------------------------------------------------------------------
# t1: (setting, corner, topic)
ES_T1 = {
    "灯光昏暗的精品酒店酒吧": "un bar de hotel boutique con la luz a medias",
    "隐秘的深夜爵士吧": "un bar de jazz nocturno y discreto",
    "雨夜高空景观套房": "una suite con vistas panorámicas en una noche de lluvia",
    "私密温泉露台": "una terraza de termas privada",
    "挂满星星的私密小院": "un patio privado con luces de estrella",
    "拉上纱帘的午后落地窗": "el ventanal de la tarde tras la tela sheer",
    "飘着香薰的温水浴缸旁": "la bañera caliente con aroma flotando",
    "暖黄灯光的独立影音房": "una sala de cine privada con luz ámbar",
    "微风吹过的海边露营车": "una furgoneta junto al mar con brisa",
    "只有雨声的阁楼小床": "el altillo con solo el sonido de la lluvia",
    "洒满月光的窗台飘窗": "el ventanal bañado de luz de luna",
    "烛光摇曳的露台": "la terraza con velas titilando",
    "午夜听海的阳台": "el balcón que oye el mar a medianoche",
    "燃着壁炉的山间木屋": "la cabaña de montaña con la chimenea encendida",
    # corner
    "昏暗的门框旁": "junto al marco de la puerta en penumbra",
    "暖灯下的飘窗边": "junto al ventanal con lámpara cálida",
    "柔和灯光下的玄关": "en el recibidor con luz suave",
    "落地窗帘后": "tras las cortinas de sheer",
    "床沿边上": "en el borde de la cama",
    "厨房吧台边": "en la encimera de la cocina",
    "只留一盏暖灯的床头": "en la mesilla con una sola lámpara cálida",
    "软软的床尾": "al pie de la cama blanda",
    "铺满抱枕的榻榻米": "entre los cojines del suelo",
    "卧室墙边": "contra la pared del dormitorio",
    "沙发角落": "en el rincón del sofá",
    "点着夜灯的地毯上": "sobre la alfombra con la lamparita",
    "沙发扶手旁": "en el reposabrazos del sofá",
    "微暗的衣帽间门旁": "junto a la puerta del armario a media luz",
    "暖光梳妆台前": "frente al tocador de luz cálida",
    "全身镜前": "delante del espejo de cuerpo entero",
    # topic
    "关灯之后你最渴望被触碰的方式": "cómo te gustaría que te tocaran al apagar la luz",
    "平时牵手时你悄悄藏在心底的小念头": "el secretito que guardas al cogernos de la mano",
    "今天在心里偷偷想过的一个坏念头": "el mal pensamiento que hoy has pensado en secreto",
    "今晚最想看对方穿上——或松开——的衣服": "qué ropa te gustaría verla poner — o quitarse — esta noche",
    "今晚睡前你最想被我怎么哄": "cómo quieres que te mime antes de dormir esta noche",
    "哪一次拥抱让你久久不愿松手": "qué abrazo te hizo no querer soltar",
    "最想把伴侣拉去偷吻的危险角落": "el rincón peligroso al que quieres arrastrarle para robarle un beso",
    "我哪一种撒娇最让你毫无招架之力": "cuál de mis mimos te deja sin defensa",
    "如果现在关掉所有灯你最想先做什么": "si apagáramos todas las luces, qué harías primero",
    "伴侣发出的哪种声音最让你瞬间失控": "qué sonido de tu pareja te hace perder el control",
    "第一次见我就让你脸红的小细节": "el detalle que te hizo sonrojar la primera vez que me viste",
    "此刻看着我的眼睛心里冒出的第一句话": "la primera frase que te cruza la mente al mirarme a los ojos",
    "天亮前最想一起解锁的一场私密幻想": "la fantasía privada que más quieres desbloquear antes del amanecer",
    "今晚究竟是哪一秒让你彻底没法冷静": "en qué segundo exacto de esta noche dejas de poder mantener la calma",
    "你最迷恋我吻你时的哪一个小习惯": "qué manía mía al besarte es la que más te fascina",
    "接下来最想吻遍的那个身体角落": "la siguiente esquina de tu cuerpo que quieres besar a partes",
}

ES_T1_TEMPLATE = ("Nunca he soñado en secreto con arrastrarte hasta {} para hablar de «{}» "
                  "en {}.")

# t2: (scene, action, body part)
ES_T2 = {
    "暖灯下的飘窗边": "junto al ventanal con lámpara cálida",
    "柔和灯光下的玄关": "en el recibidor con luz suave",
    "落地窗帘后": "tras las cortinas de sheer",
    "床沿边上": "en el borde de la cama",
    "厨房吧台边": "en la encimera de la cocina",
    "只留一盏暖灯的床头": "en la mesilla con una sola lámpara cálida",
    "软软的床尾": "al pie de la cama blanda",
    "铺满抱枕的榻榻米": "entre los cojines del suelo",
    "卧室墙边": "contra la pared del dormitorio",
    "沙发角落": "en el rincón del sofá",
    "点着夜灯的地毯上": "sobre la alfombra con la lamparita",
    "沙发扶手旁": "en el reposabrazos del sofá",
    "微暗的衣帽间门旁": "junto a la puerta del armario a media luz",
    "暖光梳妆台前": "frente al tocador de luz cálida",
    "全身镜前": "delante del espejo de cuerpo entero",
    "昏暗的门框旁": "junto al marco de la puerta en penumbra",
}

ES_T2_ACT = {
    "先稳稳牵住手，再换成羽毛般轻的触碰": "sujetar con firmeza y cambiar a un roce de pluma",
    "隔着衣料先暖暖地贴一会儿，再轻轻牵住手": "apoyar las palmas tibias sobre la ropa y luego entrelazar los dedos",
    "先温热掌心慢滑再突然拉进怀里绵长的吻": "recorrer con las palmas tibias y de pronto atraer para un beso largo",
    "先轻抚发丝再扣住后脑勺拉近": "acariciar el pelo y sujetar la nuca para acercar",
    "先轻轻握住手，再慢慢落下一个温柔的吻": "sujetar la mano despacio y dejar un beso suave",
    "先轻吹微凉气息再立刻覆上滚烫湿吻": "soplar un aliento fresco y enseguida besar",
    "指腹轻轻划过手心，再慢慢握紧十指": "recorrer la palma con las yemas y entrelazar los dedos despacio",
    "先俏皮轻吻一口再立刻用呼吸顺着温柔安抚的气息": "dar un beso coqueto y dejar que el aliento acaricie",
    "先轻吹一口暖气再极慢吻上去": "soplar aire cálido y besar muy despacio",
    "指尖轻轻划过，再落下一个软软的吻": "recorrer la piel con la yema y dejar un beso blando",
    "先在呼吸可及处停住，再温柔地靠近": "quedarse a un suspiro de distancia y acercarse despacio",
    "先轻蹭鼻尖再突然落下一记慢吻": "rozar la nariz y dejar caer un beso lento"
}

ES_T2_PART = {
    "掌心与指尖": "tu palma y tus dedos",
    "肩头": "tu hombro",
    "后颈发际": "la nuca",
    "眉心与眼角": "tu sien y el canto de tu ojo",
    "锁骨窝": "la horquilla del cuello",
    "前臂内侧": "el interior del antebrazo",
    "耳廓边缘": "el borde de la oreja",
    "脸颊与下颌线": "tu mejilla y tu mandíbula",
    "鼻尖与唇角": "la punta de tu nariz y la comisura de tus labios",
    "指节与虎口": "tus nudillos y tu pulgar",
    "耳后敏感处": "detrás de la oreja",
    "手腕内侧": "la muñeca interior",
    "锁骨外侧": "la clavícula exterior",
    "上背肩胛": "los omóplatos",
    "颈侧线条": "el lateral del cuello",
    "下巴尖": "la punta de la barbilla",
    "后颈发际线": "la línea del pelo en la nuca",
    "腰窝": "el hueco de la cintura",
    "大腿内侧": "el interior del muslo",
    "胸口与侧肋": "tu pecho y tus costillas",
    "小腹线条": "la línea del bajo vientre",
    "腰侧凹陷处": "el hueco de la cintura"
}

ES_T2_TEMPLATE = ("Nunca he sentido un impulso repentino {} de {} sobre {}.")

# t3: (scene, place, action)
ES_T3 = {
    "柔和灯光下的玄关": "en el recibidor con luz suave",
    "落地窗帘后": "tras las cortinas de sheer",
    "床沿边上": "en el borde de la cama",
    "厨房吧台边": "en la encimera de la cocina",
    "只留一盏暖灯的床头": "en la mesilla con una sola lámpara cálida",
    "软软的床尾": "al pie de la cama blanda",
    "铺满抱枕的榻榻米": "entre los cojines del suelo",
    "卧室墙边": "contra la pared del dormitorio",
    "沙发角落": "en el rincón del sofá",
    "点着夜灯的地毯上": "sobre la alfombra con la lamparita",
    "沙发扶手旁": "en el reposabrazos del sofá",
    "微暗的衣帽间门旁": "junto a la puerta del armario a media luz",
    "暖光梳妆台前": "frente al tocador de luz cálida",
    "全身镜前": "delante del espejo de cuerpo entero",
    "昏暗的门框旁": "junto al marco de la puerta en penumbra",
    "暖灯下的飘窗边": "junto al ventanal con lámpara cálida",
    "用唇舌与指尖交替挑逗锁骨": "acariciar la clavícula alternando labios y dedos",
    "落下让人喘不过气的绵长的吻于腰窝": "dejar un beso largo que te deja sin aire en el hueco de la cintura",
    "张唇贴肤落满灼热湿吻于耳垂": "apoyar los labios ardientes en el lóbulo de la oreja",
    "轻温柔的吻后再绵长绵长的吻胯骨边缘": "un beso suave y después otro muy lento en el borde de la cadera",
    "俏皮轻吻后再温柔吻平颈侧": "dar un beso coqueto y después besar despacio el lateral del cuello",
    "用唇舌与指尖交替挑逗后颈发际线": "acariciar la línea de la nuca alternando labios y dedos",
    "温柔轻吻后背脊柱": "besar con ternura la línea de la espalda",
    "落下让人喘不过气的绵长的吻于小腹线条": "dejar un beso largo que te deja sin aire sobre el bajo vientre",
    "张唇贴肤落满灼热湿吻于小腹线条": "apoyar los labios ardientes sobre la línea del bajo vientre",
    "轻温柔的吻后再绵长绵长的吻腰窝": "un beso suave y después otro muy lento en el hueco de la cintura",
    "全员下班后锁上只有我们两个人的地方门的深夜加班": "la noche en que cerramos la puerta y nos quedamos solos",
    "未来 10 分钟一方拥有绝对指令权": "diez minutos en los que uno de los dos tiene el mando absoluto",
    "丝绒试衣间帘子后一层层褪去外衣": "un probador tras una cortina de terciopelo, quitándonos la ropa por capas",
    "用假名溜进顶层套房的秘密私奔": "entrar a escondidas en una suite con nombres falsos",
    "打烊后渐渐越界的 VIP 私密按摩": "un masaje privado que cruza la línea después de cerrar",
    "蒙住双眼只靠皮肤与唇舌品尝的秘密夜宴": "una cata a ciegas en la que solo mandan la piel y los labios",
    "午夜酒店酒吧里眼神勾缠的两个陌生人": "dos desconocidos que se cruzan las miradas en un bar de hotel a medianoche",
    "顺着极慢的气息轻轻拂过后颈发际线": "recorrer con un aliento lentísimo la línea de la nuca",
    "俏皮轻吻后再温柔吻平后背脊柱": "dar un beso coqueto y después besar despacio la línea de la espalda",
    "用唇舌与 fingertip 交替挑逗锁骨": "",
    "温柔轻吻胸口与侧肋": "besar con ternura el pecho y las costillas",
    "用湿润舌尖一路描摹小腹线条": "recorrer con la punta húmeda la línea del bajo vientre",
    "落下让人喘不过气的绵长的吻": "dejar un beso largo que te deja sin aire",
    "张唇贴肤落满灼热湿吻": "apoyar los labios ardientes contra tu piel",
    "轻温柔的吻后再绵长绵长的吻": "un beso suave y después otro muy lento",
    "顺着极慢的气息轻轻拂过大腿内侧": "recorrer con un aliento lentísimo el interior del muslo",
    "用唇舌与指尖交替挑逗": "acariciar con labios y dedos alternando",
    "用湿润舌尖一路描摹锁骨": "recorrer con la punta húmeda la clavícula",
    "落下让人喘不过气的绵长的吻于胸口与侧肋": "dejar un beso largo que te deja sin aire en el pecho y las costillas",
    "落下让人喘不过气的绵长的吻于小腹线条": "dejar un beso largo que te deja sin aire sobre el bajo vientre",
    "张唇贴肤落满灼热湿吻于小腹线条": "apoyar los labios ardientes sobre la línea del bajo vientre",
    "绵长绵长的吻腰窝": "un beso muy largo en el hueco de la cintura",
    "顺着极慢的气息轻轻拂过耳垂": "recorrer con un aliento lentísimo el lóbulo de la oreja",
    "俏皮轻吻后再温柔吻平胯骨边缘": "dar un beso coqueto y después besar despacio el borde de la cadera",
    "用唇舌与指尖交替挑逗大腿内侧": "acariciar con labios y dedos alternando el interior del muslo",
}

ES_T3_TEMPLATE = ("Nunca he fantasiado de madrugada con «{}» ni {} {}.")

# t4: (scene, pose, method, body part)
ES_T4 = {
    "落地窗帘后": "tras las cortinas de sheer",
    "床沿边上": "en el borde de la cama",
    "厨房吧台边": "en la encimera de la cocina",
    "只留一盏暖灯的床头": "en la mesilla con una sola lámpara cálida",
    "软软的床尾": "al pie de la cama blanda",
    "铺满抱枕的榻榻米": "entre los cojines del suelo",
    "卧室墙边": "contra la pared del dormitorio",
    "沙发角落": "en el rincón del sofá",
    "点着夜灯的地毯上": "sobre la alfombra con la lamparita",
    "沙发扶手旁": "en el reposabrazos del sofá",
    "微暗的衣帽间门旁": "junto a la puerta del armario a media luz",
    "暖光梳妆台前": "frente al tocador de luz cálida",
    "全身镜前": "delante del espejo de cuerpo entero",
    "昏暗的门框旁": "junto al marco de la puerta en penumbra",
    "暖灯下的飘窗边": "junto al ventanal con lámpara cálida",
    "柔和灯光下的玄关": "en el recibidor con luz suave",
    "轻托下巴并邀请对方对视；对方随时可以移开视线": "levantarle la barbilla para invitarle a mirarte, con libertad para apartar la vista",
    "把伴侣轻轻抵在墙面扶住腰胯": "apoyarlo despacio contra la pared, sujetándole la cintura",
    "不许用手只靠嘴唇与牙齿": "sin manos, solo con labios y dientes",
    "单手、保持对视地": "con una sola mano y sin dejar de mirarte",
    "只靠灼热吐息与唇瓣": "solo con aliento ardiente y labios",
    "先用手背轻擦再换滚烫嘴唇": "primero con el dorso de la mano y luego con labios ardientes",
    "极慢的指尖": "con las yemas, muy despacio",
    "手背轻擦再换滚烫嘴唇": "primero con el dorso de la mano y luego con labios ardientes",
    "用极慢的指尖": "con las yemas, muy despacio",
    "握着伴侣自己的手去引导": "guiando la propia mano de tu pareja",
    "脊柱最深处": "lo más bajo de la columna",
    "臀线与胯骨": "la línea del glúteo y la cadera",
    "胸口与肋骨线条": "el pecho y la línea de las costillas",
    "锁骨下方": "justo bajo la clavícula",
    "大腿内侧": "el interior del muslo",
    "胯部弧线": "la curva de la cadera",
    "小腹敏感线": "la línea sensible del bajo vientre",
    "腰侧凹陷处": "el hueco de la cintura",
}

ES_T4_WAY = {
    "不许用手只靠嘴唇与牙齿": "sin usar las manos, solo con labios y dientes",
    "单手、保持对视地": "con una sola mano y sin dejar de mirarte",
    "只靠灼热吐息与唇瓣": "solo con aliento ardiente y labios",
    "先用手背轻擦再换滚烫嘴唇": "primero con el dorso de la mano y luego con labios ardientes",
    "用极慢的指尖": "con las yemas, muy despacio",
    "握着伴侣自己的手去引导": "guiando la propia mano de tu pareja",
    "手背轻擦再换滚烫嘴唇": "primero con el dorso de la mano y luego con labios ardientes",
    "极慢的指尖": "con las yemas, muy despacio",
}

ES_T4_TEMPLATE = ("Nunca he pensado en secreto {} {} y {} explorar {}.")

# ---------------------------------------------------------------------------
# Portuguese slot vocabulary
# ---------------------------------------------------------------------------
PT_T1 = {
    "灯光昏暗的精品酒店酒吧": "um bar de hotel boutique com luz fraca",
    "隐秘的深夜爵士吧": "um bar de jazz noturno e discreto",
    "雨夜高空景观套房": "uma suíte com vista panorâmica numa noite de chuva",
    "私密温泉露台": "um terraço de termas privativo",
    "挂满星星的私密小院": "um quintal particular com luzes de estrela",
    "拉上纱帘的午后落地窗": "a janela da tarde atrás do voile",
    "飘着香薰的温水浴缸旁": "a banheira quente com aroma no ar",
    "暖黄灯光的独立影音房": "uma sala de cinema privativa com luz âmbar",
    "微风吹过的海边露营车": "uma carrinha à beira-mar com brisa",
    "只有雨声的阁楼小床": "o sótão onde só se ouve a chuva",
    "洒满月光的窗台飘窗": "a janela coberta de luar",
    "烛光摇曳的露台": "o terraço com velas a tremer",
    "午夜听海的阳台": "a varanda que ouve o mar à meia-noite",
    "燃着壁炉的山间木屋": "a cabana na montanha com a lareira acesa",
    "昏暗的门框旁": "junto ao batente da porta na penumbra",
    "暖灯下的飘窗边": "junto à janela com luz quente",
    "柔和灯光下的玄关": "no vestíbulo com luz suave",
    "落地窗帘后": "atrás das cortinas de voile",
    "床沿边上": "à beira da cama",
    "厨房吧台边": "no balcão da cozinha",
    "只留一盏暖灯的床头": "na mesa de cabeceira com uma única luz quente",
    "软软的床尾": "ao pé da cama macia",
    "铺满抱枕的榻榻米": "entre as almofadas no chão",
    "卧室墙边": "encostados à parede do quarto",
    "沙发角落": "no canto do sofá",
    "点着夜灯的地毯上": "sobre o tapete com a lamparina",
    "沙发扶手旁": "no braço do sofá",
    "微暗的衣帽间门旁": "junto à porta do roupeiro em penumbra",
    "暖光梳妆台前": "à frente do toucador com luz quente",
    "全身镜前": "à frente do espelho de corpo inteiro",
    "关灯之后你最渴望被触碰的方式": "como gostarias que te tocassem depois de apagar a luz",
    "平时牵手时你悄悄藏在心底的小念头": "o segredo que guardas quando nos damos as mãos",
    "今天在心里偷偷想过的一个坏念头": "o mau pensamento que hoje esboçaste em segredo",
    "今晚最想看对方穿上——或松开——的衣服": "que roupa gostarias de lhe ver Putting — ou tirar — esta noite",
    "今晚睡前你最想被我怎么哄": "como queres que te mime antes de adormecer esta noite",
    "哪一次拥抱让你久久不愿松手": "qual abraço te fez não querer largar",
    "最想把伴侣拉去偷吻的危险角落": "o canto perigoso para onde queres arrastá-lo para roubar um beijo",
    "我哪一种撒娇最让你毫无招架之力": "qual dos meus mimos te deixa sem defesa",
    "如果现在关掉所有灯你最想先做什么": "se apagássemos todas as luzes, o que farias primeiro",
    "伴侣发出的哪种声音最让你瞬间失控": "que som da tua parceira te faz perder o controlo",
    "第一次见我就让你脸红的小细节": "o detalhe que te fez corar da primeira vez que me viste",
    "此刻看着我的眼睛心里冒出的第一句话": "a primeira frase que te vem à mente ao olharem-me nos olhos",
    "天亮前最想一起解锁的一场私密幻想": "a fantasia privada que mais queres desbloquear antes do amanhecer",
    "今晚究竟是哪一秒让你彻底没法冷静": "em que segundo exacto desta noite deixas de conseguir a calma",
    "你最迷恋我吻你时的哪一个小习惯": " que mania minha ao beijar-te é a que mais te fascina",
    "接下来最想吻遍的那个身体角落": " a próxima esquina do teu corpo que queres beijar por todo",
}

PT_T1_TEMPLATE = ("Nunca sonhei em segredo com arrastar-te até {} para falar de «{}» "
                  "em {}.")

PT_T2 = {
    "暖灯下的飘窗边": "junto à janela com luz quente",
    "柔和灯光下的玄关": "no vestíbulo com luz suave",
    "落地窗帘后": "atrás das cortinas de voile",
    "床沿边上": "à beira da cama",
    "厨房吧台边": "no balcão da cozinha",
    "只留一盏暖灯的床头": "na mesa de cabeceira com uma única luz quente",
    "软软的床尾": "ao pé da cama macia",
    "铺满抱枕的榻榻米": "entre as almofadas no chão",
    "卧室墙边": "encostados à parede do quarto",
    "沙发角落": "no canto do sofá",
    "点着夜灯的地毯上": "sobre o tapete com a lamparina",
    "沙发扶手旁": "no braço do sofá",
    "微暗的衣帽间门旁": "junto à porta do roupeiro em penumbra",
    "暖光梳妆台前": "à frente do toucador com luz quente",
    "全身镜前": "à frente do espelho de corpo inteiro",
    "昏暗的门框旁": "junto ao batente da porta na penumbra",
}

PT_T2_ACT = {
    "先稳稳牵住手，再换成羽毛般轻的触碰": "segurar com firmeza e mudar para um roçar de pluma",
    "隔着衣料先暖暖地贴一会儿，再轻轻牵住手": "pôr as palmas mornas sobre o tecido e depois entrelaçar os dedos",
    "先温热掌心慢滑再突然拉进怀里绵长的吻": "percorrer com as palmas mornas e de repente puxar para um beijo longo",
    "先轻抚发丝再扣住后脑勺拉近": "acariciar o cabelo e prender a nuca para aproximar",
    "先轻轻握住手，再慢慢落下一个温柔的吻": "segurar a mão devagar e deixar um beijo suave",
    "先轻吹微凉气息再立刻覆上滚烫湿吻": "soprar um bafo fresco e logo beijar",
    "指腹轻轻划过手心，再慢慢握紧十指": "percorrer a palma com as pontas dos dedos e entrelaçar as mãos devagar",
    "先俏皮轻吻一口再立刻用呼吸顺着温柔安抚的气息": "dar um beijo brincalhão e deixar o fôlego acariciar",
    "先轻吹一口暖气再极慢吻上去": "soprar ar morno e beijar muito devagar",
    "指尖轻轻划过，再落下一个软软的吻": "percorrer a pele com a ponta do dedo e deixar um beijo macio",
    "先在呼吸可及处停住，再温柔地靠近": "ficar a um suspiro de distância e aproximar devagar",
    "先轻蹭鼻尖再突然落下一记慢吻": "roçar o nariz e deixar cair um beijo lento"
}

PT_T2_PART = {
    "掌心与指尖": "a tua palma e os teus dedos",
    "肩头": "o teu ombro",
    "后颈发际": "a nuca",
    "眉心与眼角": "a tua testa e o canto do teu olho",
    "锁骨窝": "a cava do pescoço",
    "前臂内侧": "o interior do antebraço",
    "耳廓边缘": "a borda da orelha",
    "脸颊与下颌线": "a tua bochecha e a tua mandíbula",
    "鼻尖与唇角": "a ponta do teu nariz e o canto dos teus lábios",
    "指节与虎口": "os teus nós dos dedos e o teu polegar",
    "耳后敏感处": "atrás da orelha",
    "手腕内侧": "o interior do pulso",
    "锁骨外侧": "a parte exterior da clavícula",
    "上背肩胛": "as tuas omoplatas",
    "颈侧线条": "a lateral do teu pescoço",
    "下巴尖": "a ponta do teu queixo",
    "后颈发际线": "a linha do cabelo na nuca",
    "腰窝": "a cava da cintura",
    "大腿内侧": "o interior da coxa",
    "胸口与侧肋": "o teu peito e as tuas costelas",
    "小腹线条": "a linha do baixo ventre",
    "腰侧凹陷处": "a cava da cintura"
}

PT_T2_TEMPLATE = ("Nunca senti um impulso repentino {} de {} sobre {}.")

PT_T3 = {
    "落下让人喘不过气的绵长的吻于腰窝": "deixar um beijo longo que te deixa sem ar na cava da cintura",
    "张唇贴肤落满灼热湿吻于耳垂": "encostar os lábios quentes no lóbulo da orelha",
    "轻温柔的吻后再绵长绵长的吻胯骨边缘": "um beijo suave e depois outro muito lento no bordo da anca",
    "俏皮轻吻后再温柔吻平颈侧": "dar um beijo brincalhão e depois beijar devagar a lateral do pescoço",
    "用唇舌与指尖交替挑逗后颈发际线": "acariciar a linha do cabelo na nuca alternando lábios e dedos",
    "温柔轻吻后背脊柱": "beijar com ternura a linha das costas",
    "张唇贴肤落满灼热湿吻于小腹线条": "encostar os lábios ardentes sobre a linha do baixo ventre",
    "轻温柔的吻后再绵长绵长的吻腰窝": "um beijo suave e depois outro muito longo na cava da cintura",
    "柔和灯光下的玄关": "no vestíbulo com luz suave",
    "落地窗帘后": "atrás das cortinas de voile",
    "床沿边上": "à beira da cama",
    "厨房吧台边": "no balcão da cozinha",
    "只留一盏暖灯的床头": "na mesa de cabeceira com uma única luz quente",
    "软软的床尾": "ao pé da cama macia",
    "铺满抱枕的榻榻米": "entre as almofadas no chão",
    "卧室墙边": "encostados à parede do quarto",
    "沙发角落": "no canto do sofá",
    "点着夜灯的地毯上": "sobre o tapete com a lamparina",
    "沙发扶手旁": "no braço do sofá",
    "微暗的衣帽间门旁": "junto à porta do roupeiro em penumbra",
    "暖光梳妆台前": "à frente do toucador com luz quente",
    "全身镜前": "à frente do espelho de corpo inteiro",
    "昏暗的门框旁": "junto ao batente da porta na penumbra",
    "暖灯下的飘窗边": "junto à janela com luz quente",
    "全员下班后锁上只有我们两个人的地方门的深夜加班": "a noite em que trancamos a porta e ficámos só os dois",
    "未来 10 分钟一方拥有绝对指令权": "dez minutos em que um de nós tem o comando absoluto",
    "丝绒试衣间帘子后一层层褪去外衣": "um provador atrás de uma cortina de veludo, tirando a roupa camada a camada",
    "用假名溜进顶层套房的秘密私奔": "entrar às escondidas numa suite com nomes falsos",
    "打烊后渐渐越界的 VIP 私密按摩": "uma massagem privada que passa a linha depois de fecharem",
    "蒙住双眼只靠皮肤与唇舌品尝的秘密夜宴": "uma degustação às cegas onde só a pele e os lábios mandam",
    "午夜酒店酒吧里眼神勾缠的两个陌生人": "dois desconhecidos que cruzam o olhar num bar de hotel à meia-noite",
    "顺着极慢的气息轻轻拂过后颈发际线": "percorrer com um bafo lentíssimo a linha do cabelo na nuca",
    "俏皮轻吻后再温柔吻平后背脊柱": "dar um beijo brincalhão e depois beijar devagar a linha das costas",
    "用唇舌与指尖交替挑逗锁骨": "acariciar a clavícula alternando lábios e pontas dos dedos",
    "温柔轻吻胸口与侧肋": "beijar com ternura o peito e as costelas",
    "用湿润舌尖一路描摹小腹线条": "percorrer com a ponta húmida a linha do baixo ventre",
    "落下让人喘不过气的绵长的吻": "deixar um beijo longo que te deixa sem ar",
    "张唇贴肤落满灼热湿吻": "encostar os lábios quentes à tua pele",
    "轻温柔的吻后再绵长绵长的吻": "um beijo suave e depois outro muito lento",
    "顺着极慢的气息轻轻拂过大腿内侧": "percorrer com um bafo lentíssimo o interior da coxa",
    "用唇舌与指尖交替挑逗": "acariciar alternando lábios e pontas dos dedos",
    "用湿润舌尖一路描摹锁骨": "percorrer com a ponta húmida a clavícula",
    "落下让人喘不过气的绵长的吻于胸口与侧肋": "deixar um beijo longo que te deixa sem ar no peito e nas costelas",
    "落下让人喘不过气的绵长的吻于小腹线条": "deixar um beijo longo que te deixa sem ar sobre o baixo ventre",
    "绵长绵长的吻腰窝": "um beijo muito longo na cava da cintura",
    "顺着极慢的气息轻轻拂过耳垂": "percorrer com um bafo lentíssimo o lóbulo da orelha",
    "俏皮轻吻后再温柔吻平胯骨边缘": "dar um beijo brincalhão e depois beijar devagar o bordo da anca",
    "用唇舌与指尖交替挑逗大腿内侧": "acariciar o interior da coxa alternando lábios e pontas dos dedos",
}

PT_T3_TEMPLATE = ("Nunca imaginei de madrugada «{}» nem {} {}.")

PT_T4 = {
    "落地窗帘后": "atrás das cortinas de voile",
    "床沿边上": "à beira da cama",
    "厨房吧台边": "no balcão da cozinha",
    "只留一盏暖灯的床头": "na mesa de cabeceira com uma única luz quente",
    "软软的床尾": "ao pé da cama macia",
    "铺满抱枕的榻榻米": "entre as almofadas no chão",
    "卧室墙边": "encostados à parede do quarto",
    "沙发角落": "no canto do sofá",
    "点着夜灯的地毯上": "sobre o tapete com a lamparina",
    "沙发扶手旁": "no braço do sofá",
    "微暗的衣帽间门旁": "junto à porta do roupeiro em penumbra",
    "暖光梳妆台前": "à frente do toucador com luz quente",
    "全身镜前": "à frente do espelho de corpo inteiro",
    "昏暗的门框旁": "junto ao batente da porta na penumbra",
    "暖灯下的飘窗边": "junto à janela com luz quente",
    "柔和灯光下的玄关": "no vestíbulo com luz suave",
    "轻托下巴并邀请对方对视；对方随时可以移开视线": "erguer-lhe o queixo para o convidar a olhar-te, com liberdade para desviar os olhos",
    "把伴侣轻轻抵在墙面扶住腰胯": "encostá-lo devagar à parede, segurando-lhe a cintura",
    "不许用手只靠嘴唇与牙齿": "sem mãos, só com lábios e dentes",
    "单手、保持对视地": "com uma só mão e sem deixar de te olhar",
    "只靠灼热吐息与唇瓣": "só com bafo quente e lábios",
    "先用手背轻擦再换滚烫嘴唇": "primeiro com o dorso da mão e depois com lábios quentes",
    "极慢的指尖": "com as pontas dos dedos, muito devagar",
    "手背轻擦再换滚烫嘴唇": "primeiro com o dorso da mão e depois com lábios quentes",
    "用极慢的指尖": "com as pontas dos dedos, muito devagar",
    "握着伴侣自己的手去引导": "guiando a própria mão da tua parceira",
    "脊柱最深处": "o ponto mais baixo da coluna",
    "臀线与胯骨": "a linha do rabo e a anca",
    "胸口与肋骨线条": "o peito e a linha das costelas",
    "锁骨下方": "logo abaixo da clavícula",
    "大腿内侧": "o interior da coxa",
    "胯部弧线": "a curva da anca",
    "小腹敏感线": "a linha sensível do baixo ventre",
    "腰侧凹陷处": "a cava da cintura",
}

PT_T4_WAY = {
    "不许用手只靠嘴唇与牙齿": "sem usar as mãos, só com lábios e dentes",
    "单手、保持对视地": "com uma só mão e sem deixar de te olhar",
    "只靠灼热吐息与唇瓣": "só com bafo quente e lábios",
    "先用手背轻擦再换滚烫嘴唇": "primeiro com o dorso da mão e depois com lábios quentes",
    "用极慢的指尖": "com as pontas dos dedos, muito devagar",
    "握着伴侣自己的手去引导": "guiando a própria mão da tua parceira",
    "手背轻擦再换滚烫嘴唇": "primeiro com o dorso da mão e depois com lábios quentes",
    "极慢的指尖": "com as pontas dos dedos, muito devagar",
}

PT_T4_TEMPLATE = ("Nunca pensei em segredo {} {} e {} explorar {}.")

# ---------------------------------------------------------------------------
# Chinese parsing
# ---------------------------------------------------------------------------
RE_T1 = re.compile(r"我从未在(.+?)偷偷幻想过，想把你拉到(.+?)聊「(.+?)」。$")
RE_T2 = re.compile(r"我从未在(.+?)突然心动，忍不住想用「(.+?)」轻触你的(.+?)。$")
RE_T3 = re.compile(r"我从未在深夜脑补过关于「(.+?)」的画面，还想在(.+?)对你(.+?)。$")
RE_T4 = re.compile(r"我从未在(.+?)动过坏念头，想配合「(.+?)」并(?:先)?用(.*?)探索你的(.+?)。$")

TABLES = {
    "es": {
        1: (RE_T1, ES_T1, ES_T1_TEMPLATE),
        2: (RE_T2, ES_T2, ES_T2_TEMPLATE),
        3: (RE_T3, ES_T3, ES_T3_TEMPLATE),
        4: (RE_T4, ES_T4, ES_T4_TEMPLATE),
    },
    "pt": {
        1: (RE_T1, PT_T1, PT_T1_TEMPLATE),
        2: (RE_T2, PT_T2, PT_T2_TEMPLATE),
        3: (RE_T3, PT_T3, PT_T3_TEMPLATE),
        4: (RE_T4, PT_T4, PT_T4_TEMPLATE),
    },
}


def family_of(qid: str) -> int:
    return int(qid.split("_t")[-1].split("_")[0])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    zh_path = os.path.join(CONTENT, "zh", "party_duel.json")
    zh = json.loads(io.open(zh_path, encoding="utf-8").read())
    zh_text = {x["id"]: x["text"] for x in zh["nhie"]}

    changed = 0
    missing = []
    for lang, families in TABLES.items():
        path = os.path.join(CONTENT, lang, "party_duel.json")
        data = json.loads(io.open(path, encoding="utf-8").read())
        for item in data["nhie"]:
            qid = item["id"]
            if not qid.startswith("nhie_v21_"):
                continue
            fam = family_of(qid)
            if fam not in families:
                continue
            pattern, table, template = families[fam]
            src = zh_text.get(qid)
            if src is None:
                continue
            m = pattern.match(src)
            if not m:
                missing.append((lang, qid, src))
                continue
            groups = list(m.groups())
            if fam == 4:
                lang_way = ES_T4_WAY if lang == "es" else PT_T4_WAY
                if groups[2] not in lang_way:
                    missing.append((lang, qid, groups[2]))
                groups = [groups[0], groups[1], lang_way.get(groups[2], groups[2]), groups[3]]
            if fam == 2:
                lang_act = ES_T2_ACT if lang == "es" else PT_T2_ACT
                lang_part = ES_T2_PART if lang == "es" else PT_T2_PART
                for raw, tbl in ((groups[1], lang_act), (groups[2], lang_part)):
                    if raw not in tbl:
                        missing.append((lang, qid, raw))
                groups = [groups[0], lang_act.get(groups[1], groups[1]),
                          lang_part.get(groups[2], groups[2])]
            # t1 的模板顺序是 (corner, setting, topic)，源句顺序是
            # (setting, corner, topic)。
            if fam == 1:
                groups = [groups[1], groups[2], groups[0]]
            elif fam == 2:
                groups = [groups[0], groups[1], groups[2]]
            slots = []
            replaced = set()
            if fam == 2:
                replaced = {1, 2}
            elif fam == 4:
                replaced = {2}
            for gi, group in enumerate(groups):
                if gi in replaced:
                    slots.append(group)
                    continue
                if group in table:
                    value = table[group]
                elif group.strip() in table:
                    value = table[group.strip()]
                else:
                    # t2 的动作与部位槽在解析阶段已替换成目标语言文本，
                    # 这里只校验原始中文槽是否都被词表覆盖。
                    missing.append((lang, qid, group))
                    value = group
                slots.append(value)
            text = template.format(*slots)
            if text != item["text"]:
                item["text"] = text
                changed += 1
        if not args.dry:
            io.open(path, "w", encoding="utf-8").write(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    if missing:
        print(f"未覆盖槽位 {len(missing)} 处：")
        for lang, qid, group in missing[:40]:
            print(f"  {lang} {qid}: {group}")
    print(f"改写 {changed} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
