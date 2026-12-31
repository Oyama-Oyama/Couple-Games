# -*- coding: utf-8 -*-
"""Named-slot generator for the v3 deck family.

Structure
---------
``BANKS[lang][bankName]`` holds the slot values. ``ROTATION[lang]`` is a list
of families shaped as::

    [type, tier, tags, durationSec, bankName, [template, template, template]]

Every template carries exactly one ``{X}`` placeholder that is filled from the
family's bank. The same idea is expressed in more than one sentence shape so a
concept never repeats as a single fixed phrasing. All copy is written in the
target language; no machine translation is performed at build time.
"""

BANKS = {}
ROTATION = {}

# [type, tier, tags, durationSec, bankName, [template, template, template]]
# Every template contains exactly one {X}.

# ---------------------------------------------------------------- English --
BANKS["en"] = {
    "body_you": ["neck", "wrist", "shoulder", "jaw", "collarbone", "ear", "cheek", "temple", "hand"],
    "body_me": ["hands", "mouth", "chest", "arms", "neck", "shoulders", "fingers", "lips", "waist"],
    "touch": ["a slow kiss", "a lingering touch", "a gentle bite", "a trailing fingertip",
              "a warm embrace", "a soft whisper", "a held gaze", "a brush of lips", "a steady hand"],
    "feeling": ["shiver", "blush", "sigh", "rush of heat", "catch in your breath",
                "quickened pulse", "wave of wanting", "hush", "tremble"],
    "moment": ["alone", "this close", "in the dark", "skin to skin", "tangled together",
               "quiet", "undressed", "whispering", "still"],
    "whisper": ["say your name", "kiss your ear", "breathe against your skin", "trace your jaw",
                "hold your hand", "brush your hair", "call you mine", "tell you to stay", "ask permission"],
    "signal": ["look at me", "hold your breath", "lean in", "part your lips", "tense",
               "melt", "reach for me", "go still", "say my name"],
    "word": ["secret", "wish", "confession", "fantasy", "promise", "fear", "desire", "memory", "truth"],
    "pace": ["slowly", "without a word", "in the dark", "with your eyes closed", "bit by bit",
             "until you say stop", "while I watch", "like you mean it", "without hurry"],
    "crave": ["your hands", "your mouth", "your low voice", "your eyes", "your warm skin",
              "your breath", "your touch", "your steady gaze", "your lips"],
    "clothing": ["button", "collar", "zipper", "belt", "cuff", "ribbon", "lace", "strap", "tie"],
    "promise": ["tonight", "tomorrow", "always", "our next kiss", "this moment",
                "every time", "when we're alone", "from now on", "just for you"],
}

ROTATION["en"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "Tell me which part of you wants my mouth on your {X} first.",
        "If I had to choose one place to kiss, would it be your {X}?",
        "What happens to you when my lips reach your {X}?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "What is it about {X} that makes you want me closer?",
        "Be honest — do you think about {X} when we're apart?",
        "Which of these do you want more of tonight: {X}?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "When I get close, which of these do you feel first: a {X}?",
        "What's the {X} you get but never tell me about?",
        "Does a {X} ever give you away?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "What do you want me to do when we're {X}?",
        "Tell me the one thing you'd change if we were {X}.",
        "When we're {X}, what do you want me to notice?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "Which {X} do you keep from me, even here?",
        "If you had to whisper one {X} right now, what would it be?",
        "What's the {X} you've never said out loud to anyone?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "When I {X}, what do you want me to do next?",
        "Tell me how you feel when I {X}.",
        "Does it change anything when I {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "When you {X}, what are you hoping I'll do?",
        "Which of these do you do without realising — you {X}?",
        "Do you know you {X} when you want me?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "Which of my {X} do you keep looking at?",
        "If you could touch one part of me, would it be my {X}?",
        "What do you imagine doing with my {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "If I gave you {X}, which would you choose first?",
        "Tell me which of these you want from me: {X}.",
        "What would it mean to you if I gave you {X}?"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "Would you want me to take you {X}?",
        "What if I did it {X} — would you stop me?",
        "Tell me: is {X} how you want tonight to go?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "How close are you to a {X} right now?",
        "What would bring out that {X} in you?",
        "Is there a {X} you're trying to hide from me?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "What's the one {X} you'd say if I promised not to stop?",
        "Which {X} would make you give in?",
        "Tell me a {X} you'd only say in the dark."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "When we're {X}, do you want me to lead or follow?",
        "What's the boldest thing you'd do if we were {X}?",
        "When we're {X}, where do your hands want to go?"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "Kiss my {X} and hold it there until I tell you to stop.",
        "Trace my {X} with your fingertips and describe it.",
        "Press your lips to my {X} without a sound."]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X} — close enough that I can feel it.",
        "Now {X}, and don't look away.",
        "{X}, then tell me what you felt."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "Show me you want me: {X}, slowly.",
        "Without speaking, {X} and hold it.",
        "{X}, then wait for my reaction."]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "Undo the {X} — slowly, while you look at me.",
        "Touch the {X} and tell me what you're thinking.",
        "Take your time with the {X}. I'll wait."]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "Do it {X}. I want to see the difference.",
        "This time, do it {X} — and tell me how it feels.",
        "Even though you want to rush, do it {X}."]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "Put your hand on my {X} and keep it there.",
        "Kiss my {X}, then look up at me.",
        "Hold my {X} and tell me not to move."]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "Let me see a {X} — don't hide it.",
        "Show me the {X} you felt a moment ago.",
        "Give me a {X} and say my name with it."]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "Choose {X} and give it to me now.",
        "I'll give you {X} — you tell me when.",
        "Show me how {X} feels when it comes from you."]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "Tell me out loud: what you want is {X}.",
        "Say it: what you want most is {X}.",
        "Convince me you deserve {X} tonight."]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "Let my mouth find your {X}. I'll follow wherever you lead.",
        "Bare your {X} to me and relax into it.",
        "Offer me your {X} — and we'll take it from here together."]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X} — and mean every word.",
        "{X}, while your hands do the talking.",
        "{X}. Then show me you weren't joking."]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "Say a {X} and I'll believe it.",
        "Whisper a {X} only I can hear.",
        "Give me a {X} as permission."]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "Agree on a {X} we can both use to slow down.",
        "Which {X} means the same thing to both of us?",
        "If we chose a {X} tonight, what would it be?"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "Promise me {X}, and I'll promise you the same.",
        "Is {X} something you can honestly promise?",
        "Say {X} out loud, so it's real."]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "When we're {X}, what do we owe each other?",
        "Name one thing we never say when we're {X}.",
        "If we were {X} forever, what would change?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "Which of these do you want us to share: {X}?",
        "Tell me which of these feels most like us: {X}.",
        "If we could keep just one thing for ourselves, would it be {X}?"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "When you {X}, what do you want me to know?",
        "Do {X} again, and tell me what it means.",
        "Which of these tells me you want me: you {X}?"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "Can we agree to {X} tonight?",
        "Which feels more like us: {X}?",
        "If we tried {X}, would you tell me to stop?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "What do you want me to do when you feel a {X}?",
        "If I saw a {X}, would you let me help?",
        "Which {X} do you want us to share?"]],
]

# ------------------------------------------------------- Simplified Chinese --
BANKS["zh"] = {
    "body_you": ["脖颈", "手腕", "肩膀", "下颌", "锁骨", "耳垂", "脸颊", "太阳穴", "手背"],
    "body_me": ["手", "唇", "胸口", "手臂", "脖颈", "肩头", "指尖", "腰", "后背"],
    "touch": ["一个慢吻", "一次流连的触碰", "一口轻咬", "指尖划过", "一个温暖的拥抱",
              "一句耳语", "一次凝望", "唇瓣轻擦", "一只稳住我的手"],
    "feeling": ["战栗", "脸红", "叹息", "燥热", "屏息", "心跳加速", "渴望", "轻颤", "发抖"],
    "moment": ["独处", "贴得这么近", "在黑暗里", "肌肤相贴", "缠在一起",
               "安静下来", "褪去外衣", "低声说话", "一动不动"],
    "whisper": ["念你的名字", "吻你的耳朵", "对着你的皮肤呼吸", "描你的下颌线",
                "握住你的手", "拨开你的头发", "叫你属于我", "让你别走", "征求你的许可"],
    "signal": ["看着我", "屏住呼吸", "靠过来", "微微张开嘴唇", "身体绷紧",
               "整个人软下来", "伸手够我", "忽然僵住", "念我的名字"],
    "word": ["秘密", "心愿", "坦白", "幻想", "承诺", "顾虑", "欲望", "回忆", "真心话"],
    "pace": ["慢慢地", "一句话也不说", "在黑暗中", "闭着眼睛", "一点一点地",
             "直到你说停", "在我注视下", "认真地", "不慌不忙地"],
    "crave": ["你的手掌", "你的嘴唇", "你低哑的嗓音", "你望着我的眼神", "你温热的皮肤",
              "你的呼吸", "你的触碰", "你的体温", "你的唇"],
    "clothing": ["扣子", "衣领", "拉链", "腰带", "袖口", "系带", "蕾丝", "肩带", "领结"],
    "promise": ["今晚", "明天", "每时每刻", "下一次接吻", "此刻",
                "每一次", "只有我们时", "从今以后", "只为你"],
}

