package com.velvet.couplesgame.ui.props;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.velvet.couplesgame.core.engine.ConsentFilter;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.PropChallengeDto;
import com.velvet.couplesgame.data.local.entity.BoundaryRuleEntity;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;
import org.junit.Test;

public class CustomPropQuestionGeneratorTest {

    @Test
    public void catalogHasThirtyTwoPresetsWithUniqueKeys() {
        assertEquals(32, PropCatalog.ALL_PRESETS.size());
        assertEquals(32, PropCatalog.ALL_KEYS.size());
        assertEquals(7, PropCatalog.CORE_KEYS.size());
        Set<String> unique = new HashSet<>(PropCatalog.ALL_KEYS);
        assertEquals(32, unique.size());
        assertNotNull(PropCatalog.find("candle"));
        assertNotNull(PropCatalog.fallbackLabel("silk_scarf"));
    }

    @Test
    public void arbitraryUserPropAlwaysProducesMatchingQuestions() {
        CustomPropQuestionGenerator generator = new CustomPropQuestionGenerator(new Random(7));
        List<PropChallengeDto> result = generator.generate("custom:丝巾", "丝巾", null, null, 4);

        assertFalse("User props must yield questions", result.isEmpty());
        assertEquals(6, result.size());
        for (PropChallengeDto dto : result) {
            assertEquals("custom:丝巾", dto.propKey);
            assertTrue("Question must mention the prop", dto.text.contains("丝巾"));
            assertNotNull(dto.id);
            assertTrue(dto.tier >= 1 && dto.tier <= 4);
        }
        Set<String> texts = new HashSet<>();
        for (PropChallengeDto dto : result) texts.add(dto.text);
        assertEquals(6, texts.size());
    }

    @Test
    public void everyExtendedPresetHasItsOwnQuestions() {
        CustomPropQuestionGenerator generator = new CustomPropQuestionGenerator(new Random(11));
        for (int i = PropCatalog.CORE_KEYS.size(); i < PropCatalog.ALL_PRESETS.size(); i++) {
            PropCatalog.Prop preset = PropCatalog.ALL_PRESETS.get(i);
            List<PropChallengeDto> questions = generator.generate(
                    preset.key, preset.fallbackLabel, null, null, 4);
            assertFalse(preset.key + " must have questions", questions.isEmpty());
            for (PropChallengeDto dto : questions) {
                assertEquals(preset.key, dto.propKey);
                assertTrue(dto.text.contains(preset.fallbackLabel));
            }
        }
    }

    @Test
    public void consentHardNoStillFiltersCustomQuestions() {
        ConsentFilter filter = new ConsentFilter();
        filter.replaceRules(Collections.singletonList(
                new BoundaryRuleEntity("deep_talk", "HARD_NO", "HARD_NO")));

        CustomPropQuestionGenerator generator = new CustomPropQuestionGenerator(new Random(3));
        List<PropChallengeDto> blocked = generator.generate("custom:x", "X", null, filter, 4);
        for (PropChallengeDto dto : blocked) {
            assertFalse(dto.tags.contains("deep_talk"));
        }
        assertFalse(blocked.isEmpty());
    }

    @Test
    public void engineDrawsCustomPropQuestionsAfterMerge() {
        CustomPropQuestionGenerator generator = new CustomPropQuestionGenerator(new Random(5));
        PropLabEngine engine = new PropLabEngine(new Random(9));
        String key = "custom:暖手宝";
        engine.selectProp(key);
        engine.addChallenges(generator.generate(key, "暖手宝", null, null, 4));

        assertTrue(engine.availableChallengeCount() > 0);
        PropChallengeDto drawn = engine.drawNextChallenge();
        assertNotNull(drawn);
        assertEquals(key, drawn.propKey);
        assertTrue(drawn.text.contains("暖手宝"));

        engine.deselectProp(key);
        assertEquals(0, engine.availableChallengeCount());
    }
}
