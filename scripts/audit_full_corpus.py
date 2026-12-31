#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读广谱体检：不依赖既有缺陷规则，扫描七语言 × 15 个内容文件。

目的：找出与历史「全局替换残句 / 抽象槽位错配 / 残句断句 / 视角错乱 / 重复词」
同类的、尚未被高精度质量门覆盖的可疑文本。输出按类别统计与样本，
供人工逐类复核，不修改任何文件。

用法：python audit_full_corpus.py [category] [--all]
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "content"
LANGS = ("en", "zh", "zh_tw", "ja", "ko", "es", "pt")

# 非用户可见文案字段（标识符、标签、图标、键名等）
NON_COPY_KEYS = {
    "id", "key", "icon", "tag", "tags", "source", "sourceId", "source_id",
    "emoji", "color", "theme", "type", "tier", "category", "level",
    "audio", "image", "asset", "version", "name",
}
# key 中含这些词也视作非文案
NON_COPY_HINT = re.compile(r"(?:^|/)(?:id|key|icon|tags?|emoji|color|asset|type|tier|level)$", re.I)


def iter_rows(node, path=""):
    """产出 (json_path, text)，跳过明显的非文案叶子。"""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from iter_rows(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from iter_rows(v, f"{path}[{i}]")
    elif isinstance(node, str):
        leaf = path.rsplit("/", 1)[-1].split("[")[0]
        if leaf in NON_COPY_KEYS or NON_COPY_HINT.search(path):
            return
        yield path, node


# ---------------------------------------------------------------------------
# 1. 占位符异常
# ---------------------------------------------------------------------------
PLACEHOLDER_ALLOW = {
    "couple_quiz.json": re.compile(r"\{p[12]\}"),
    "generator_templates.json": re.compile(
        r"\{[a-z_]{2,24}\}", re.I),
    "depth_pack.json": re.compile(r"\{(?:lead|partner)\}"),
    "roleplay_scenarios.json": re.compile(r"\{(?:lead|partner)\}"),
}


def check_placeholders(lang, fname, text):
    if re.search(r"\{[^{}]{0,20}\}", text):
        allow = PLACEHOLDER_ALLOW.get(fname)
        tokens = set(re.findall(r"\{[^{}]{0,20}\}", text))
        if not allow or not all(allow.fullmatch(t) for t in tokens):
            return "placeholder", text
    return None


# ---------------------------------------------------------------------------
# 2. 相邻重复词 / 重复短语
# ---------------------------------------------------------------------------
REPEAT_PATTERNS = {
    "en": re.compile(r"\b([a-z]{2,})(?:\s+\1){1,}\b", re.I),
    "zh": re.compile(r"([\u4e00-\u9fff]{2,5})\1"),
    "zh_tw": re.compile(r"([\u4e00-\u9fff]{2,5})\1"),
    "ja": re.compile(r"([\u3040-\u30ff\u4e00-\u9fff]{2,4})\1"),
    "ko": re.compile(r"([\uac00-\ud7a3]{2,3})\1"),
    "es": re.compile(r"\b([a-záéíóúñ]{2,})(?:\s+\1){1,}\b", re.I),
    "pt": re.compile(r"\b([a-záéíóúãõç]{2,})(?:\s+\1){1,}\b", re.I),
}
#  legitimate 叠词 / 拟态词
REPEAT_ALLOW = {
    "zh": r"渐渐|轻轻|慢慢|悄悄|缓缓|一点点|一点一点|一下一下|一遍一遍|一步一步|一声一声|一回一回|一幕一幕|一帧一帧|一件一件|一节一节|一寸一寸|一层一层|一句一句|一次次|一次一次|一颗一颗|一颗扣子一颗扣子|很长很长|聊着聊着|快说快说|好好|轻轻轻|手の手の",
    "zh_tw": r"漸漸|輕輕|慢慢|悄悄|緩緩|一點點|一點一點|一下一下|一遍一遍|一步一步|一聲一聲|一回一回|一幕一幕|一幀一幀|一件一件|一節一節|一寸一寸|一層一層|一句一句|一次次|一次一次|一顆一顆|一顆釦子一顆釦子|很長很長|快說快說|好好",
    "ja": r"ぶらぶら|ちょこちょこ|ドキドキ|モヤモヤ|ワイワイ|じわじわ|ぎりぎり|そっとそっと|ゆっくり|ぼんやり|うとうと|いちゃいちゃ|にやにや|ニヤニヤ|コツコツ|じっくり|すっと|ぴったり|どんどん|たまらず|きゅんきゅん|ぞくぞく|ばらばら|さらさら|つるつる|ぷるぷる|わくわく|どきどき|しんみり|べたべた|ぐいぐい|そろそろ|ちくちく|ひらひら|ふわふわ|つやつや|きらきら|とろとろ|ぐるぐる|のろのろ|ぱちぱち|ちいさな|手の手の|一言一言|ポンポン|スレスレ|とげとげ|もやもや|なかなか|ごくごく|いろいろ|いていて|ギリギリ|ゾクゾク",
    "ko": r"도란도란|단짠단짠|천천히|살살|서서|두근두근|설렐설렐|반짝반짝|포근포근|말랑말랑|촉촉촉촉|조용조용|살짝살짝|하하|호호|뿌듯뿌듯|으응|빨리빨리|아슬아슬|하나하나|빙글빙글|조마조마",
    "es": r"poquito|poquita|despacio|poquito a poquito|no no",
    "pt": r"devagar|pouquinho|pouquinha|não não",
}


def check_repeat(lang, fname, text):
    pat = REPEAT_PATTERNS.get(lang)
    if not pat:
        return None
    m = pat.search(text)
    if not m:
        return None
    allow = REPEAT_ALLOW.get(lang)
    if allow and re.fullmatch(allow, m.group(0)):
        return None
    return "repeat", text


# ---------------------------------------------------------------------------
# 3. 视角冲突（第二人称复数 + 第一人称，排除包容式「我们俩」）
# ---------------------------------------------------------------------------
POV_PLURAL = {
    "en": re.compile(r"\b(?:you both|you two|yourselves|the two of you)\b", re.I),
    "zh": re.compile(r"你们(?!俩|两人|两个)|你们俩|你们两人"),
    "zh_tw": re.compile(r"你們(?!倆|兩人|兩個)|你們倆|你們兩人"),
    "ja": re.compile(r"あなた達|あなたたち|君たち|お前たち"),
    "ko": re.compile(r"여러분|당신들|너희들"),
    "es": re.compile(r"\b(?:ustedes|vosotros)\b", re.I),
    "pt": re.compile(r"\b(?:vocês)\b", re.I),
}
FIRST_PERSON = {
    "en": re.compile(r"\b(?:I|me|my|we|us|our)\b", re.I),
    "zh": re.compile(r"我|我们|咱"),
    "zh_tw": re.compile(r"我|我們|咱"),
    "ja": re.compile(r"僕|私|俺|二人|お互い"),
    "ko": re.compile(r"내|나|우리|저"),
    "es": re.compile(r"\b(?:yo|me|mi|mis|nos|nosotros)\b", re.I),
    "pt": re.compile(r"\b(?:eu|me|meu|minha|nos|a gente)\b", re.I),
}


# 经逐条核验的合法用法：引用第三方发言、教程性泛指、「双方同意」安全提示
POV_ALLOW = {
    "en": r"^If you both agree beforehand,",
    "zh": r"如果朋友问|在你们都放松的时候|你们各自需要什么|也让这些好的举动在你们眼里",
    "zh_tw": r"如果朋友問我",
    "pt": r"O quanto vocês se sentem próximos",
    "es": r"",
    "ja": r"",
    "ko": r"",
}


def check_pov(lang, fname, text):
    p = POV_PLURAL.get(lang)
    if p and p.search(text) and FIRST_PERSON[lang].search(text):
        allow = POV_ALLOW.get(lang)
        if allow and re.search(allow, text):
            return None
        return "pov_clash", text
    return None


# ---------------------------------------------------------------------------
# 4. 跨语言字符泄漏
# ---------------------------------------------------------------------------
LEAK = {
    "zh_tw": re.compile(r"[这说国样时后动开关间无为对们个从给让轻温绵长净顺试声请别湿复现约会儿发听录场紧]"),
    "ja": re.compile(r"[\uac00-\ud7a3]|你|你们|의|를|해줘"),
    "ko": re.compile(r"[\u3040-\u30ff]|你们|的是|我们"),
    "es": re.compile(r"\b(?:você|vocês|não|seu|sua|seus|suas|olhar|beijo|mãos|você)\b", re.I),
    "pt": re.compile(r"\b(?:ustedes|vosotros|contigo|tus|beso|manos)\b", re.I),
}


def check_leak(lang, fname, text):
    pat = LEAK.get(lang)
    if pat and pat.search(text):
        return "cross_lang", text
    return None


# ---------------------------------------------------------------------------
# 5. 结构残句
# ---------------------------------------------------------------------------
def check_fragment(lang, fname, text):
    t = text.strip()
    if not t:
        return None
    if t[0] in "，。！？、；：,.;:!?":
        return "leading_punct", text
    if lang == "en" and re.match(r"^[a-z]", t) and not t.startswith(("i ", "i'", "i’")):
        # 仅检查显示文案（形如自然句，含空格和结尾标点）
        if " " in t and re.search(r"[.!?…]$", t):
            return "lower_start", text
    if re.search(r"[，,]\s*$|[。.!?！？]\s*[，,]", t):
        return "trailing_punct", text
    if lang in ("zh", "zh_tw") and re.search(r"[，、][。！？]", t):
        return "empty_clause", text
    return None


# ---------------------------------------------------------------------------
# 6. 抽象名词进入「被感受 / 被拥有」框架
# ---------------------------------------------------------------------------
ABSTRACT_STRICT = {
    "zh": "承诺 渴望 疑问 缝线 贴近 亲近 缠绵 安全感 意义 答案 理由 距离 边界 信任 默契 陪伴 时间 空间 想念 期待 节奏 瞬间 温柔 依偎 亲昵 情意 温存 缠绵".split(),
    "zh_tw": "承諾 渴望 疑問 縫線 貼近 親近 纏綿 安全感 意義 答案 理由 距離 邊界 信任 默契 陪伴 時間 空間 想念 期待 節奏 瞬間 溫柔 依偎 親暱 情意 溫存".split(),
    "en": "promise longing question seam closeness tenderness surrender intimacy safety meaning answer reason distance boundary trust chemistry time space silence memory".split(),
    "es": "promesa anhelo pregunta costura cercanía intimidad ternura entrega seguridad significado respuesta razón distancia límite confianza tiempo espacio silencio".split(),
    "pt": "promessa anseio pergunta costura proximidade intimidade ternura rendição segurança significado resposta razão distância limite confiança tempo espaço silêncio".split(),
}
# 只标「感受/触碰/留住/只要」等把抽象名词当成可触之物的动词框架
ABSTRACT_VERB = {
    "zh": r"(?:多感受一点|再靠近一点|只想著|只想着|只关于|只關於|留一点|留住)(?:我|你)?的\s*(?:{}|这|那)",
    "zh_tw": r"(?:多感受一點|再靠近一點|只想著|只關於|留一點|留住)(?:我|你)?的\s*(?:{}|這|那)",
    "en": r"\b(?:only think about|only about|closer to|feel a little more of|feel more of)\s+(?:my |your |the |a )?(?:{})",
    "es": r"\b(?:sentir un poco más de|sentir más de|acercarme un poco más a|solo sobre)\s+(?:mi |tu |el |la |un |una )?(?:{})",
    "pt": r"\b(?:sentir um pouco mais da|sentir um pouco mais do|aproximar-me um pouco mais da|só sobre)\s+(?:meu |minha |seu |sua |o |a |um |uma )?(?:{})",
}


def check_abstract(lang, fname, text):
    words = ABSTRACT_STRICT.get(lang)
    if not words:
        return None
    pat = ABSTRACT_VERB.get(lang)
    if not pat:
        return None
    pat = pat.format("|".join(words))
    if re.search(pat, text, re.I):
        return "abstract_touch", text
    return None


# ---------------------------------------------------------------------------
# 7. 条件/情态词注入到动词或名词之间
# ---------------------------------------------------------------------------
def injection_patterns(lang):
    return {
        "zh": [
            r"(?:把|让|给|跟|对|从|在|用|向|替|被|将|拿|以)[^，。！？；：]{0,14}(?:愿意的话就|如果愿意|可以的话就|想的话就)",
            r"(?:愿意的话就|如果愿意|可以的话就)[^，。！？；：]{0,8}(?:地|着|了|过)(?:[，。]|$)",
        ],
        "zh_tw": [
            r"(?:把|讓|給|跟|對|從|在|用|向|替|被|將|拿|以)[^，。！？；：]{0,14}(?:願意的話就|如果願意|可以的話就|想的話就)",
            r"(?:願意的話就|如果願意|可以的話就)[^，。！？；：]{0,8}(?:地|著|了|過)(?:[，。]|$)",
        ],
        "en": [
            r"\b(?:if you want|if you feel like|if you would like)\s+(?:to\s+)?(?:the|your|my|a|an|this|that)\b",
        ],
        "es": [
            r"\b(?:si quieres|si te apetece)\s+(?:el|la|los|las|tu|tus|mi|mis|un|una)\b",
            r"si quieres\s+'",
        ],
        "pt": [
            r"\b(?:se quiser|se você quiser)\s+(?:o|a|os|as|seu|sua|meu|minha|um|uma)\b",
            r"\b(?:um|uma|o|a|seu|sua|meu|minha)\s+se quiser\b",
            r"cada se quiser\b|ou se quiser\b(?!,)|\bse quiser (?:Pontas|meu|parece)",
        ],
        "ja": [
            r"よかったら(?:を|に|で|が|は|の)",
            r"(?:を|に|で|が|は)よかったら",
            r"ながらしながら|ながらを保って|を熱い吐息を|を温かい吐息を|させさせ|手を手を|してして|するする|したした|熱い熱い|重ねてて|吐息・息・|焦らしながら、[^。]{0,40}を熱い吐息を",
        ],
        "ko": [
            r"원한다면(?:을|를|이|가|은|는|에|에서)",
            r"(?:을|를|이|가|은|는)원한다면",
        ],
    }.get(lang, [])


INJECTION_ALLOW = {
    "zh": r"对方愿意的话就锁定眼神|对方愿意的话就只尝试双方都愿意",
    "zh_tw": r"對方願意的話就鎖定眼神|對方願意的話就只嘗試雙方都願意",
}


def check_injection(lang, fname, text):
    allow = INJECTION_ALLOW.get(lang)
    if allow and re.search(allow, text):
        return None
    for p in injection_patterns(lang):
        if re.search(p, text, re.I):
            return "injection", text
    return None


# ---------------------------------------------------------------------------
# 8. 同形近词连用（如 亲吻轻吻 / face-to-face face）
# ---------------------------------------------------------------------------
NEAR_DUP = {
    "zh": re.compile(r"亲吻轻吻|轻吻亲吻|轻吻吻|温柔的吻吻|慢慢慢|轻轻轻|吻吻|抚摸摸|贴贴近|靠近近|用滚烫吐息与用|与用唇舌与指尖"),
    "zh_tw": re.compile(r"親吻輕吻|輕吻親吻|輕吻吻|溫柔的吻吻|慢慢慢|輕輕輕|吻吻|撫摸摸|貼貼近|靠近近|用滾燙吐息與用|與用唇舌與指尖"),
    "en": re.compile(r"\b(?:face[- ]to[- ]face face|playful playful|Upper Upper|in in|the the|a a|to to|of of|with with|and and|your your|my my)\b", re.I),
    "es": re.compile(r"\b(?:de de|el el|la la|tu tu|mi mi|que que|en en|con con|por por)\b", re.I),
    "pt": re.compile(r"\b(?:de de|o o|a a|seu seu|meu meu|que que|em em|com com|por por)\b", re.I),
}


def check_near_dup(lang, fname, text):
    pat = NEAR_DUP.get(lang)
    if pat and pat.search(text):
        return "near_dup", text
    return None


CHECKS = [
    check_placeholders, check_repeat, check_pov, check_leak,
    check_fragment, check_abstract, check_injection, check_near_dup,
]


def main() -> int:
    args = sys.argv[1:]
    show_all = "--all" in args
    only = next((a for a in args if not a.startswith("--")), None)
    files = sorted(f.name for f in (ROOT / "en").glob("*.json"))
    stats = collections.defaultdict(lambda: collections.Counter())
    samples = collections.defaultdict(lambda: collections.defaultdict(list))

    for lang in LANGS:
        for fname in files:
            path = ROOT / lang / fname
            if not path.is_file():
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            for jpath, text in iter_rows(data):
                for fn in CHECKS:
                    r = fn(lang, fname, text)
                    if r:
                        cat, _ = r
                        if only and cat != only:
                            continue
                        stats[cat][(lang, fname)] += 1
                        if show_all or len(samples[cat][lang]) < 30:
                            samples[cat][lang].append((fname, jpath, text))
                        break

    grand = 0
    for cat in sorted(stats):
        total = sum(stats[cat].values())
        grand += total
        print(f"\n===== {cat}: {total} =====")
        for (lang, fname), n in stats[cat].most_common(40):
            print(f"  {n:4d}  {lang}/{fname}")
        for lang in LANGS:
            if not samples[cat][lang]:
                continue
            print(f"  --- samples {lang} ---")
            for fname, jpath, text in samples[cat][lang]:
                print(f"    [{fname} {jpath}] {text[:170]}")
    print(f"\nGRAND TOTAL: {grand}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