ROTATION["zh"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "告诉我，你最想我先吻哪里，是{X}吗？",
        "如果只能停留在一个地方，你会选你的{X}吗？",
        "当我的唇碰到你的{X}，你会有什么反应？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "{X}，是哪一点让你更想要我？",
        "说实话，分开的时候你会想起{X}吗？",
        "今晚你最想多要一点的，是{X}吗？"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "我靠近时，你最先有哪种反应：{X}？",
        "当{X}出现时，你会告诉我吗？",
        "你会因为{X}而露出破绽吗？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "当我们{X}时，你希望我怎么做？",
        "如果我们{X}，你最想改变哪一件事？",
        "我们{X}的时候，你希望我注意到什么？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "哪一个{X}，是你连在这里也不肯说的？",
        "如果现在必须低声说一个{X}，会是什么？",
        "有什么{X}是你从没对任何人说出口的？"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "当我{X}时，你希望我接下来做什么？",
        "我{X}的时候，你心里是什么感觉？",
        "我{X}时，你的想法会不一样吗？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "当你{X}时，你希望我做什么？",
        "你会不自觉地{X}吗？",
        "你想要我的时候，你会{X}，你知道吗？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "我的{X}，是你一直盯着看的？",
        "如果只能碰我一个地方，会是{X}吗？",
        "你想对我的{X}做什么？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "如果我给你{X}，你会先选哪一个？",
        "这些里面你想要哪个：{X}？",
        "如果我给你{X}，那对你意味着什么？"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "你希望我{X}地带你走吗？",
        "如果我{X}，你会叫我停下吗？",
        "告诉我：{X}，是今晚你想要的方式吗？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "此刻你离{X}有多近？",
        "什么会把你心里那份{X}勾出来？",
        "有没有一种{X}，是你想藏起来的？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "如果我答应不停下，你会说哪个{X}？",
        "哪个{X}会让你卸下防备？",
        "说一个你只在黑暗里才肯讲的{X}。"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "我们{X}时，你想让我带路还是跟随？",
        "如果我们{X}，你最大胆会做什么？",
        "我们{X}时，你的手想去哪里？"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "吻我的{X}，保持住，直到我叫你停。",
        "用指尖描我的{X}，并描述你的感觉。",
        "不出声地把唇压在我的{X}上。"]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X}——近到我能感觉到。",
        "现在{X}，别移开目光。",
        "{X}，然后告诉我你的感受。"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "让我看到你想要我：{X}，慢一点。",
        "不用说话，{X}并保持住。",
        "{X}，然后等我的反应。"]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "把{X}解开——慢慢来，看着我。",
        "碰一下{X}，告诉我你在想什么。",
        "慢慢来弄{X}。我等着。"]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "{X}，别急着加快，我想看看差别。",
        "这一次{X}，然后告诉我感觉怎么变。",
        "{X}，就算你想快点，也别抢拍。"]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "把手放在我的{X}上，别移开。",
        "吻我的{X}，然后抬头看我。",
        "握住我的{X}，叫我别动。"]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "让我看到{X}，别藏起来。",
        "把刚才那阵{X}表现出来。",
        "给我一个{X}，同时念我的名字。"]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "选{X}，现在就给我。",
        "我给你{X}——什么时候，由你说。",
        "让我看看{X}落在你身上是什么样。"]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "说出来：{X}——这是你想要的吗？",
        "说清楚：{X}——你最想要哪一个？",
        "说服我，今晚你值得得到{X}。"]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "让我的唇找到你的{X}，别引导我。",
        "把你的{X}露给我，别动。",
        "把你的{X}交给我——节奏由我们一起定。"]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X}——每一个字都要当真。",
        "{X}，让你的手替你说话。",
        "{X}。然后让我知道你不是在开玩笑。"]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "说一个{X}，我会当真。",
        "只让我一个人听见，说个{X}。",
        "用一个{X}当作许可。"]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "约定一个我们都能用来放慢的{X}。",
        "哪个{X}对我们两个意思一样？",
        "如果今晚要定一个{X}，会是什么？"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "答应我{X}，我也答应你同样的事。",
        "{X}是你真的能承诺的吗？",
        "把{X}说出口，让它成真。"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "我们{X}时，彼此该给对方什么？",
        "说一件我们{X}时从不说的事。",
        "如果我们永远{X}，会有什么改变？"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "这些里你想让我们共享哪个：{X}？",
        "告诉我，{X}是不是最像我们。",
        "如果只能留住一种，会是{X}吗？"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "当你{X}时，你想让我知道什么？",
        "再做一次{X}，然后告诉我它的意思。",
        "哪一种{X}在告诉你我想要你？"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "今晚我们能说好{X}吗？",
        "哪种更像我们：{X}？",
        "如果我们试{X}，你会叫我停下吗？"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "当你有{X}的感觉时，希望我怎么做？",
        "如果我看见{X}，你会让我帮忙吗？",
        "哪一種{X}是你想讓我們共享的？"]],
]

# ----------------------------------------------------- Traditional Chinese --
BANKS["zh_tw"] = {
    "body_you": ["脖頸", "手腕", "肩膀", "下顎", "鎖骨", "耳垂", "臉頰", "太陽穴", "手背"],
    "body_me": ["手", "唇", "胸口", "手臂", "脖頸", "肩頭", "指尖", "腰", "後背"],
    "touch": ["一個慢吻", "一次流連的觸碰", "一口輕咬", "指尖劃過", "一個溫暖的擁抱",
              "一句耳語", "一次凝望", "唇瓣輕擦", "一隻穩住我的手"],
    "feeling": ["戰慄", "臉紅", "嘆息", "燥熱", "屏息", "心跳加速", "渴望", "輕顫", "發抖"],
    "moment": ["獨處", "貼得這麼近", "在黑暗裡", "肌膚相貼", "纏在一起",
               "安靜下來", "褪去外衣", "低聲說話", "一動不動"],
    "whisper": ["念你的名字", "吻你的耳朵", "對著你的皮膚呼吸", "描你的下顎線",
                "握住你的手", "撥開你的頭髮", "叫你屬於我", "讓你別走", "徵求你的許可"],
    "signal": ["看著我", "屏住呼吸", "靠過來", "微微張開嘴唇", "身體繃緊",
               "整個人軟下來", "伸手夠我", "忽然僵住", "念我的名字"],
    "word": ["秘密", "心願", "坦白", "幻想", "承諾", "顧慮", "欲望", "回憶", "真心話"],
    "pace": ["慢慢地", "一句話也不說", "在黑暗中", "閉著眼睛", "一點一點地",
             "直到你說停", "在我注視下", "認真地", "不慌不忙地"],
    "crave": ["你的手掌", "你的嘴唇", "你低啞的嗓音", "你望著我的眼神", "你溫熱的皮膚",
              "你的呼吸", "你的觸碰", "你的體溫", "你的唇"],
    "clothing": ["扣子", "衣領", "拉鍊", "腰帶", "袖口", "繫帶", "蕾絲", "肩帶", "領結"],
    "promise": ["今晚", "明天", "每時每刻", "下一次接吻", "此刻",
                "每一次", "只有我們時", "從今以後", "只為你"],
}

ROTATION["zh_tw"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "告訴我，你最想我先吻哪裡，是{X}嗎？",
        "如果只能停留在一個地方，你會選你的{X}嗎？",
        "當我的唇碰到你的{X}，你會有什麼反應？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "{X}，是哪一點讓你更想要我？",
        "老實說，分開的時候你會想起{X}嗎？",
        "今晚你最想多要一點的，是{X}嗎？"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "我靠近時，你最先有哪種反應：{X}？",
        "當{X}出現時，你會告訴我嗎？",
        "你會因為{X}而露出破綻嗎？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "當我們{X}時，你希望我怎麼做？",
        "如果我們{X}，你最想改變哪一件事？",
        "我們{X}的時候，你希望我注意到什麼？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "哪一個{X}，是你連在這裡也不肯說的？",
        "如果現在必須低聲說一個{X}，會是什麼？",
        "有什麼{X}是你從沒對任何人說出口的？"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "當我{X}時，你希望我接下來做什麼？",
        "我{X}的時候，你心裡是什麼感覺？",
        "我{X}時，你的想法會不一樣嗎？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "當你{X}時，你希望我做什麼？",
        "你會不自覺地{X}嗎？",
        "你想要我的時候，你會{X}，你知道嗎？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "我的{X}，是你一直盯著看的？",
        "如果只能碰我一個地方，會是{X}嗎？",
        "你想對我的{X}做什麼？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "如果我給你{X}，你會先選哪一個？",
        "這些裡面你想要哪個：{X}？",
        "如果我給你{X}，那對你意味著什麼？"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "你希望我{X}地帶你走嗎？",
        "如果我{X}，你會叫我停下嗎？",
        "告訴我：{X}，是今晚你想要的方式嗎？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "此刻你離{X}有多近？",
        "什麼會把你心裡那份{X}勾出來？",
        "有沒有一種{X}，是你想藏起來的？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "如果我答應不停下，你會說哪個{X}？",
        "哪個{X}會讓你卸下防備？",
        "說一個你只在黑暗裡才肯講的{X}。"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "我們{X}時，你想讓我帶路還是跟隨？",
        "如果我們{X}，你最大膽會做什麼？",
        "我們{X}時，你的手想去哪裡？"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "吻我的{X}，保持住，直到我叫你停。",
        "用指尖描我的{X}，並描述你的感覺。",
        "不出聲地把唇壓在我的{X}上。"]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X}——近到我能感覺到。",
        "現在{X}，別移開目光。",
        "{X}，然後告訴我你的感受。"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "讓我看到你想要我：{X}，慢一點。",
        "不用說話，{X}並保持住。",
        "{X}，然後等我的反應。"]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "把{X}解開——慢慢來，看著我。",
        "碰一下{X}，告訴你在想什麼。",
        "慢慢來弄{X}。我等著。"]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "{X}，別急著加快，我想看看差別。",
        "這一次{X}，然後告訴我感覺怎麼變。",
        "{X}，就算你想快點，也別搶拍。"]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "把手放在我的{X}上，別移開。",
        "吻我的{X}，然後抬頭看我。",
        "握住我的{X}，叫我別動。"]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "讓我看到{X}，別藏起來。",
        "把剛才那陣{X}表現出來。",
        "給我一個{X}，同時念我的名字。"]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "選{X}，現在就給我。",
        "我給你{X}——什麼時候，由你說。",
        "讓我看看{X}落在你身上是什麼樣。"]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "說出來：{X}——這是你想要的嗎？",
        "說清楚：{X}——你最想要哪一個？",
        "說服我，今晚你值得得到{X}。"]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "讓我的唇找到你的{X}，別引導我。",
        "把你的{X}露給我，別動。",
        "把你的{X}交給我——節奏由我們一起定。"]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X}——每一個字都要當真。",
        "{X}，讓你的手替你說話。",
        "{X}。然後讓我知道你不是在開玩笑。"]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "說一個{X}，我會當真。",
        "只讓我一個人聽見，說個{X}。",
        "用一個{X}當作許可。"]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "約定一個我們都能用來放慢的{X}。",
        "哪個{X}對我們兩個意思一樣？",
        "如果今晚要定一個{X}，會是什麼？"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "答應我{X}，我也答應你同樣的事。",
        "{X}是你真的能承諾的嗎？",
        "把{X}說出口，讓它成真。"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "我們{X}時，彼此該給對方什麼？",
        "說一件我們{X}時從不說的事。",
        "如果我們永遠{X}，會有什麼改變？"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "這些裡你想讓我們共享哪個：{X}？",
        "告訴我，{X}是不是最像我們。",
        "如果只能留住一種，會是{X}嗎？"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "當你{X}時，你想讓我知道什麼？",
        "再做一次{X}，然後告訴我它的意思。",
        "哪一種{X}在告訴你我想要你？"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "今晚我們能說好{X}嗎？",
        "哪種更像我們：{X}？",
        "如果我們試{X}，你會叫我停下嗎？"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "當你有{X}的感覺時，希望我怎麼做？",
        "如果我看到{X}，你會讓我幫忙嗎？",
        "哪一種{X}是你想讓我們共享的？"]],
]

