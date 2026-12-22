#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Repair the generator_templates layer.

This layer had never been audited. Reading it against the Chinese showed
that several slot pools mixed two different grammatical kinds, so the
pattern produced a broken sentence:

  只准用先用手背轻擦再换滚烫嘴唇缓慢拨开或褪去...
  只准用{tease_tool}...          - tease_tool must be one tool, but three
                                   of its values were whole clauses
  紧接着在露出的臀线与胯骨流连绵长的吻
  紧接着在露出的{explore_end}...   - "在" needs a verb phrase after it

The fix is to give each slot a contract and hold every value to it:

  tease_tool     one tool, usable after 用
  sensory_item   one object, usable after 用
  constraint     a rule, usable after 保持 / 全程 / 一边 / 在…的同时
  action_gentle  a transitive verb phrase
  action_bold    a transitive verb phrase
  restraint_pose a pose
  whisper_topic  something you can actually say out loud
  touch_contrast a contrast method, usable after 用「…」
  intimate_pose  a pose

and to repair the patterns that could not carry any value of their slot.
"""
import io
import json
import sys

# --- the slot contracts ---------------------------------------------------
SLOTS_ZH = {
    "tease_tool": [
        "极慢的指尖", "温热的唇瓣与牙齿", "掌心的温度",
        "一缕灼热吐息", "伴侣自己的手", "轻颤的指尖",
    ],
    "sensory_item": [
        "一枚正在融化的冰块", "搓热的香薰精油", "柔软羽毛或丝巾",
        "一滴冰镇微醺酒液", "一滴蜂蜜或甜酒", "冰凉的玻璃杯边缘",
        "一小片温热的湿毛巾",
    ],
    "constraint": [
        "你随时可以喊停", "对方说停就立刻停下", "全程保持眼神接触",
        "每一步都先问过对方",
    ],
    "action_gentle": [
        "用指尖轻柔抚过", "落下一个绵长湿润的慢吻", "用温热掌心慢慢揉捏",
        "像羽毛一样轻划过", "凑近吹拂灼热气音", "用唇瓣反复摩挲",
        "用鼻尖轻轻蹭过", "用温热嘴唇细碎点吻", "用指腹打着圈轻抚",
        "贴近皮肤缓缓吹拂暖气", "用唇瓣极轻地厮磨",
        "十指轻柔梳过并贴近轻吻",
    ],
    "action_bold": [
        "指尖缓缓描摹", "轻轻抚过", "以掌心温柔包裹", "慢慢抚摸",
    ],
    "restraint_pose": [
        "并肩靠坐、彼此都放松下来的姿势", "背对背相拥的姿势",
        "面对面贴近的姿势", "额头相抵、闭眼不动的姿势",
    ],
    "whisper_topic": [
        "我其实很在意你的一举一动", "你笑的时候我会走神",
        "我从第一次见面就记住你了", "我其实比看起来更怕你走开",
        "你靠近我的时候，我会不自觉屏住呼吸", "我很喜欢你身上那种温度",
    ],
    "touch_contrast": [
        "先冰凉后滚烫", "先隔着一层薄纱再直接触碰", "先轻轻再慢慢加重",
        "从指尖一路移到掌心",
    ],
    "intimate_pose": [
        "面对面贴近坐着的姿势", "半仰在床边的姿势",
        "在卧室墙边轻轻相依的姿态", "闭眼平躺交出掌控权的姿势",
        "在床上膝盖相抵面对面跪坐", "垫着枕头微微弓背的姿势",
        "站在镜子前背后相拥的姿势",
    ],
}

# --- the patterns that could not carry their slot --------------------------
PATTERNS_ZH = {
    4: "放慢呼吸，极温柔地{action_gentle}对方{safe_zone}，持续 {duration} 秒——{constraint}。  只剩我们，你说停就停。",
    12: "把温热的掌心探进对方衣摆内侧，轻轻从对方{explore_start}缓慢探索游走至{explore_end}，持续 {duration} 秒——{constraint}。  只剩我们，你说停就停。",
    15: "只准用{tease_tool}缓慢拨开或褪去对方的{garment_piece}，紧接着在露出的{explore_end}上流连一个绵长的吻，持续 {duration} 秒。  别的事放一边，随时可以停。",
    31: "放慢时间：花 {duration} 秒一边{constraint}，一边从{explore_start}一路{action_gentle}{safe_zone}。",
    35: "只用{tease_tool}缓慢褪开或移开{garment_piece}，再花 {duration} 秒探索对方的{explore_end}，规则：{tempo_rule}。  别的事放一边，随时可以停。",
    38: "专注地对视不必眨眼：花 {duration} 秒{action_bold}对方的{intimate_zone}——谁先移开目光就接受罚则：{playful_dare_twist}。  只剩我们，你说停就停。",
    40: "双方事先同意后，用{tease_tool}轻轻移开{garment_piece}，请对方摆出「{intimate_pose}」，再在{explore_end}周围{action_bold}，持续{duration}秒。任何一方都可以随时喊停。",
    41: "双方事先同意后，来一轮{duration}秒的感官游戏：蒙上眼，用{sensory_item}从{explore_start}慢慢移向{explore_end}，再在{explore_end}上{action_bold}。按照{tempo_rule}进行，任何时候都能停下。",
    47: "「乖，靠过来一点…」在{room_spot}停留 {duration} 秒，一边{constraint}，一边以最温柔的节奏{action_gentle}我的{safe_zone}。",
    48: "「闭上眼感受一下～」用「{touch_contrast}」轻抚我的{safe_zone} {duration} 秒，结束时低声说一句「{whisper_topic}」。",
    49: "「别急着躲我的眼睛哦…」{action_gentle}我的{safe_zone}，持续 {duration} 秒——{constraint}，再偷偷亲一口唇角。",
    # "在{timeframe}里" doubles the 里 when the slot already ends in it.
    1: "如果你愿意，就和伴侣十指紧扣，贴近耳边轻声说出在{timeframe}让你重新心动的两个瞬间。",
    24: "告诉对方在{timeframe}哪一个画面最让你心动，然后在对方的{safe_zone}印下两个慢动作轻吻。",
    44: "「别害羞，告诉我…」在{timeframe}，为什么你看到我靠近{room_spot}时会突然觉得{feeling}？",
}


def main():
    lang = sys.argv[1] if len(sys.argv) > 1 else "zh"
    path = f"app/src/main/assets/content/{lang}/generator_templates.json"
    data = json.load(open(path, encoding="utf-8"))

    if lang in ("zh", "zh_tw"):
        for key, values in SLOTS_ZH.items():
            if key in data["slots"]:
                data["slots"][key] = values
        for idx, pattern in PATTERNS_ZH.items():
            data["templates"][idx]["pattern"] = pattern

    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"{lang}: generator templates updated")


if __name__ == "__main__":
    main()
