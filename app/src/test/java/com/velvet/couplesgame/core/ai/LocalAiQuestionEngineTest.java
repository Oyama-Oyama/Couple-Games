package com.velvet.couplesgame.core.ai;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.google.gson.Gson;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.GeneratorBundleDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.ModeTemplateDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizQuestionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizRootDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.TemplateDto;
import com.velvet.couplesgame.core.engine.ProceduralTaskGenerator;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.Test;

/**
 * Verifies the offline generator works for every shipped language, stays on-topic,
 * contains no developer jargon, references only known slots and never repeats the corpus.
 */
public class LocalAiQuestionEngineTest {

    private static final String[] LANGS = {"en", "zh", "zh_tw", "ja", "ko", "es", "fr", "pt"};
    private static final String ASSET_ROOT = "src/main/assets/";
    private static final Gson GSON = new Gson();
    private static final Pattern SLOT = Pattern.compile("\\{([a-zA-Z0-9_]+)\\}");

    /** Representative technical vocabulary that must never leak into generated copy. */
    private static final List<String> DEV_TERMS = Arrays.asList(
            "系统", "系統", "模型", "参数", "參數", "配置", "设置", "設定", "生成", "算法", "演算法",
            "功能", "按钮", "按鈕", "点击", "點擊", "模板", "範本", "数据", "資料",
            "system", "model", "parameter", "config", "generate", "algorithm", "function",
            "click", "template", "dataset",
            "システム", "モデル", "アルゴリズム", "インターフェース",
            "시스템", "모델", "매개변수", "알고리즘", "기능",
            "sistema", "modelo", "parámetro", "generar", "algoritmo", "función",
            "système", "modèle", "générer", "algorithme", "fonction",
            "sistema", "modelo", "parâmetro", "gerar", "algoritmo", "função"
    );

    private static final LocalAiQuestionEngine.CorpusSource SOURCE = path -> {
        File file = new File(ASSET_ROOT + path);
        if (!file.exists()) return null;
        try {
            return new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        } catch (IOException ex) {
            return null;
        }
    };

    private static String readAsset(String path) {
        File file = new File(ASSET_ROOT + path);
        if (!file.exists()) return null;
        try {
            return new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        } catch (IOException ex) {
            return null;
        }
    }