# ------------------------------------------------------------------ Japanese --
BANKS["ja"] = {
    "body_you": ["首", "手首", "肩", "顎", "鎖骨", "耳", "頬", "こめかみ", "手の甲"],
    "body_me": ["手", "唇", "胸", "腕", "首", "肩", "指先", "腰", "背中"],
    "touch": ["ゆっくりしたキス", "長く留まる触れ方", "軽い噛みつき", "指先でなぞること",
              "あたたかい抱擁", "ささやき", "見つめ合うこと", "唇が触れること", "しっかり握る手"],
    "feeling": ["震え", "赤面", "ため息", "熱の込み上げ", "息をのむこと",
                "鼓動の速まり", "欲情", "小さな震え", "身震い"],
    "moment": ["二人きり", "こんなに近い状態", "暗がりの中", "肌が触れ合った状態", "絡み合った状態",
               "静かな状態", "服を脱いだ後", "ささやきながら", "動かない状態"],
    "whisper": ["名前を呼んだ", "耳にキスした", "肌に息をかけた", "顎をなぞった",
                "手を握った", "髪をかきあげた", "君は僕のものと言った", "帰らないでと言った", "許可を求めた"],
    "signal": ["目を見る", "息をのむ", "寄り添う", "唇を少し開く", "体がこわばる",
               "体をゆるめる", "手を伸ばす", "突然固まる", "名前を呼ぶ"],
    "word": ["秘密", "願い", "告白", "空想", "約束", "迷い", "欲望", "思い出", "本音"],
    "pace": ["ゆっくりと", "一言も言わずに", "暗闇の中", "目を閉じて", "少しずつ",
             "君が止まるまで", "僕が見ている前で", "熱心に", "急がずに"],
    "crave": ["君の手", "君の唇", "君の低い声", "君に見つめられること", "君の温かい肌",
              "君の息", "君の触れ方", "君の指先", "君の唇先"],
    "clothing": ["ボタン", "襟", "ファスナー", "ベルト", "カフス", "リボン", "レース", "ストラップ", "ネクタイ"],
    "promise": ["今夜", "明日", "いつも", "次のキス", "この瞬間",
                "毎回", "二人だけのとき", "これから", "君だけに"],
}

ROTATION["ja"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "どこを先にキスしてほしい？{X}？",
        "一箇所だけ選ぶなら、{X}をキスする？",
        "唇が{X}に触れたとき、どう感じる？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "{X}のどこが、僕をもっと近くに欲しくなるの？",
        "正直に——離れているとき、{X}を思い出す？",
        "今夜もっと欲しいのは、{X}？"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "近づいたとき、まずどれを感じる？{X}？",
        "{X}を感じても、言わないことがある？",
        "{X}で、気持ちがばれることある？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "{X}のとき、僕に何をしてほしい？",
        "もし{X}だったら、変えたいことは何？",
        "{X}、どこに気づいてほしい？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "ここでも言えない{X}はどれ？",
        "今、小さな声で言うなら、どんな{X}？",
        "誰にも言ったことのない{X}は？"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "僕が{X}あと、次に何をしてほしい？",
        "僕が{X}するとき、どんな気持ち？",
        "僕が{X}瞬間、気持ちは変わる？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "君が{X}とき、僕に何を期待してる？",
        "無意識に{X}こと、ある？",
        "僕を欲しいとき、君は{X}——気づいてる？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "僕の{X}を、ずっと見てるの？",
        "一箇所だけ触れるなら、{X}？",
        "僕の{X}で何をしたい？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "{X}をあげるなら、どれが先？",
        "どれが欲しい？{X}。",
        "{X}をあげたら、どういう意味になる？"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "{X}連れていってほしい？",
        "もし{X}したら、止めてという？",
        "今夜は{X}がいい？"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "今、{X}にどれだけ近い？",
        "その{X}を呼び起こすのは何？",
        "隠したい{X}ある？"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "止めないと約束したら、どんな{X}を言う？",
        "どの{X}なら、素直になれる？",
        "暗闇でだけ言える{X}を聞かせて。"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "{X}のとき、僕が先導する？それとも従う？",
        "もし{X}だったら、一番大胆なことは？",
        "{X}のとき、手はどこへ行きたい？"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "僕の{X}にキスして、僕が止めるまで離さないで。",
        "指先で僕の{X}をなぞって、感じたことを話して。",
        "声を出さずに、僕の{X}に唇を合わせて。"]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X}ときのことを、僕に感じられるほど近くで。",
        "今、{X}。目を逸らさないで。",
        "{X}、それから感じたことを話して。"]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "僕が欲しいって見せて：{X}、ゆっくり。",
        "言葉なしで、{X}——そのまま保って。",
        "{X}。僕の反応を待って。"]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "{X}を外して——ゆっくり、僕を見ながら。",
        "{X}に触れて、何を思ってるか話して。",
        "時間をかけて{X}を。僕は待ってる。"]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "{X}、そのまま続けて。違いを見せて。",
        "今度は{X}、そのままやって——感じたことを話して。",
        "急ぎたくても、{X}、そのペースを保って。"]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "僕の{X}に手を置いて、離さないで。",
        "僕の{X}にキスして、それから顔を見上げて。",
        "僕の{X}を握って、そのままいて。"]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "{X}を見せて。隠さないで。",
        "さっきの{X}を、今もう一度見せて。",
        "{X}をくれて、僕の名前を呼んで。"]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "{X}を選んで、今くれて。",
        "僕が{X}をあげる——その時は君が決めて。",
        "君に{X}がどう映るか、見せて。"]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "声に出して言って：{X}が欲しいんだ、と。",
        "はっきり言って：一番欲しいのは{X}だと。",
        "今夜{X}に値するって、僕を説得して。"]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "僕の唇が君の{X}を見つけさせて。誘導しないで。",
        "君の{X}をさらして、動かないで。",
        "君の{X}を僕に預けて——ペースは二人で決めよう。"]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X}——一言一言、本気で。",
        "{X}、手で語って。",
        "{X}。それから冗談じゃないって見せて。"]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "{X}を言って。僕は信じる。",
        "僕だけに聞こえる{X}をささやいて。",
        "{X}を許可としてくれて。"]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "二人で減速するための{X}を決めよう。",
        "どの{X}が二人に同じ意味？",
        "今夜{X}を決めるなら、何にする？"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "{X}を約束して。僕も同じことを約束する。",
        "{X}は本当に約束できる？",
        "{X}を声に出して、本物にしよう。"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "{X}、お互いに何をすべき？",
        "{X}、言わないことを一つ挙げて。",
        "ずっと{X}だったら、何が変わる？"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "どれを分かち合いたい？{X}。",
        "どの{X}が二人っぽい？",
        "{X}を一つだけ残すなら、どれ？"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "君が{X}とき、何を知ってほしい？",
        "もう一度{X}。その意味を話して。",
        "どの{X}が、僕を欲しいって告げてる？"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "今夜、{X}でいい？",
        "どっちが二人らしい：{X}？",
        "今夜は{X}——でも、止めたいときは教えてね。"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "{X}を感じたら、僕に何をしてほしい？",
        "{X}を見たら、手伝わせてくれる？",
        "どの{X}を分かち合いたい？"]],
]

# ------------------------------------------------------------------- Korean --
BANKS["ko"] = {
    "body_you": ["귓불을", "목을", "어깨를", "턱을", "쇄골을", "볼을", "관자놀이를", "손등을", "손목을"],
    "body_me": ["내 손을", "내 입술을", "내 가슴을", "내 팔을", "내 목을", "내 어깨를", "내 손가락을", "내 허리를", "내 등을"],
    "touch": ["천천히 키스하는 것", "오래 머무는 손길", "살짝 깨무는 것", "손끝으로 그리는 것",
              "따뜻한 포옹", "낮은 속삭임", "눈을 맞추는 것", "입술이 스치는 것", "꽉 잡아주는 손"],
    "feeling": ["전율", "달아오르는 얼굴", "한숨", "열기", "멎는 숨결",
                "빨라지는 심장", "갈망", "미세한 떨림", "온몸의 떨림"],
    "moment": ["둘만 있는 상태", "이렇게 가까이 있는 상태", "어둠 속", "피부가 맞닿은 상태", "서로 감긴 상태",
               "조용해진 상태", "옷을 벗은 뒤", "속삭이는 중", "꼼짝도 안 하는 상태"],
    "whisper": ["네 이름을 부르는 것", "네 귀에 키스하는 것", "네 피부에 숨을 쉬는 것", "네 턱을 그리는 것",
                "네 손을 잡는 것", "네 머리를 쓸어 넘기는 것", "네가 내 거라고 말하는 것", "가지 말라고 말하는 것", "허락을 구하는 것"],
    "signal": ["날 쳐다보는", "숨을 멈추는", "가까이 오는", "입술을 살짝 벌리는", "몸이 굳는",
               "몸이 풀리는", "손을 뻗는", "갑자기 굳어버리는", "내 이름을 부르는"],
    "word": ["비밀", "소원", "고백", "환상", "약속", "망설임", "갈망", "기억", "진심"],
    "pace": ["천천히", "말 없이", "어둠 속에서", "눈을 감고", "조금씩",
             "네가 멈추라고 할 때까지", "내가 보는 앞에서", "진심으로", "서두르지 않고"],
    "crave": ["네 손", "네 입술이", "네 낮은 목소리가", "네가 쳐다보는 게", "네 따뜻한 피부가",
              "네 숨결이", "네 손길이", "네 손끝이", "네 입술 끝이"],
    "clothing": ["단추를", "칼라를", "지퍼를", "벨트를", "소매를", "리본을", "레이스를", "끈을", "넥타이를"],
    "promise": ["오늘 밤", "내일", "언제나", "다음 키스", "이 순간",
                "매번", "둘만 있을 때", "이제부터", "너만을 위해"],
}

