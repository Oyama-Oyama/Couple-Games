import unittest

from gen_closer_decks import LANGS, build_cards
from gen_v4_data import BANKS4, TEMPLATE_TAGS, slot_role_tags
from semantic_gate import check_template_matrix


class GeneratedDeckSemanticsTest(unittest.TestCase):
    def test_chinese_templates_only_use_compatible_slot_types(self):
        texts = {card["text"] for card in build_cards("zh")}

        rejected_examples = (
            "你的潮热，是不是应该先问过你？",
            "告诉我，为什么你的顾虑这么吸引我？",
            "你的轻抚有没有哪一面从没给别人看过？",
        )
        for text in rejected_examples:
            with self.subTest(text=text):
                self.assertNotIn(text, texts)

        self.assertIn("你的脖颈，是不是应该先问过你？", texts)
        self.assertIn("告诉我，为什么你的脖颈这么吸引我？", texts)
        self.assertIn("你的脖颈有没有哪一面从没给别人看过？", texts)

    def test_v4_templates_reject_incompatible_slots(self):
        texts = [card["text"] for card in build_cards("en")]
        rejected_fragments = (
            "Let me touch your kiss",
            "Rank your neck from",
            "Where would you like us to go with your neck",
            "what happens with your button",
            "Let me almost touch your kiss",
            "Use your secret to make me wait",
            "move closer to your collar,",
            "Mirror the way I touch your kiss",
            "Take your neck slowly",
            "Speed up with your collar",
            "Pause at your promise",
            "what about your secret would you miss",
            "In your fantasy, what do I do with your secret",
            "If I could focus on just one thing, would it be your wish?",
            "When I bring up your hold, what do you feel?",
            "When your tie makes you want more",
            "When your hold makes you want more",
            "When your promise makes you want more",
            "Tell me the story behind your bite.",
            "Tell me the story behind your whisper.",
            "Tell me the story behind your shiver.",
            "Tell me the story behind your skin.",
            "While I look at your kiss, would you stay close?",
            "What did you feel the first time I noticed your kiss?",
            "Show me your gaze and describe what you feel.",
        )
        for fragment in rejected_fragments:
            with self.subTest(fragment=fragment):
                self.assertFalse(any(fragment in text for text in texts))

        self.assertTrue(any("Let me touch your neck" in text for text in texts))
        self.assertTrue(any("Rank your kiss from" in text for text in texts))
        self.assertIn(
            "If I could focus on just one thing, would it be your neck?",
            texts,
        )
        self.assertIn(
            "When your kiss makes you want more, what do you say?",
            texts,
        )
        self.assertIn("Tell me the story behind your fear.", texts)
        self.assertIn("While I look at your neck, would you stay close?", texts)
        self.assertIn("While I look at your eyes, would you stay close?", texts)

    def test_reported_chinese_v4_slot_errors_stay_rejected(self):
        examples = {
            "zh": (
                "当我提起你的紧握",
                "当你的领结让你想要更多时",
                "当你的紧握让你想要更多时",
                "会是你的心愿吗",
                "你的轻咬背后有什么故事",
                "你的颤抖背后有什么故事",
                "你的皮肤背后有什么故事",
                "我看着你的亲吻时",
                "跟我讲讲，你的呼吸背后有什么故事",
                "给我看看你的凝视",
            ),
            "zh_tw": (
                "當我提起你的緊握",
                "當你的領結讓你想要更多時",
                "當你的緊握讓你想要更多時",
                "會是你的心願嗎",
                "你的輕咬背後有什麼故事",
                "你的顫抖背後有什麼故事",
                "你的皮膚背後有什麼故事",
                "我看著你的親吻時",
                "跟我講講，你的呼吸背後有什麼故事",
                "給我看看你的凝視",
            ),
        }
        for lang, fragments in examples.items():
            texts = [card["text"] for card in build_cards(lang)]
            for fragment in fragments:
                with self.subTest(lang=lang, fragment=fragment):
                    self.assertFalse(any(fragment in text for text in texts))

    def test_v4_slot_roles_are_aligned_and_reachable(self):
        baseline = {
            bank: slot_role_tags("en", bank)
            for bank in ("body_you", "body_me", "touch", "feeling",
                         "word", "clothing", "crave")
        }
        for lang in LANGS:
            with self.subTest(lang=lang):
                self.assertEqual(
                    {
                        bank: slot_role_tags(lang, bank)
                        for bank in baseline
                    },
                    baseline,
                )

        touch_roles = slot_role_tags("en", "touch")
        self.assertIn("TACTILE_ACTION", touch_roles[0])
        self.assertNotIn("TACTILE_ACTION", touch_roles[5])
        self.assertNotIn("TACTILE_ACTION", touch_roles[6])
        self.assertNotIn("DESIRE_SOURCE", touch_roles[11])
        self.assertIn("VISIBLE_GESTURE", touch_roles[6])
        self.assertNotIn("VISIBLE_GESTURE", TEMPLATE_TAGS[5][0])
        self.assertIn("VISIBLE_GESTURE", TEMPLATE_TAGS[1][2])
        self.assertNotIn("TACTILE_ACTION", TEMPLATE_TAGS[19][1])
        self.assertNotIn("WORD_THING", TEMPLATE_TAGS[0][1])
        self.assertNotIn("ACT", TEMPLATE_TAGS[3][2])
        self.assertNotIn("ACT", TEMPLATE_TAGS[7][0])
        self.assertIn("DESIRE_SOURCE", TEMPLATE_TAGS[14][1])
        self.assertNotIn("GARMENT", TEMPLATE_TAGS[14][1])
        self.assertEqual(check_template_matrix(), [])

    def test_portuguese_v4_slots_are_localized_and_gendered(self):
        texts = [card["text"] for card in build_cards("pt")]
        self.assertTrue(any("a sua lingerie" in text for text in texts))
        self.assertFalse(any("lace" in text.lower() for text in texts))
        self.assertIn("anseio", BANKS4["pt"]["word"])
        self.assertNotIn("ânsião", BANKS4["pt"]["word"])
        self.assertFalse(any("ânsião" in text.lower() for text in texts))

    def test_v3_regressions_are_removed(self):
        examples = {
            "en": (
                "Give me a fear as permission",
                "Agree on a fear we can both use to slow down",
                "Promise me every time",
                "is until you say stop how you want tonight to go",
            ),
            "zh": (
                "用一个顾虑当作许可",
                "约定一个我们都能用来放慢的顾虑",
                "答应我每一次",
                "慢慢地地带你走",
            ),
            "zh_tw": (
                "用一個顧慮當作許可",
                "約定一個我們都能用來放慢的顧慮",
                "答應我每一次",
                "慢慢地地帶你走",
            ),
        }
        for lang, fragments in examples.items():
            texts = [card["text"] for card in build_cards(lang)]
            for fragment in fragments:
                with self.subTest(lang=lang, fragment=fragment):
                    self.assertFalse(any(fragment in text for text in texts))

        english = {card["text"] for card in build_cards("en")}
        chinese = {card["text"] for card in build_cards("zh")}
        self.assertIn(
            "What would you like me to understand about your fear?",
            english,
        )
        self.assertIn("关于你的顾虑，你最希望我理解什么？", chinese)

    def test_v3_card_metadata_stays_aligned_across_locales(self):
        baseline = build_cards("en")
        baseline_metadata = [
            (card["id"], card["type"], card["tier"], card["tags"], card["durationSec"])
            for card in baseline
        ]
        for lang in LANGS:
            cards = build_cards(lang)
            metadata = [
                (card["id"], card["type"], card["tier"], card["tags"], card["durationSec"])
                for card in cards
            ]
            with self.subTest(lang=lang):
                self.assertEqual(metadata, baseline_metadata)


if __name__ == "__main__":
    unittest.main()