    @Test
    public void generatesNaturalOnTopicCopyForEveryLanguage() throws IOException {
        StringBuilder report = new StringBuilder();
        for (String lang : LANGS) {
            String genJson = readAsset("content/" + lang + "/generator_templates.json");
            assertNotNull(lang + " generator_templates.json missing", genJson);
            GeneratorBundleDto raw = GSON.fromJson(genJson, GeneratorBundleDto.class);
            Set<String> knownSlots = new HashSet<>(raw.slots.keySet());

            LocalAiQuestionEngine engine = new LocalAiQuestionEngine(SOURCE);
            GeneratorBundleDto bundle = new GeneratorBundleDto();
            long startedNs = System.nanoTime();
            engine.enrich(bundle, lang);
            long elapsedMs = (System.nanoTime() - startedNs) / 1_000_000L;

            assertFalse(lang + ": no AI generic templates", bundle.templates.isEmpty());
            assertTrue(lang + ": too few AI generic templates (" + bundle.templates.size() + ")",
                    bundle.templates.size() >= 20);

            int aiModes = 0;
            List<String> allTexts = new ArrayList<>();
            for (TemplateDto t : bundle.templates) {
                allTexts.add(t.pattern);
            }
            for (var entry : bundle.modeTemplates.entrySet()) {
                if (entry.getValue() == null || entry.getValue().isEmpty()) continue;
                aiModes++;
                for (ModeTemplateDto m : entry.getValue()) {
                    allTexts.add(m.pattern);
                    if ("bodymap_normal".equals(entry.getKey())
                            || "bodymap_hot".equals(entry.getKey())) {
                        assertTrue(lang + ": bodymap variant lost {zone}: " + m.pattern,
                                m.pattern.contains("{zone}"));
                    }
                }
            }
            assertTrue(lang + ": only " + aiModes + " modes received AI variants", aiModes >= 4);

            for (String text : allTexts) {
                assertNoDeveloperTone(lang, text);
                assertOnlyKnownSlots(lang, text, knownSlots);
                assertFalse(lang + ": duplicate whitespace", text.contains("  "));
            }

            List<QuizQuestionDto> quiz = engine.generateQuizQuestions(lang, 40);
            assertTrue(lang + ": too few AI quiz questions (" + quiz.size() + ")", quiz.size() >= 10);
            Set<String> promptKeys = new HashSet<>();
            for (QuizQuestionDto q : quiz) {
                assertNotNull(lang + ": null prompt", q.prompt);
                assertTrue(lang + ": generated prompt lost {p1}: " + q.prompt,
                        q.prompt.contains("{p1}"));
                assertTrue(lang + ": generated prompt is not a question: " + q.prompt,
                        q.prompt.trim().endsWith("?") || q.prompt.trim().endsWith("？"));
                assertTrue(lang + ": prompt must be unique: " + q.prompt,
                        promptKeys.add(LocalTextModel.normalizeKey(q.prompt)));
                assertEquals(lang + ": quiz needs four options", 4, q.options.size());
                Set<String> optionKeys = new HashSet<>();
                for (String option : q.options) {
                    assertFalse(lang + ": blank option", option.trim().isEmpty());
                    assertTrue(lang + ": duplicate option '" + option + "'", optionKeys.add(
                            LocalTextModel.normalizeKey(option)));
                    assertNoDeveloperTone(lang, option);
                }
                assertNoDeveloperTone(lang, q.prompt);
            }

            report.append(lang)
                    .append(": generic=").append(bundle.templates.size())
                    .append(", modes=").append(aiModes)
                    .append(", quiz=").append(quiz.size())
                    .append(", firstBuildMs=").append(elapsedMs)
                    .append('\n');
            int samples = Math.min(3, bundle.templates.size());
            for (int i = 0; i < samples; i++) {
                report.append("   ~ ").append(bundle.templates.get(i).pattern).append('\n');
            }
            for (int i = 0; i < Math.min(2, quiz.size()); i++) {
                report.append("   ? ").append(quiz.get(i).prompt)
                        .append(" => ").append(quiz.get(i).options).append('\n');
            }
            int modeSamples = 0;
            for (var entry : bundle.modeTemplates.entrySet()) {
                if (entry.getValue() == null || entry.getValue().isEmpty()) continue;
                if (modeSamples++ >= 3) break;
                report.append("   [").append(entry.getKey()).append("] ")
                        .append(entry.getValue().get(0).pattern).append('\n');
            }
        }
        File out = new File("build/ai_generation_report.txt");
        out.getParentFile().mkdirs();
        try (FileWriter writer = new FileWriter(out)) {
            writer.write(report.toString());
        }
    }

    @Test
    public void generationIsDeterministicAndIdempotent() {
        GeneratorBundleDto first = new GeneratorBundleDto();
        GeneratorBundleDto second = new GeneratorBundleDto();
        LocalAiQuestionEngine engine = new LocalAiQuestionEngine(SOURCE);
        engine.enrich(first, "zh");
        engine.enrich(second, "zh");
        engine.enrich(second, "zh"); // second enrich must not duplicate
        assertEquals(first.templates.size(), second.templates.size());
        assertEquals(first.templates.get(0).pattern, second.templates.get(0).pattern);
    }

    @Test
    public void quizPromptsNeverDuplicateTheCuratedBank() {
        String quizJson = readAsset("content/en/couple_quiz.json");
        QuizRootDto raw = GSON.fromJson(quizJson, QuizRootDto.class);
        Set<String> curated = new HashSet<>();
        for (QuizQuestionDto q : raw.questions) {
            curated.add(LocalTextModel.normalizeKey(q.prompt));
        }
        LocalAiQuestionEngine engine = new LocalAiQuestionEngine(SOURCE);
        GeneratorBundleDto bundle = new GeneratorBundleDto();
        engine.enrich(bundle, "en");
        for (QuizQuestionDto q : engine.generateQuizQuestions("en", 40)) {
            assertFalse("AI question duplicates curated prompt: " + q.prompt,
                    curated.contains(LocalTextModel.normalizeKey(q.prompt)));
        }
    }