ROTATION["ko"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "내가 네 {X}부터 키스해 줄까?",
        "진짜 네 {X}이 보고 싶어?",
        "네 {X}는 어떻게 만져주면 좋을 것 같아?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "{X} 어떤 점이 날 더 가까이 오고 싶게 만들어?",
        "솔직히——떨어져 있을 때 {X} 생각나?",
        "오늘 밤 더 원하는 게 {X}?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "가까이 가면 어떤 걸 먼저 느껴? {X}?",
        "{X} 느껴도 말하지 않을 때 있어?",
        "{X} 때문에 마음이 들통나는 거 아냐?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "{X}, 사실 내가 뭐 해주길 바래?",
        "만약 {X}라면, 바꾸고 싶은 건 뭐야?",
        "{X} 때 뭐를 알아차려주길 바래?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "여기서도 말 못 하는 {X} 뭐야?",
        "지금 낮은 소리로 말한다면, 어떤 {X}?",
        "누구에게도 말한 적 없는 {X} 있어?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "내가 {X} 순간, 그다음 뭐가 좋아?",
        "내가 {X} 순간 기분이 어때?",
        "내가 {X} 순간 마음이 달라져?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "네가 {X} 동안, 내가 뭐 해주길 바래?",
        "무의식적으로 {X} 거 있어?",
        "날 원할 때 넌 {X} 거야, 알아?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "내 {X}을 계속 쳐다보는 거야?",
        "한 곳만 만진다면 내 {X}일까?",
        "내 {X}으로 뭐 하고 싶어?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "{X}으로 시작한다면 뭐가 먼저야?",
        "뭐가 필요해? {X} 같은 거.",
        "{X} 해 준 뒤에는 무슨 느낌이 들지?"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "{X} 데려가길 원해?",
        "내가 {X} 하면 멈추라고 할래?",
        "오늘 밤은 {X}도 좋아?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "지금 {X} 느껴져?",
        "그 {X}을 끌어내는 건 뭐야?",
        "숨기고 싶은 {X} 있어?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "멈추지 않겠다고 약속하면, 어떤 {X} 말할래?",
        "어떤 {X}에 마음을 열어?",
        "어둠 속에서만 말하는 {X} 들려줘."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "{X}에서 내가 이끌까, 따라갈까?",
        "만약 {X}라면, 가장 대담한 건 뭐야?",
        "{X}일 때 손이 어디로 가고 싶어?"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "네 {X}에 입술을 대고, 내가 멈추라고 할 때까지 안 떼.",
        "손끝으로 내 {X}을 천천히 그으며 느낌을 말해줘.",
        "소리 없이 내 {X}에 입술을 대줘."]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X} — 내가 느낄 만큼 가까이서.",
        "지금 {X}. 눈 돌리지 마.",
        "{X} 하고 나서 느낀 걸 말해줘."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "내가 필요해 보이게 해줘: 네가 {X} 천천히.",
        "말 없이 {X} 그대로 있어.",
        "{X} 내 반응을 기다려."]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "{X} 풀어줘 — 천천히, 날 보면서.",
        "{X} 만지면서 무슨 생각 하는지 말해줘.",
        "시간 들여 {X} 풀어줘. 난 기다릴게."]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "{X} 해줘. 그 차이를 보여줘.",
        "이번엔 {X} 해보고 느낌을 말해줘.",
        "서두르고 싶어도 {X} 해줘."]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "내 {X}을 잡고 안 떼.",
        "내 {X}에 키스한 다음 올려다봐.",
        "내 {X}을 잡고 움직이지 말라고 해."]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "{X} 보여줘. 숨기지 마.",
        "방금 그 {X} 다시 한 번 보여줘.",
        "{X} 주면서 내 이름 불러줘."]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "{X} 골라서 지금 줘.",
        "내가 {X} 해 줄게 — 언제할지는 네가 정해.",
        "{X} 네게 어떻게 보이는지 보여줘."]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "소리 내어 말해: {X}가 네 소원이라고.",
        "또렷하게 말해: 제일 원하는 건 {X}이야.",
        "오늘 밤 {X} 받을 자격 있다고 날 설득해."]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "내 입술이 네 {X} 찾게 해줘. 유도하지 마.",
        "네 {X} 드러내고 꼼짝 마.",
        "네 {X} 내게 맡겨 — 속도는 우리 함께 정해."]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X} — 한 마디 한 마디 진심으로.",
        "{X}, 손으로 대신 말해줘.",
        "{X}. 그다음 장난 아니란 걸 보여줘."]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "{X} 말해줘. 난 믿을게.",
        "나만 들을 수 있게 {X} 속삭여줘.",
        "{X}을 허락으로 줘."]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "둘이 속도를 늦출 때 쓸 {X} 정하자.",
        "어떤 {X}이 우리 둘 다 같은 뜻이야?",
        "오늘 밤 {X} 정한다면 뭐로 할래?"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "{X} 약속해. 나도 똑같이 약속할게.",
        "{X} 진짜 약속할 수 있어?",
        "{X} 소리 내어 말해, 진짜로 만들자."]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "{X}에서 서로에게 뭐를 줘야 해?",
        "{X}일 때 절대 안 말하는 것 하나 말해줘.",
        "영원히 {X}라면 뭐가 달라질까?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "어떤 걸 나누고 싶어? {X}.",
        "어떤 {X}이 우리답게 느껴져?",
        "{X} 하나만 남긴다면 뭐야?"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "네가 {X} 동안, 뭐를 알아줬으면 해?",
        "{X} 다시 해 주고 그 뜻을 말해줘.",
        "{X} 순간이 나를 원한다는 걸 말해주는 거야?"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "오늘 밤 {X}로 하자?",
        "어느 쪽이 우리다워? {X}.",
        "{X} 해보면 멈추라고 할래?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "{X} 느껴지면 내가 뭐 해주길 바래?",
        "{X} 보이면 도와줄게?",
        "어떤 {X}을 나누고 싶어?"]],
]

# ------------------------------------------------------------------ Spanish --
BANKS["es"] = {
    "body_you": ["tu cuello", "tu muñeca", "tu hombro", "tu mandíbula", "tu clavícula",
                 "tu oreja", "tu mejilla", "tu sien", "tu mano"],
    "body_me": ["mis manos", "mis labios", "mi pecho", "mis brazos", "mi cuello",
                "mis hombros", "mis dedos", "mi cintura", "mi espalda"],
    "touch": ["un beso lento", "una caricia que se queda", "un mordisco suave", "un dedo que recorre",
              "un abrazo cálido", "un susurro", "una mirada sostenida", "un rozar de labios", "una mano firme"],
    "feeling": ["un escalofrío", "un rubor", "un suspiro", "un calor", "un jadeo contenido",
                "un pulso acelerado", "un ansia", "un temblor leve", "un estremecimiento"],
    "moment": ["a solas", "tan cerca", "en la oscuridad", "piel con piel", "enredados",
               "en silencio", "sin ropa", "susurrando", "sin movernos"],
    "whisper": ["digas mi nombre", "beses mi oreja", "respires sobre mi piel", "recorras mi mandíbula",
                "tomes mi mano", "me apartes el pelo", "me digas que soy tuyo", "me pidas que me quede", "me pidas permiso"],
    "signal": ["me miras", "contienes la respiración", "te acercas", "entreabres los labios", "te pones tensa",
               "te dejas ir", "extiendes la mano", "te quedas quieta", "dices mi nombre"],
    "word": ["secreto", "deseo", "confesión", "fantasía", "promesa",
             "duda", "anhelo", "recuerdo", "verdad"],
    "pace": ["despacio", "sin decir palabra", "en la oscuridad", "con los ojos cerrados", "poco a poco",
             "hasta que digas basta", "mientras te miro", "como si fuera en serio", "sin prisa"],
    "crave": ["tus manos", "tu boca", "tu voz ronca", "tu mirada en mí", "tu piel cálida",
              "tu aliento", "tu forma de tocarme", "tu abrazo", "tus labios"],
    "clothing": ["el botón", "el cuello", "la cremallera", "el cinturón", "el puño",
                 "el lazo", "el encaje", "la tira", "la corbata"],
    "promise": ["esta noche", "mañana", "siempre", "nuestro próximo beso", "este momento",
                "cada vez", "cuando estemos solos", "desde ahora", "solo para ti"],
}

