import unittest

from build_quiz_pipeline import (
    LOCALES,
    ZH_TW_SIMPLIFIED_RE,
    build_source_items,
    passes_quality_gate,
)
from open_source_bank import SOURCE_ITEMS


class QuizLanguageQualityTest(unittest.TestCase):
    def test_all_curated_source_questions_pass_language_quality_gate(self):
        bundles, rejected = build_source_items()

        self.assertEqual(0, rejected)
        self.assertEqual(len(SOURCE_ITEMS), len(bundles["en"]))
        for lang in LOCALES:
            self.assertEqual(len(SOURCE_ITEMS), len(bundles[lang]))

    def test_valid_japanese_portuguese_and_spanish_phrasing_is_not_rejected(self):
        prompts = {
            "en": "Which option would {p1} choose?",
            "zh": "你最喜欢哪种选择？",
            "zh_tw": "你最喜歡哪種選擇？",
            "ja": "これまでで一番うれしかった贈り物は？",
            "ko": "{p1}에게 가장 마음에 드는 선택은 무엇인가요?",
            "pt_br": "Quando estou longe, o que te faz sentir perto de mim?",
            "es": "Cuando estoy lejos, ¿qué te hace sentir cerca de mí?",
        }
        options = {
            "en": ["Choice A", "Choice B", "Choice C", "Choice D"],
            "zh": ["选项甲", "选项乙", "选项丙", "选项丁"],
            "zh_tw": ["選項甲", "選項乙", "選項丙", "選項丁"],
            "ja": ["選択肢A", "選択肢B", "選択肢C", "選択肢D"],
            "ko": ["선택지 A", "선택지 B", "선택지 C", "선택지 D"],
            "pt_br": ["Opção A", "Opção B", "Opção C", "Opção D"],
            "es": ["Opción A", "Opción B", "Opción C", "Opción D"],
        }

        self.assertTrue(passes_quality_gate(prompts, options))

    def test_portuguese_characters_are_rejected_in_spanish(self):
        prompts = {
            "en": "Which option would {p1} choose?",
            "zh": "你最喜欢哪种选择？",
            "zh_tw": "你最喜歡哪種選擇？",
            "ja": "どれを選びますか？",
            "ko": "{p1}에게 가장 마음에 드는 선택은 무엇인가요?",
            "pt_br": "Qual opção você escolheria?",
            "es": "¿Qué significa confiança para ti?",
        }
        options = {
            lang: ["Choice A", "Choice B", "Choice C", "Choice D"]
            for lang in LOCALES
        }

        self.assertFalse(passes_quality_gate(prompts, options))

    def test_shared_traditional_chinese_character_is_not_flagged(self):
        self.assertIsNone(ZH_TW_SIMPLIFIED_RE.search("那天一起散步"))


if __name__ == "__main__":
    unittest.main()