    /**
     * Regression for the language-switch freeze: every locale switch used to rebuild the
     * on-device model with tens of thousands of {@code Pattern.compile} calls, which on
     * Android's ICU regex engine sat on the shared IO executor for minutes and left every
     * game mode blank. A rebuild must stay cheap and must never yield blank templates.
     */
    @Test(timeout = 120_000)
    public void languageSwitchRebuildsGeneratorBundleQuicklyAndNeverBlank() {
        LocalAiQuestionEngine engine = new LocalAiQuestionEngine(SOURCE);
        for (String lang : LANGS) {
            engine.clearCache();
            GeneratorBundleDto bundle = new GeneratorBundleDto();
            long startedNs = System.nanoTime();
            engine.enrich(bundle, lang);
            long elapsedMs = (System.nanoTime() - startedNs) / 1_000_000L;

            assertFalse(lang + ": generator bundle empty after language switch",
                    bundle.templates.isEmpty());
            for (TemplateDto template : bundle.templates) {
                assertNotNull(lang + ": null template", template);
                assertFalse(lang + ": blank template after language switch",
                        template.pattern == null || template.pattern.trim().isEmpty());
            }
            assertTrue(lang + ": generator bundle rebuild exceeded the time budget ("
                    + elapsedMs + "ms)", elapsedMs < 5_000L);
        }
    }

    @Test
    public void clearCacheForcesRebuildFromTheNewLocaleCorpus() {
        LocalAiQuestionEngine engine = new LocalAiQuestionEngine(SOURCE);
        GeneratorBundleDto first = new GeneratorBundleDto();
        engine.enrich(first, "zh");
        assertFalse(first.templates.isEmpty());

        engine.clearCache();
        GeneratorBundleDto second = new GeneratorBundleDto();
        engine.enrich(second, "en");
        assertFalse(second.templates.isEmpty());
        // The rebuild must use English corpus text, not a stale Chinese model.
        assertFalse("English rebuild reused the Chinese model",
                first.templates.get(0).pattern.equals(second.templates.get(0).pattern));
    }

    @Test
    public void proceduralDrawAfterLanguageSwitchReturnsRenderedCards() {
        LocalAiQuestionEngine engine = new LocalAiQuestionEngine(SOURCE);
        for (String lang : LANGS) {
            engine.clearCache();
            GeneratorBundleDto bundle = new GeneratorBundleDto();
            engine.enrich(bundle, lang);

            ProceduralTaskGenerator generator =
                    new ProceduralTaskGenerator(null, new java.util.Random(42L));
            for (int i = 0; i < 20; i++) {
                com.velvet.couplesgame.core.model.TaskCard card =
                        generator.generateFromBundle(bundle, 4, null, null);
                assertNotNull(lang + ": procedural draw returned null", card);
                assertFalse(lang + ": procedural draw returned blank text",
                        card.text == null || card.text.trim().isEmpty());
                assertFalse(lang + ": procedural draw still contains raw slots",
                        card.text.contains("{") || card.text.contains("}"));
            }
        }
    }

    private static void assertNoDeveloperTone(String lang, String text) {
        String lower = text.toLowerCase(Locale.ROOT);
        for (String term : DEV_TERMS) {
            if (lower.contains(term.toLowerCase(Locale.ROOT))) {
                throw new AssertionError(lang + ": developer jargon '" + term + "' in: " + text);
            }
        }
    }

    private static void assertOnlyKnownSlots(String lang, String text, Set<String> knownSlots) {
        Set<String> keys = new LinkedHashSet<>();
        Matcher matcher = SLOT.matcher(text);
        while (matcher.find()) keys.add(matcher.group(1));
        for (String key : keys) {
            if ("p1".equals(key) || "zone".equals(key) || "prop".equals(key)) continue;
            assertTrue(lang + ": unknown slot {" + key + "} in: " + text, knownSlots.contains(key));
        }
        assertFalse(lang + ": template has no slot: " + text, keys.isEmpty());
    }
}