ROTATION["es"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "Dime dónde quieres que bese primero, ¿{X}?",
        "Si solo pudiera quedarme en un sitio, ¿elegiría {X}?",
        "¿Qué sientes cuando mis labios llegan a {X}?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "¿Qué tiene {X} que te hace quererme más cerca?",
        "Sé honesta: ¿piensas en {X} cuando estamos lejos?",
        "¿Qué quieres más esta noche: {X}?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "Cuando me acerco, ¿cuál sientes primero: {X}?",
        "¿Sientes {X} y nunca me lo dices?",
        "¿Te delata alguna vez {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "¿Qué quieres que haga cuando estamos {X}?",
        "Si estuviéramos {X}, ¿qué cambiarías?",
        "Cuando estamos {X}, ¿qué quieres que note?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "¿Qué {X} me guardas, incluso aquí?",
        "Si tuvieras que susurrar ahora una palabra, ¿cuál: {X}?",
        "¿Cuál es el {X} que nunca has dicho en voz alta?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "Cuando {X}, ¿qué quieres que haga después?",
        "Cuando {X}, ¿qué sientes?",
        "¿Cambia algo cuando {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "Cuando {X}, ¿qué esperas que haga?",
        "¿Haces {X} sin darte cuenta?",
        "¿Sabes que {X} cuando me deseas?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "¿Estás mirando {X} insistentemente?",
        "Si pudieras tocar una parte de mí, ¿sería {X}?",
        "¿Qué te imaginas haciendo con {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "Si te diera {X}, ¿cuál elegirías primero?",
        "Dime cuál quieres: {X}.",
        "¿Qué significaría para ti que te diera {X}?"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "¿Quieres que te lleve {X}?",
        "¿Y si lo hiciera {X}? ¿Me dirías que pare?",
        "Dime: ¿{X} es como quieres que vaya esta noche?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "Cuando {X} te invade, ¿qué tan fuerte es?",
        "¿Qué saca ese {X} en ti?",
        "¿Hay algo como {X} que intentas ocultarme?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "¿Qué {X} dirías si te prometiera no parar?",
        "¿Qué {X} te haría rendirte?",
        "Dime un {X} que solo dirías en la oscuridad."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "Cuando estamos {X}, ¿quieres que lleve yo el ritmo o que te siga?",
        "Si estuviéramos {X}, ¿cuál sería tu atrevimiento mayor?",
        "Cuando estamos {X}, ¿a dónde quieren ir tus manos?"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "Besa {X} y no te apartes hasta que te diga que pares.",
        "Recorre {X} con la yema de los dedos y dime qué sientes.",
        "Sin sonido, aprieta tus labios contra {X}."]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X} — tan cerca que yo pueda sentirlo.",
        "Ahora {X}, y no apartes la mirada.",
        "{X}, y luego dime qué sentiste."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "Muéstrame que me deseas: cuando {X}, despacio.",
        "Sin hablar, {X} y quédate así.",
        "{X}, y espera mi reacción."]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "Desabrocha {X}, despacio, mirándome.",
        "Toca {X} y dime qué estás pensando.",
        "Tómate tu tiempo con {X}. Yo espero."]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "Hazlo {X}. Quiero ver la diferencia.",
        "Esta vez, hazlo {X} — y dime cómo se siente.",
        "Aunque quieras apresurarte, hazlo {X}."]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "Pon tu mano en {X} y no la retires.",
        "Besa {X} y luego mírame a los ojos.",
        "Agarra {X} y dime que no me mueva."]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "Déjame ver {X}, no lo escondas.",
        "Muéstrame de nuevo ese {X} que sentiste.",
        "Dame {X} y di mi nombre al mismo tiempo."]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "Elige {X} y dámelo ahora.",
        "Yo te doy {X} — tú dices cuándo.",
        "Muéstrame cómo se ve {X} en ti."]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "Di en voz alta: lo que quieres es {X}.",
        "Dilo claro: lo que más quieres es {X}.",
        "Convenceme de que mereces {X} esta noche."]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "Deja que mi boca encuentre {X}. Te seguiré donde me lleves.",
        "Muéstrame {X} y relájate en ello.",
        "Entrégame {X} — y lo hacemos juntos, a tu ritmo."]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X} — y di cada palabra en serio.",
        "{X}, y deja que tus manos hablen.",
        "{X}. Luego demuéstrame que no era broma."]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "Dime: {X}.",
        "Susurra un {X} que solo yo escuche.",
        "Dame un {X} como permiso."]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "Acordemos una palabra para bajar el ritmo: {X}.",
        "¿Qué {X} significa lo mismo para los dos?",
        "Si eligiéramos un {X} esta noche, ¿cuál sería?"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "Prométeme {X}, y yo te prometo lo mismo.",
        "¿Es {X} algo que puedes prometer de verdad?",
        "Di {X} en voz alta, para que sea real."]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "Cuando estamos {X}, ¿qué nos debemos el uno al otro?",
        "Nombra algo que nunca decimos cuando estamos {X}.",
        "Si estuviéramos {X} siempre, ¿qué cambiaría?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "¿Cuál quieres que compartamos: {X}?",
        "Dime qué {X} se siente como nosotros.",
        "Si pudiéramos quedarnos con una sola cosa, ¿{X}?"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "Cuando {X}, ¿qué quieres que sepa?",
        "Haz {X} otra vez y dime qué significa.",
        "¿Qué {X} me dice que me deseas?"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "¿Podemos acordar {X} esta noche?",
        "¿Cuál se siente más como nosotros: {X}?",
        "Si lo intentamos {X}, ¿me dirías que pare?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "Cuando sientas {X}, ¿qué quieres que haga?",
        "Si veo {X}, ¿me dejas ayudarte?",
        "¿Qué {X} quieres que compartamos?"]],
]

# ------------------------------------------------------------------- French --
BANKS["fr"] = {
    "body_you": ["ton cou", "ton poignet", "ta épaule", "ta mâchoire", "ta clavicule",
                 "ton oreille", "ta joue", "ta tempe", "ta main"],
    "body_me": ["mes mains", "mes lèvres", "ma poitrine", "mes bras", "mon cou",
                "mes épaules", "mes doigts", "ma taille", "mon dos"],
    "touch": ["un baiser lent", "une caresse qui s'attarde", "une touche de dents", "un doigt qui traces",
              "une étreinte chaude", "un murmure", "un regard soutenu", "un frôlement de lèvres", "une main sûre"],
    "feeling": ["un frisson", "une rougeur", "un soupir", "une bouffée de chaleur", "un souffle coupé",
                "un cœur qui s'accélère", "un désir", "un léger tremblement", "un tressaillement"],
    "moment": ["seuls", "si près", "dans le noir", "peau contre peau", "enlacés",
               "dans le silence", "sans vêtements", "en chuchotant", "sans bouger"],
    "whisper": ["dis ton prénom", "embrasse ton oreille", "respire sur ta peau", "suis ta mâchoire",
                "prends ta main", "écarte tes cheveux", "dis que tu es à moi", "te dis de rester", "demande la permission"],
    "signal": ["me regardes", "retiens ton souffle", "viens plus près", "entrouves les lèvres", "te tends",
               "te détends", "avances la main", "restes immobile", "dis mon prénom"],
    "word": ["secret", "vœu", "confession", "fantaisie", "promesse",
             "hésitation", "désir", "souvenir", "vérité"],
    "pace": ["lentement", "sans un mot", "dans le noir", "les yeux fermés", "petit à petit",
             "jusqu'à ce que tu dises d'arrêter", "sous ton regard", "comme si c'était sérieux", "sans pressing"],
    "crave": ["tes mains", "ta bouche", "ta voix rauque", "ton regard sur moi", "ta peau chaude",
              "ton souffle", "ta façon de me toucher", "ta proximité", "tes lèvres"],
    "clothing": ["le bouton", "le col", "la fermeture", "la ceinture", "la manchette",
                 "le ruban", "la dentelle", "la bretelle", "la cravate"],
    "promise": ["ce soir", "demain", "toujours", "notre prochain baiser", "ce moment",
                "chaque fois", "quand nous sommes seuls", "dès maintenant", "pour toi seul"],
}

ROTATION["fr"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "Dis-moi où tu veux que je t'embrasse d'abord, {X} ?",
        "Si je ne devais rester qu'à un endroit, ce serait {X} ?",
        "Quand mes lèvres arrivent sur {X}, que ressens-tu ?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "Qu'est-ce dans {X} qui te donne envie de me rapprocher ?",
        "Sois honnête : penses-tu à {X} quand nous sommes séparés ?",
        "Ce que tu veux le plus ce soir, c'est {X}."]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "Quand je me rapproche, lequel ressens-tu d'abord : {X} ?",
        "Tu as {X} et tu ne me le dis jamais ?",
        "Il arrive que {X} te trahisse ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "Que veux-tu que je fasse quand nous sommes {X} ?",
        "Si nous étions {X}, que changerais-tu ?",
        "Quand nous sommes {X}, que veux-tu que je remarque ?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "Parmi ces mots, lequel me gardes-tu : {X} ?",
        "Si tu devais chuchoter un mot maintenant, lequel : {X} ?",
        "Quel est le {X} que tu n'as jamais dit à voix haute ?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "Quand je {X}, que veux-tu que je fasse ensuite ?",
        "Quand je {X}, que ressens-tu ?",
        "Est-ce que ça change quelque chose quand je {X} ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "Quand tu {X}, qu'espères-tu que je fasse ?",
        "Fais-tu {X} sans t'en rendre compte ?",
        "Sais-tu que tu {X} quand tu me veux ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "Tu regardes {X} avec insistance ?",
        "Si tu ne pouvais toucher qu'un endroit, serait-ce {X} ?",
        "Que t'imagines-tu faire avec {X} ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "Si je te donnais {X}, lequel choisirais-tu d'abord ?",
        "Dis-moi lequel tu veux : {X}.",
        "Que signifierait pour toi que je te donne {X} ?"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "Veux-tu que je t'emmène {X} ?",
        "Et si je le faisais {X} ? Me dirais-tu d'arrêter ?",
        "Dis-moi : {X}, est-ce comme ça que tu veux que la soirée se passe ?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "Quand {X} te prend, à quel point est-ce fort ?",
        "Qu'est-ce qui fait naître ce {X} en toi ?",
        "Y a-t-il quelque chose comme {X} que tu essaies de me cacher ?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "Si je promettais de ne pas m'arrêter, lequel dirais-tu : {X} ?",
        "Quel {X} te ferait céder ?",
        "Dis-moi un {X} que tu ne dirais que dans le noir."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "Quand nous sommes {X}, veux-tu que je mène ou que je suive ?",
        "Si nous étions {X}, quel serait ton geste le plus audacieux ?",
        "Quand nous sommes {X}, où veulent aller tes mains ?"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "Embrasse {X} et ne te détache pas avant que je te dise d'arrêter.",
        "Trace {X} du bout des doigts et décris ce que tu sens.",
        "Sans un son, presse tes lèvres contre {X}."]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X} — assez près pour que je le sente.",
        "Maintenant {X}, et ne détourne pas les yeux.",
        "{X}, puis dis-moi ce que tu as ressenti."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "Montre-moi que tu me veux : quand tu {X}, lentement.",
        "Sans parler, {X} et reste ainsi.",
        "{X}, puis attends ma réaction."]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "Défais {X}, lentement, en me regardant.",
        "Touche {X} et dis-moi ce que tu penses.",
        "Prends ton temps avec {X}. J'attends."]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "Fais-le {X}. Je veux voir la différence.",
        "Cette fois, {X} — et dis-moi ce que ça fait.",
        "{X}, même si tu veux te dépêcher."]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "Pose ta main sur {X} et ne la retire pas.",
        "Embrasse {X}, puis lève les yeux vers moi.",
        "Saisis {X} et dis-moi de ne pas bouger."]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "Laisse-moi voir {X}, ne le cache pas.",
        "Montre-moi encore ce {X} que tu as ressenti.",
        "Donne-moi {X} et dis mon prénom en même temps."]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "Choisis {X} et donne-le-moi maintenant.",
        "Je te donne {X} — c'est toi qui dis quand.",
        "Montre-moi à quoi ressemble {X} sur toi."]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "Dis à voix haute : ce que tu veux, c'est {X}.",
        "Dis-le clairement : ce que tu veux le plus, c'est {X}.",
        "Convaincs-moi que tu mérites {X} ce soir."]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "Laisse ma bouche trouver {X}. Je vais là où tu me mènes.",
        "Offre-moi {X} et laisse-moi m'installer tout doucement.",
        "Confie-moi {X} — et on avance ensemble, doucement."]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X} — et pense chaque mot.",
        "{X}, et laisse tes mains parler.",
        "{X}. Puis prouve-moi que ce n'était pas une plaisanterie."]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "Dis-moi : {X}.",
        "Chuchote un {X} que je seul j'entende.",
        "Donne-moi un {X} comme permission."]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "Choisissons un mot pour ralentir : {X}.",
        "Quel {X} veut dire la même chose pour nous deux ?",
        "Si nous choisissions un {X} ce soir, ce serait lequel ?"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "Promets-moi {X}, et je te promets la même chose.",
        "Est-ce {X} que tu peux vraiment promettre ?",
        "Dis {X} à voix haute, pour que ce soit réel."]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "Quand nous sommes {X}, que nous devons-nous l'un à l'autre ?",
        "Nomme une chose que nous ne disons jamais quand nous sommes {X}.",
        "Si nous étions {X} toujours, qu'est-ce qui changerait ?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "Lequel veux-tu que nous partagions : {X} ?",
        "Dis-moi quel {X} ressemble à nous.",
        "Si nous ne gardions qu'une seule chose, serait-ce {X} ?"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "Quand tu {X}, que veux-tu que je sache ?",
        "Refais {X} et dis-moi ce que ça signifie.",
        "Quel {X} me dit que tu me veux ?"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "Pouvons-nous convenir de {X} ce soir ?",
        "Lequel ressemble le plus à nous : {X} ?",
        "Si nous essayions {X}, me dirais-tu d'arrêter ?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "Quand tu ressens {X}, que veux-tu que je fasse ?",
        "Si je vois {X}, me laisses-tu t'aider ?",
        "Quel {X} veux-tu que nous partagions ?"]],
]

