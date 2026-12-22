#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""定点修复 decks.json 中"句子通顺但场景不成立"的语义缺陷题。

只改 text，不动 id/tier/tags/duration，保证跨语言 ID 对齐与数量不变。
两类缺陷：
  A. 抽象框架套具体名词（漏过 semantic_gate 的模板）
     A1 "是什么让此刻只属于我们"  —— 主语是手腕/纽扣等具体物，无法"让此刻私密"
     A2 "需要我的X慢下来"        —— 手腕/纽扣等无法"慢下来"
     修法：把 {X} 从"抽象属性的拥有者/能减速的东西"改写成"近距离靠近的对象"，
     保留槽位值（保题量），8 语言对齐。
  B. 空间/姿势矛盾（v21 静态牌，对面却触后背、发际线跨到胯骨）
     修法：把"全程对视/面对面"与"后背/发际线/脊柱"的冲突约束改成不矛盾的说法，
     或把背部路线换成正面可达路线。

写入前对每语言 decks.json 做 .bak_semfix_<时间戳> 备份。
"""
import json
import os
import re
import shutil
import sys
from datetime import datetime

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, "app", "src", "main", "assets", "content")
LANGS = ["en", "zh", "zh_tw", "ja", "ko", "es", "pt"]
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

# ---------------------------------------------------------------------------
# A 类：抽象框架套具体名词。每条含 (匹配模板, 提取槽位的捕获组正则, 改写模板)。
# 改写模板用 \1 回填槽位值。只匹配整句，避免误伤。
# ---------------------------------------------------------------------------
A_FIXES = {
    "en": [
        # A1: What about your {X} makes this feel private?
        (re.compile(r"^What about your (.+) makes this feel private\?$"),
         r"With your \1 so close to me, does this moment start to feel like it is only ours?"),
        # A2: Do you trust me to notice when you need {X} to slow down?
        (re.compile(r"^Do you trust me to notice when you need (.+) to slow down\?$"),
         r"If I slow down the way I move closer to your \1, would you feel me keeping pace with you?"),
    ],
    "zh": [
        (re.compile(r"^你的(.+)，是什么让此刻只属于我们？$"),
         r"当你的\1离我这么近，你会不会也觉得此刻只属于我们？"),
        (re.compile(r"^你信我能察觉到你需要我的(.+)慢下来吗？$"),
         r"如果我放慢靠近你\1的节奏，你会不会更容易放松下来？"),
    ],
    "zh_tw": [
        (re.compile(r"^你的(.+)，是什麼讓此刻只屬於我們？$"),
         r"當你的\1離我這麼近，你會不會也覺得此刻只屬於我們？"),
        (re.compile(r"^你信我能察覺到你需要我的(.+)慢下來嗎？$"),
         r"如果我放慢靠近你\1的節奏，你會不會更容易放鬆下來？"),
    ],
    "ja": [
        (re.compile(r"^あなたの(.+)のどこが、この時間を二人だけのものにする？$"),
         r"あなたの\1がこんなに近くにあると、この時間も二人だけのものに感じられる？"),
        (re.compile(r"^あなたが(.+)をゆっくりしてほしいとき、僕に伝わると思う？$"),
         r"あなたの\1に近づくペースを僕がゆっくり落としたら、伝わると思う？"),
    ],
    "ko": [
        # 注意：re.sub 替换串里 '?' 无需转义（写 '\?' 会留下反斜杠）。
        # 主格助词用函数动态生成：元音结尾 +가，辅音结尾 +이。
        (re.compile(r"^네 (.+)의 어떤 점이 이 순간을 우리만의 것으로 만들어\?$"),
         lambda m: f"네 {m.group(1)}{_ko_subj(m.group(1))} 이렇게 가까이 있으면, 이 순간도 우리만의 것으로 느껴질까?"),
        # 宾格助词随词尾变化：을/를 都要接受
        (re.compile(r"^네 (.+?)(?:을|를) 천천히 해줬으면 하는 걸 내가 알아챌 수 있다고 믿어\?$"),
         r"내가 네 \1에 다가가는 속도를 천천히 늦추면, 그걸 느낄 수 있을까?"),
    ],
    "es": [
        (re.compile(r"^¿Qué de tu (.+) hace que esto sea solo nuestro\?$"),
         r"Con tu \1 tan cerca, ¿sientes que este momento empieza a ser solo nuestro?"),
        (re.compile(r"^¿Confías en que notaré cuando necesites tu (.+) más despacio\?$"),
         r"Si me acerco a tu \1 más despacio, ¿notarás que voy a tu ritmo?"),
    ],
    "fr": [
        # 冠词有 ton/ta/tes 变体，另有 "de main" 插入与缩合错误 "dans ta/dans ton"
        (re.compile(r"^Qu'est-ce dans (?:ton|ta|tes) (.+?) (?:de main )?rend ce moment rien qu'à nous \?$"),
         r"Quand ton \1 est si proche de moi, ce moment ne devient-il que le nôtre ?"),
        (re.compile(r"^As-tu confiance que je capterai quand tu voudras (?:ton|ta|tes) (.+?) plus doucement \?$"),
         r"Si je ralentis le rythme en m'approchant de ton \1, le sentiras-tu ?"),
    ],
    "pt": [
        # 原文有缩合错误 "no sua/no seu/no suas" —— 一并纠正为 "no seu"
        (re.compile(r"^O que no (?:seu|sua|seas|suas) (.+) faz este momento ser só nosso\?$"),
         r"Com o seu \1 tão perto, será que este momento passa a ser só nosso?"),
        (re.compile(r"^Você confia que eu vou perceber quando precisar do (?:seu|sua|suas) (.+) mais devagar\?$"),
         r"Se eu aproximar do seu \1 mais devagar, você vai sentir que estou no seu ritmo?"),
    ],
}

# ---------------------------------------------------------------------------
# B 类：空间/姿势矛盾（面对面/全程对视 却触碰后背、发际线跨到胯骨）。
# v21 静态牌无生成脚本，且机翻质量差。策略：对中文审计确证的固定 ID 集合，
# 在 8 语言用"旧短语 → 新短语"词典替换，将强制对视/面对面约束改为贴身依偎，
# 使"从后颈往下 explor e"的动作在物理上可达（背对你或从侧面），不再矛盾。
# 关键：只用固定 ID 集合驱动，避免各语言关键词表不一致导致 ID 不对齐。
# ---------------------------------------------------------------------------
B_IDS = {
    "pl_v2_07", "sp_v21_t2d_004", "sp_v21_t2d_028",
    "ad_v21_t3d_004", "ad_v21_t3d_016", "ad_v21_t3d_028",
    "ad_v21_t3d_046", "ad_v21_t3d_052", "ad_v21_t3d_076",
    "ad_v21_t4d_003", "ad_v21_t4d_027", "ad_v21_t4d_043",
    "ad_v21_t4d_051", "ad_v21_t4d_059", "ad_v21_t4d_075",
    "ad_v21_t4t_019", "dm_v21_t3_010", "dm_v21_t4_013",
    "dm_v21_t4_021", "dm_v21_t4_029",
}

# 每语言一组 (旧短语, 新短语)；对 B_IDS 里的题逐条替换（可能命中多条）。
B_PHRASE = {
    "en": [
        ("let the eye contact stay as long as it feels good", "stay close and follow each other's pace"),
        ("keeping eye contact the whole time", "staying close and unhurried"),
        ("without breaking eye contact", "staying close and unhurried"),
        ("sitting close, face to face", "sitting close, nestled together"),
        ("face to face", "close together"),
        ("Hold their chin gently tilted up so they can only watch;", "Let them lean into you; "),
    ],
    "zh": [
        ("全程绝不移开对视的目光", "贴身依偎、跟着彼此的节奏"),
        ("面对面靠近坐着面对面贴紧的姿势", "贴身相依的姿势"),
        ("面对面贴近的姿势", "贴身相依的姿势"),
        ("膝盖相抵面对面跪坐", "并肩相依而坐"),
        ("轻托下巴并邀请对方对视；对方随时可以移开视线", "让对方靠在你怀里；随时可以示意暂停"),
        ("面对面", "贴近相依"),
    ],
    "zh_tw": [
        ("全程絕不移開對視的目光", "貼身依偎、跟著彼此的節奏"),
        ("面對面靠近坐著面對面貼緊的姿勢", "貼身相依的姿勢"),
        ("面對面貼近的姿勢", "貼身相依的姿勢"),
        ("膝蓋相抵面對面跪坐", "並肩相依而坐"),
        ("輕託下巴並邀請對方對視；對方隨時可以移開視線", "讓對方靠在你懷裡；隨時可以示意暫停"),
        ("面對面", "貼近相依"),
    ],
    "ja": [
        ("1秒たりとも視線を外さない", "寄り添って二人のペースで進む"),
        ("向かい合わせで膝に向かい合わせで寄り添う体勢", "寄り添い合う体勢"),
        ("ベッドの上で膝を合わせて向き合う体勢", "並んで寄り添う体勢"),
        ("顎をそっと持ち上げて視線を逃がさず", "相手に身を預けてもらう"),
        ("向かい合わせ", "寄り添い"),
    ],
    "ko": [
        ("단 1초도 시선을 피하지 않기", "서로 가까이에서 속도를 맞추기"),
        ("마주 보고 가까이 앉기", "서로 꼭 붙어 앉기"),
        ("시선을 고정한 채", "서로에게 기대어"),
        ("턱을 부드럽게 들어 올려", "상대가 당신에게 기대도록"),
        ("마주", "가까이"),
    ],
    "es": [
        ("no rompas el contacto visual ni un segundo", "mantente cerca y sigue el ritmo del otro"),
        ("sin romper el contacto visual", "sin prisa y muy cerca"),
        ("sentada sentados muy cerca, cara a cara en tu regazo", "sentados muy cerca, abrazados"),
        ("Alza su mentón suavemente para que solo te mire;", "Deja que se recline en ti; "),
        ("cara a cara", "muy cerca"),
    ],
    "fr": [
        ("ne romps jamais le regard une seule seconde", "reste près de l'autre et va à son rythme"),
        ("assis(e) tout près, face à face avec toi", "assis tout près, enlacés"),
        # relève 有大小写两种写法；仅替换"托下巴让对方看着你 + 触碰脊柱"的题，
        # 纯对话题(ad_v21_t4t_*)里的同一短语是合理的，脚本按 B_IDS 限定范围，
        # 此处仍保留小写/大写两种形式以覆盖实际文本。
        ("relève doucement son menton pour capter tout son regard", "laisse-le se blottir contre toi"),
        ("Relève doucement son menton pour capter tout son regard", "Laisse-le se blottir contre toi"),
        ("face à face", "très près"),
    ],
    "pt": [
        ("não quebre o contato visual nem por um segundo", "fique perto e siga o ritmo um do outro"),
        ("sentado(a) no seu colo de frente", "sentados bem perto, abraçados"),
        ("erga o queixo dele de leve para que só olhe para você;", "deixe que ele se encoste em você; "),
        ("de frente", "bem perto"),
    ],
}


def _ko_hangul_has_jong(ch):
    code = ord(ch) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


def _ko_subj(word):
    """韩语主格助词：元音结尾用 가，辅音结尾用 이。"""
    return "이" if _ko_hangul_has_jong(word[-1]) else "가"


def fix_a(text, lang):
    """尝试 A 类改写，返回 (新文本, 类别标记或 None)。"""
    for idx, (pat, repl) in enumerate(A_FIXES.get(lang, [])):
        if pat.match(text):
            new = pat.sub(repl, text)
            return new, ("A1" if idx == 0 else "A2") if new != text else None
    return text, None


def fix_b(text, lang):
    """B 类：对固定 ID 集合的题做短语替换，返回新文本。"""
    new = text
    for old, rep in B_PHRASE.get(lang, []):
        if old in new:
            new = new.replace(old, rep)
    return new


def main():
    dry = "--dry" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    langs = only or LANGS
    report = {lang: {"A1": 0, "A2": 0, "B": 0, "miss": []} for lang in langs}

    for lang in langs:
        path = os.path.join(BASE, lang, "decks.json")
        with open(path, encoding="utf-8") as f:
            root = json.load(f)
        changed = 0
        for deck in root["decks"]:
            for card in deck["cards"]:
                text = card["text"]
                new, kind = fix_a(text, lang)
                if kind:
                    report[lang][kind] += 1
                    card["text"] = new
                    changed += 1
                    continue
                if card["id"] in B_IDS:
                    new = fix_b(text, lang)
                    if new != text:
                        report[lang]["B"] += 1
                        card["text"] = new
                        changed += 1
                    else:
                        report[lang]["miss"].append(card["id"])
        if changed and not dry:
            bak = path + ".bak_semfix_" + STAMP
            shutil.copy2(path, bak)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(root, f, ensure_ascii=False, indent=2)
                f.write("\n")
            print(f"{lang}: 改写 {changed} 条，备份 {os.path.basename(bak)}")
        else:
            print(f"{lang}: 改写 {changed} 条" + ("（dry-run 未写入）" if dry else ""))

    print("--- report ---")
    for lang in langs:
        r = report[lang]
        print(f"  {lang}: A1={r['A1']} A2={r['A2']} B={r['B']}")


if __name__ == "__main__":
    main()