# ---------------------------------------------------- Brazilian Portuguese --
BANKS["pt"] = {
    "body_you": ["seu pescoço", "seu pulso", "seu ombro", "seu queixo", "sua clavícula",
                 "sua orelha", "sua bochecha", "sua têmpora", "sua mão"],
    "body_me": ["minhas mãos", "meus lábios", "meu peito", "meus braços", "meu pescoço",
                "meus ombros", "meus dedos", "minha cintura", "minhas costas"],
    "touch": ["um beijo devagar", "uma carícia que demora", "uma mordidinha leve", "um dedo que traça",
              "um abraço quente", "um sussurro", "um olhar sustentado", "um roçar de lábios", "uma mão firme"],
    "feeling": ["um arrepio", "um rubor", "um suspiro", "um calor", "um suspiro preso",
                "um coração acelerado", "um desejo", "um tremor leve", "um estremecimento"],
    "moment": ["a sós", "tão perto", "no escuro", "pele com pele", "entrelaçados",
               "no silêncio", "sem roupa", "sussurrando", "sem nos mexermos"],
    "whisper": ["dizer meu nome", "beijar minha orelha", "respirar na minha pele", "traçar meu queixo",
                "segurar minha mão", "afastar meu cabelo", "dizer que eu sou seu", "pedir para eu ficar", "pedir permissão"],
    "signal": ["olha para mim", "prende a respiração", "chega mais perto", "entreabre os lábios", "fica tensa",
               "deixa-te ir", "estende a mão", "fica parada", "diz meu nome"],
    "word": ["segredo", "desejo", "confissão", "fantasia", "promessa",
             "dúvida", "vontade", "lembrança", "verdade"],
    "pace": ["devagar", "sem dizer palavra", "no escuro", "de olhos fechados", "pouco a pouco",
             "até você dizer para parar", "enquanto eu te olho", "como se fosse sério", "sem pressa"],
    "crave": ["suas mãos", "sua boca", "sua voz rouca", "seu olhar em mim", "sua pele quente",
              "seu hálito", "seu jeito de me tocar", "seu abraço", "seus lábios"],
    "clothing": ["o botão", "a gola", "o zíper", "o cinto", "o punho",
                 "o laço", "a renda", "a alça", "a gravata"],
    "promise": ["hoje à noite", "amanhã", "sempre", "nosso próximo beijo", "este momento",
                "toda vez", "quando estivermos sozinhos", "de agora em diante", "só para você"],
}

ROTATION["pt"] = [
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_you", [
        "Diga onde você quer que eu beije primeiro, {X}?",
        "Se eu só pudesse ficar em um lugar, seria {X}?",
        "Quando meus lábios chegam a {X}, o que você sente?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "crave", [
        "O que você sente em {X} que te faz querer ficar mais perto de mim?",
        "Sinceramente: você pensa em {X} quando estamos longe?",
        "Hoje à noite, o que você mais quer: {X}?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "Quando eu me aproximo, qual você sente primeiro: {X}?",
        "Você sente {X} e nunca me conta?",
        "Já aconteceu de {X} te denunciar?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "O que você quer que eu faça quando estamos {X}?",
        "Se estivéssemos {X}, o que você mudaria?",
        "Quando estamos {X}, o que você quer que eu note?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "Qual {X} você guarda de mim, mesmo aqui?",
        "Se tivesse que sussurrar uma palavra agora, qual: {X}?",
        "Qual é o {X} que você nunca disse em voz alta?"]],
    ["TRUTH", 2, ["deep_talk", "physical_light"], 0, "whisper", [
        "Se eu {X}, o que você quer que eu faça depois?",
        "Quando eu {X}, o que você sente?",
        "Muda alguma coisa quando eu {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "signal", [
        "Quando você {X}, o que espera que eu faça?",
        "Você {X} sem perceber?",
        "Você sabe que {X} quando me quer?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "body_me", [
        "Você fica olhando {X} insistentemente?",
        "Se pudesse tocar só um lugar, seria {X}?",
        "O que você imagina fazer com {X}?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "touch", [
        "Se eu te desse {X}, qual você escolheria primeiro?",
        "Diga qual você quer: {X}.",
        "O que significaria para você eu te dar {X}?"]],
    ["TRUTH", 3, ["physical_light"], 0, "pace", [
        "Você quer que eu te leve {X}?",
        "E se eu fizesse {X}? Você mandaria eu parar?",
        "Diga: {X} é assim que você quer que a noite vá?"]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "feeling", [
        "Quando {X} te toma, quão forte é?",
        "O que desperta esse {X} em você?",
        "Tem algo como {X} que você tenta esconder de mim?"]],
    ["TRUTH", 3, ["deep_talk"], 0, "word", [
        "Que {X} você diria se eu prometesse não parar?",
        "Qual {X} faria você ceder?",
        "Diga um {X} que você só diria no escuro."]],
    ["TRUTH", 3, ["deep_talk", "physical_light"], 0, "moment", [
        "Quando estamos {X}, você quer que eu lidere ou que eu siga?",
        "Se estivéssemos {X}, qual seria seu gesto mais ousado?",
        "Quando estamos {X}, para onde suas mãos querem ir?"]],

    ["DARE", 3, ["physical_light", "bite_lick"], 0, "body_you", [
        "Beije {X} e não se afaste até eu mandar parar.",
        "Trace {X} com a ponta dos dedos e descreva o que sente.",
        "Sem som, aperte seus lábios contra {X}."]],
    ["DARE", 2, ["physical_light", "timed"], 30, "whisper", [
        "{X} — perto o suficiente para eu sentir.",
        "Agora {X}, e não desvie o olhar.",
        "{X}, e depois me diga o que sentiu."]],
    ["DARE", 3, ["physical_light", "eye_contact"], 0, "signal", [
        "Mostre que você me quer: quando você {X}, devagar.",
        "Sem falar, {X} e fique assim.",
        "{X}, e espere minha reação."]],
    ["DARE", 3, ["clothing_dare", "physical_light"], 0, "clothing", [
        "Desabotoe {X}, devagar, olhando para mim.",
        "Toque {X} e diga o que está pensando.",
        "Vá com calma com {X}. Eu espero."]],
    ["DARE", 3, ["physical_light", "timed"], 20, "pace", [
        "Faça {X}. Quero ver a diferença.",
        "Desta vez, faça {X} — e diga como se sente.",
        "Mesmo querendo apressar, faça {X}."]],
    ["DARE", 2, ["physical_light"], 0, "body_me", [
        "Coloque sua mão em {X} e não a retire.",
        "Beije {X} e depois olhe para mim.",
        "Pegue {X} e diga para eu não me mexer."]],
    ["DARE", 3, ["physical_light"], 0, "feeling", [
        "Deixe eu ver {X}, não esconda.",
        "Mostre de novo aquele {X} que você sentiu.",
        "Me dê {X} e diga meu nome ao mesmo tempo."]],
    ["DARE", 3, ["physical_light"], 0, "touch", [
        "Escolha {X} e me dê agora.",
        "Eu te dou {X} — você diz quando.",
        "Mostre como fica {X} em você."]],
    ["DARE", 3, ["deep_talk"], 0, "crave", [
        "Diga em voz alta: {X} é o que você quer.",
        "Diga claro: o que você mais quer é {X}.",
        "Me convença de que você merece {X} hoje."]],
    ["DARE", 3, ["physical_light", "restraint_light"], 0, "body_you", [
        "Deixe minha boca encontrar {X}. Vou aonde você me levar.",
        "Mostre {X} para mim e relaxe nisso.",
        "Entregue {X} para mim — e a gente faz juntos, no seu ritmo."]],
    ["DARE", 3, ["physical_light"], 0, "whisper", [
        "{X} — e diga cada palavra com sinceridade.",
        "{X}, e deixe suas mãos falarem.",
        "{X}. Depois mostre que não era brincadeira."]],
    ["DARE", 3, ["deep_talk"], 0, "word", [
        "Diga: {X}.",
        "Sussurre um {X} que só eu ouça.",
        "Me dê um {X} como permissão."]],

    ["CONNECTION", 2, ["deep_talk"], 0, "word", [
        "Vamos combinar uma palavra para diminuir o ritmo: {X}.",
        "Qual {X} significa a mesma coisa para nós dois?",
        "Se escolhêssemos um {X} hoje, qual seria?"]],
    ["CONNECTION", 2, ["deep_talk"], 0, "promise", [
        "Prometa {X}, e eu prometo a mesma coisa.",
        "{X} é algo que você pode prometer de verdade?",
        "Diga {X} em voz alta, para virar real."]],
    ["CONNECTION", 3, ["deep_talk"], 0, "moment", [
        "Quando estamos {X}, o que devemos um ao outro?",
        "Cite algo que nunca dizemos quando estamos {X}.",
        "Se fôssemos {X} para sempre, o que mudaria?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "touch", [
        "Qual você quer que a gente compartilhe: {X}?",
        "Diga qual {X} parece mais com a gente.",
        "Se pudéssemos guardar só uma coisa, seria {X}?"]],
    ["CONNECTION", 2, ["deep_talk", "eye_contact"], 0, "signal", [
        "Quando você {X}, o que quer que eu saiba?",
        "Faça {X} de novo e diga o que significa.",
        "Qual {X} me diz que você me quer?"]],
    ["CONNECTION", 3, ["deep_talk"], 0, "pace", [
        "Podemos combinar {X} hoje?",
        "Qual parece mais com a gente: {X}?",
        "Se tentarmos {X}, você me mandaria parar?"]],
    ["CONNECTION", 2, ["deep_talk", "physical_light"], 0, "feeling", [
        "Quando você sente {X}, o que quer que eu faça?",
        "Se eu vir {X}, você deixa eu ajudar?",
        "Qual {X} você quer que a gente compartilhe?"]],
]

# These v3 frames previously treated general words as consent signals, time
# phrases as promises, and adverbial pace slots as nouns. Keep the localized
# repairs together so each shipped locale uses the same corrected family IDs.
V3_TEMPLATE_REPAIRS = {
    "en": {
        9: [
            "Would you like us to take things {X}?",
            "If we tried doing things {X}, would you want me to stop?",
            "Tonight, would you prefer to do things {X}?",
        ],
        16: [
            "Do it {X}; I want to see the difference.",
            "This time, {X}, and tell me how it feels.",
            "If you want to rush, try doing it {X} instead.",
        ],
        24: [
            "What about your {X} feels hardest to say aloud?",
            "What would you like me to understand about your {X}?",
            "Is there anything about your {X} you've never told me?",
        ],
        25: [
            "What would help you feel comfortable talking about your {X}?",
            "What does your {X} mean to you in our relationship?",
            "Is there anything about your {X} you'd like to share with me?",
        ],
        26: [
            "What promise would you like us to make about “{X}”?",
            "Would a promise about “{X}” help you feel closer to me?",
            "What would help us keep a promise about “{X}”?",
        ],
        30: [
            "How would you like us to take things tonight: {X}?",
            "Would you feel comfortable if we took things {X} tonight?",
            "What would help you feel at ease if we took things {X}?",
        ],
    },
    "es": {
        9: [
            "¿Te gustaría que lleváramos las cosas {X}?",
            "Si hiciéramos las cosas {X}, ¿querrías que parara?",
            "Esta noche, ¿prefieres que hagamos las cosas {X}?",
        ],
        16: [
            "Hazlo {X}; quiero notar la diferencia.",
            "Esta vez, {X}, y dime cómo se siente.",
            "Si te dan ganas de apresurarte, intenta hacerlo {X}.",
        ],
        24: [
            "¿Qué te cuesta más decir en voz alta sobre tu {X}?",
            "¿Qué te gustaría que entendiera sobre tu {X}?",
            "¿Hay algo de tu {X} que nunca me hayas contado?",
        ],
        25: [
            "¿Qué te ayudaría a sentirte en confianza para hablar de tu {X}?",
            "¿Qué significa tu {X} para ti dentro de nuestra relación?",
            "¿Hay algo de tu {X} que te gustaría compartir conmigo?",
        ],
        26: [
            "¿Qué promesa te gustaría que hiciéramos sobre «{X}»?",
            "¿Te ayudaría a sentirte más cerca de mí una promesa sobre «{X}»?",
            "¿Qué nos ayudaría a cumplir una promesa sobre «{X}»?",
        ],
        30: [
            "¿Cómo prefieres que hagamos las cosas esta noche: {X}?",
            "¿Te sentirías a gusto si hiciéramos las cosas {X} esta noche?",
            "¿Qué te ayudaría a sentirte a gusto si hiciéramos las cosas {X}?",
        ],
    },
    "ja": {
        9: [
            "今夜はどう進めたい？「{X}」がいい？",
            "もし「{X}」という進め方をしたら、止めてほしいと伝えられる？",
            "今夜は「{X}」という感じで進めたい？",
        ],
        16: [
            "{X}やって。違いを見せて。",
            "今度は{X}——そして感じたことを話して。",
            "急ぎたくても、{X}やって。",
        ],
        24: [
            "{X}について、声に出して言いにくいことはある？",
            "あなたの{X}について、僕にもっと理解してほしいことはある？",
            "あなたの{X}について、まだ僕に話していないことはある？",
        ],
        25: [
            "あなたの{X}について、安心して話すために何が必要？",
            "あなたにとって{X}は、二人の関係でどんな意味がある？",
            "あなたの{X}について、僕に話しておきたいことはある？",
        ],
        26: [
            "「{X}」について、二人でどんな約束をしたい？",
            "「{X}」についての約束があったら、安心できる？",
            "「{X}」についての約束を守るには、何が必要だと思う？",
        ],
        30: [
            "今夜はどんなふうに過ごしたい？「{X}」がいい？",
            "「{X}」という進め方なら、心地よく感じられそう？",
            "「{X}」で進めるとしたら、安心するために何が必要？",
        ],
    },
    "ko": {
        9: [
            "오늘 밤은 “{X}” 방식으로 해보는 게 좋아?",
            "“{X}” 방식으로 해본다면, 멈추고 싶을 때 말해줄래?",
            "“{X}” 방식으로 진행해도 편안할까?",
        ],
        16: [
            "{X} 해줘. 그 차이를 보여줘.",
            "이번엔 {X} — 그리고 느낌을 말해줘.",
            "서두르고 싶어도 {X} 해줘.",
        ],
        24: [
            "{X}에 대해 입 밖으로 꺼내기 어려운 게 있어?",
            "네 {X}에 대해 내가 더 이해해 줬으면 하는 게 있어?",
            "네 {X}에 대해 아직 나에게 말하지 않은 게 있어?",
        ],
        25: [
            "네 {X}에 대해 편하게 이야기하려면 무엇이 필요해?",
            "너에게 {X}는 우리 관계에서 어떤 의미야?",
            "네 {X}에 대해 나와 나누고 싶은 이야기가 있어?",
        ],
        26: [
            "“{X}”에 대해 어떤 약속을 하고 싶어?",
            "“{X}”에 관한 약속이 있으면 더 안심될까?",
            "“{X}”에 관한 약속을 지키려면 우리에게 무엇이 필요할까?",
        ],
        30: [
            "오늘 밤 둘이 “{X}” 방식으로 해보는 건 어때?",
            "“{X}” 방식으로 진행하면 우리 둘 다 편안할까?",
            "“{X}” 방식으로 진행할 때 더 편안하려면 무엇이 필요할까?",
        ],
    },
    "pt": {
        9: [
            "Você gostaria que a gente levasse as coisas {X}?",
            "Se a gente fizesse as coisas {X}, você pediria para parar?",
            "Hoje à noite, você prefere que a gente faça as coisas {X}?",
        ],
        16: [
            "Faça {X}; quero perceber a diferença.",
            "Desta vez, {X}, e me conte como se sente.",
            "Se der vontade de apressar, tente fazer isso {X}.",
        ],
        24: [
            "O que você acha mais difícil dizer em voz alta sobre “{X}”?",
            "O que você gostaria que eu entendesse melhor sobre “{X}”?",
            "Há algo sobre “{X}” que você ainda não me contou?",
        ],
        25: [
            "O que ajudaria você a se sentir à vontade para falar sobre “{X}”?",
            "O que “{X}” significa para você dentro da nossa relação?",
            "Há algo sobre “{X}” que você gostaria de compartilhar comigo?",
        ],
        26: [
            "Que promessa você gostaria que fizéssemos sobre “{X}”?",
            "Uma promessa sobre “{X}” ajudaria você a se sentir mais perto de mim?",
            "O que nos ajudaria a cumprir uma promessa sobre “{X}”?",
        ],
        30: [
            "Como você prefere que a gente faça as coisas hoje à noite: {X}?",
            "Você se sentiria bem se a gente fizesse as coisas {X} hoje?",
            "O que ajudaria você a se sentir à vontade se a gente fizesse as coisas {X}?",
        ],
    },
    "zh": {
        9: [
            "今晚你希望我怎么带着你：{X}？",
            "如果我们这样继续：{X}，你会想让我停下来吗？",
            "今晚你希望我们怎么相处：{X}？",
        ],
        16: [
            "这次试试「{X}」这种方式，看看有什么不同。",
            "这一次，{X}——然后告诉我感觉如何。",
            "就算想快一点，也可以选择「{X}」这种方式。",
        ],
        24: [
            "关于你的{X}，有什么是你很难说出口的？",
            "关于你的{X}，你最希望我理解什么？",
            "关于你的{X}，有没有什么是你还没告诉我的？",
        ],
        25: [
            "关于你的{X}，怎样聊会让你觉得更自在？",
            "对你来说，你的{X}在我们的关系里意味着什么？",
            "关于你的{X}，有没有什么是你想和我分享的？",
        ],
        26: [
            "关于“{X}”，你希望我们做出什么承诺？",
            "关于“{X}”的约定会让你更安心吗？",
            "我们要怎样才能兑现关于“{X}”的承诺？",
        ],
        30: [
            "今晚你更想用哪种方式相处：{X}？",
            "如果今晚我们这样相处：{X}，你会觉得舒服吗？",
            "如果今晚我们这样相处：{X}，有什么能让你更安心？",
        ],
    },
    "zh_tw": {
        9: [
            "今晚你希望我怎麼帶著你：{X}？",
            "如果我們這樣繼續：{X}，你會想讓我停下來嗎？",
            "今晚你希望我們怎麼相處：{X}？",
        ],
        16: [
            "這次試試「{X}」這種方式，看看有什麼不同。",
            "這一次，{X}——然後告訴我感覺如何。",
            "就算想快一點，也可以選擇「{X}」這種方式。",
        ],
        24: [
            "關於你的{X}，有什麼是你很難說出口的？",
            "關於你的{X}，你最希望我理解什麼？",
            "關於你的{X}，有沒有什麼是你還沒告訴我的？",
        ],
        25: [
            "關於你的{X}，怎麼聊會讓你覺得更自在？",
            "對你來說，你的{X}在我們的關係裡意味著什麼？",
            "關於你的{X}，有沒有什麼是你想和我分享的？",
        ],
        26: [
            "關於「{X}」，你希望我們做出什麼承諾？",
            "關於「{X}」的約定會讓你更安心嗎？",
            "我們要怎樣才能履行關於「{X}」的承諾？",
        ],
        30: [
            "今晚你更想用哪種方式相處：{X}？",
            "如果今晚我們這樣相處：{X}，你會覺得舒服嗎？",
            "如果今晚我們這樣相處：{X}，有什麼能讓你更安心？",
        ],
    },
}

# ---------------------------------------------------------------------------
# 逐语言独立润色补充：
#   16 服装槽误配节奏句式、21 渴望槽人称颠倒、29 信号槽名词化错配、
#   以及西/葡性别化称呼与繁简串味。
# ---------------------------------------------------------------------------
BANKS["ko"]["crave_bare"] = [
    "네 손", "네 입술", "네 낮은 목소리", "네가 쳐다보는 것", "네 따뜻한 피부",
    "네 숨결", "네 손길", "네 가까움", "네 입술 끝",
]
ROTATION["ko"][21][4] = "crave_bare"
ROTATION["fr"][21][4] = "crave"

# ---------------------------------------------------------------------------
# 韩语槽位形态修正：
#   韩语的助词（을/를、이/가、은/는、으로/로）取决于前词有无收音，因此
#   一批槽位不能同时充当主语、宾语和工具格。旧版把带助词的槽位直接塞进
#   需要裸名词或动词原形的句式，产生了「내 귓불을에」「내 내 손을으로」
#   「날 쳐다보는 한 다음」这类病句。
#   这里为韩语按家族提供形态自洽的槽位：身体部位一律用裸名词，由模板
#   携带助词，再由 correct_korean_particles() 按收音统一修正。
# ---------------------------------------------------------------------------
BANKS["ko"]["body_you_bare"] = [
    "귀", "목", "어깨", "턱", "쇄골", "볼", "관자놀이", "손등", "손목",
]
BANKS["ko"]["body_me_bare"] = [
    "손", "입술", "가슴", "팔", "목", "어깨", "손가락", "허리", "등",
]
# 动作（-는 形）：用于「네가 {X} 동안」「…하고 있을 때」
BANKS["ko"]["signal_prog"] = [
    "나를 쳐다보는", "숨을 멈추는", "다가오는", "입술을 살짝 벌리는",
    "몸이 굳는", "몸이 풀리는", "손을 뻗는", "갑자기 굳어버리는", "내 이름을 부르는",
]
# 动作（-아/어 形）：用于「…해 주세요」「…하고 나서」
BANKS["ko"]["signal_conn"] = [
    "나를 쳐다보며", "숨을 멈추며", "다가오며", "입술을 살짝 벌리며",
    "몸을 굳히며", "몸을 풀며", "손을 뻗으며", "갑자기 멈추며", "내 이름을 부르며",
]
# 触碰动作（纯名词）：韩语名词化「~하는 것」无法直接接动词，因此这里
# 只保留可作主语/宾语的名词短语。
BANKS["ko"]["touch_nom"] = [
    "천천한 키스", "오래 머무는 손길", "살짝 깨무는 이빨",
    "손끝으로 더듬는 손끝", "따뜻한 포옹", "낮은 속삭임",
    "깊이 마주치는 시선", "살짝 닿는 입술", "꽉 잡아주는 손",
]
# 耳语动作（-는 形）：用于「내가 {X} 때」
BANKS["ko"]["whisper_prog"] = [
    "네 이름을 부르는", "네 귀에 키스하는", "네 피부에 숨 쉬는",
    "네 턱을 그리는", "네 손을 잡는", "네 머리를 쓸어 넘기는",
    "네가 내 거라고 말하는", "가지 말라고 하는", "허락을 구하는",
]
# 耳语动作（-아/어 形）：用于「지금 {X}.」「{X} 하고 나서」
BANKS["ko"]["whisper_conn"] = [
    "네 이름을 불러", "네 귀에 키스해", "네 피부에 숨 쉬어",
    "네 턱을 그려", "네 손을 잡아", "네 머리를 쓸어 넘겨",
    "네가 내 거라고 말해", "가지 말라고 해", "허락을 구해",
]

# 韩语各家族的槽位改写（按家族逐条指定形态）
KO_FAMILY_BANKS = {
    0: "body_you_bare",      # 내가 네 {X} — 宾格
    5: "whisper_prog",       # 내가 {X} 때 — 进行形
    6: "signal_prog",        # 네가 {X} — 进行形
    7: "body_me_bare",       # 내 {X} — 宾格/工具格
    8: "touch_nom",          # {X} — 名词化
    13: "body_you_bare",     # 네 {X} — 宾格
    14: "whisper_conn",      # {X} — 连接形
    15: "signal_conn",       # 말 없이 {X} — 连接形
    18: "body_me_bare",      # {X} 잡고 — 宾格
    20: "touch_nom",         # {X} — 名词化
    22: "body_you_bare",     # 네 {X} — 宾格
    23: "whisper_conn",      # {X} — 连接形
    29: "signal_prog",       # 네가 {X} — 进行形
    28: "touch_nom",         # {X} — 纯名词
}
for _fam, _bank in KO_FAMILY_BANKS.items():
    ROTATION["ko"][_fam][4] = _bank

V3_EXTRA_REPAIRS = {
    "en": {
        16: [
            "Touch the {X} first, then tell me how it feels.",
            "This time, start with the {X} and take your time.",
            "If you want to rush, pause at the {X} instead.",
        ],
        21: [
            "Tell me out loud: what I want most is {X}.",
            "Say it: tonight I'm craving {X}.",
            "Say it out loud: {X} — that's what I can't stop thinking about tonight.",
        ],
        29: [
            "When you {X}, what do you want me to know?",
            "Do it again — {X} — and tell me what it means.",
            "Do you realise what you give away when you {X}?",
        ],
    },
    "zh": {
        16: [
            "先碰碰{X}，再告诉我那是什么感觉。",
            "这一次，从{X}开始，慢慢来。",
            "如果想快一点，先在{X}那里停一下。",
        ],
        21: [
            "说出口吧：我最想要的是{X}。",
            "今晚我最惦记的，是{X}。",
            "我是不是已经把想要{X}写在脸上了？",
        ],
        29: [
            "你{X}的时候，是不是也在告诉我你想要我？",
            "你{X}，我会知道你想要我吗？",
            "你{X}的那一刻，算不算一种无声的告白？",
        ],
        31: [
            "当你有{X}的感觉时，希望我怎么做？",
            "如果我感觉到{X}，你会让我帮忙吗？",
            "哪一种{X}是你想让我们共享的？",
        ],
    },
    "zh_tw": {
        16: [
            "先碰碰{X}，再告訴我那是什麼感覺。",
            "這一次，從{X}開始，慢慢來。",
            "如果想快一點，先在{X}那裡停一下。",
        ],
        21: [
            "說出口吧：我最想要的是{X}。",
            "今晚我最惦記的，是{X}。",
            "我是不是已經把想要{X}寫在臉上了？",
        ],
        29: [
            "你{X}的時候，是不是也在告訴我你想要我？",
            "你{X}，我會知道你想要我嗎？",
            "你{X}的那一刻，算不算一種無聲的告白？",
        ],
    },
    "ja": {
        16: [
            "まず{X}に触れて、感じたことを教えて。",
            "今度は{X}から始めて、ゆっくり進めて。",
            "急ぎたければ、{X}のところで一度止まって。",
        ],
        21: [
            "声に出して言って：一番欲しいのは{X}だと。",
            "今夜いちばん求めているのは{X}。",
            "僕が{X}を欲しがっているの、伝わってる？",
        ],
        29: [
            "{X}とき、それが『欲しい』のサインだと気づいて？",
            "{X}のが、いちばん率直な告げ方だったりする？",
            "{X}——その仕草で、僕に何を伝えたい？",
        ],
    },
    "ko": {
        16: [
            "먼저 {X} 만져보고 느낌을 말해줘.",
            "이번엔 {X} 천천히 풀어줘.",
            "서두르고 싶으면 {X} 만진 채로 잠시 멈춰줘.",
        ],
        21: [
            "소리 내어 말해: 내가 제일 원하는 건 {X}.",
            "오늘 밤 내가 가장 바라는 건 {X}.",
            "{X} 얼마나 원하는지 너도 알아?",
        ],
    },
    "es": {
        1: [
            "¿Qué tiene {X} que te hace quererme más cerca?",
            "Responde con honestidad: ¿piensas en {X} cuando estamos lejos?",
            "¿Qué quieres más esta noche: {X}?",
        ],
        16: [
            "Toca {X} primero y dime cómo se siente.",
            "Esta vez, empieza por {X} sin prisa.",
            "Si quieres apresurarte, detente un momento en {X}.",
        ],
        21: [
            "Dilo en voz alta: lo que más quiero es {X}.",
            "Di que esta noche deseo {X}.",
            "¿Notas cuánto quiero {X} esta noche?",
        ],
        29: [
            "Cuando {X}, ¿qué quieres que sepa?",
            "Vuelve a hacerlo: {X}, y dime qué significa.",
            "¿Te das cuenta de lo que delatas cuando {X}?",
        ],
    },
    "pt": {
        1: [
            "O que você sente em {X} que te faz querer ficar mais perto de mim?",
            "Sinceramente: você pensa em {X} quando estamos longe?",
            "Hoje à noite, o que você mais quer: {X}?",
        ],
        16: [
            "Toque {X} primeiro e me diga como é.",
            "Desta vez, toque {X} sem pressa e conte como se sente.",
            "Se quiser apressar, segure {X} por um instante.",
        ],
        21: [
            "Diga em voz alta: o que mais quero é {X}.",
            "Diga que hoje à noite desejo {X}.",
            "Você percebe o quanto quero {X} hoje?",
        ],
        29: [
            "Quando você {X}, o que quer que eu saiba?",
            "De novo: {X}, e me diga o que isso significa.",
            "Você percebe o que entrega quando {X}?",
        ],
    },
}

for _lang, _families in V3_EXTRA_REPAIRS.items():
    V3_TEMPLATE_REPAIRS.setdefault(_lang, {}).update(_families)

for _lang, _families in V3_TEMPLATE_REPAIRS.items():
    for _family_index, _templates in _families.items():
        _original_templates = ROTATION[_lang][_family_index][5]
        if len(_templates) != len(_original_templates):
            raise ValueError(
                f"v3 template repair shape mismatch: {_lang} family {_family_index}"
            )
        if any(template.count("{X}") != 1 for template in _templates):
            raise ValueError(
                f"v3 template repair must contain one slot: {_lang} family {_family_index}"
            )
        ROTATION[_lang][_family_index][5] = _templates
