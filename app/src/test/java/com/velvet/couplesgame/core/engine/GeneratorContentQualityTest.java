package com.velvet.couplesgame.core.engine;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.google.gson.Gson;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.GeneratorBundleDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizQuestionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizRootDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.SimplePromptDto;
import com.velvet.couplesgame.core.model.TaskCard;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.Test;

public class GeneratorContentQualityTest {
    private static final String[] LANGS = {"en", "zh", "zh_tw", "ja", "ko", "es", "pt"};
    private static final String ASSET_ROOT = "src/main/assets/content/";
    private static final Gson GSON = new Gson();
    private static final Pattern SLOT = Pattern.compile("\\{([a-zA-Z0-9_]+)\\}");

    @Test
    public void allLocalizedTemplatesUseNonEmptyTypedSlots() throws IOException {
        for (String lang : LANGS) {
            GeneratorBundleDto bundle = loadBundle(lang);
            assertNotNull(lang + ": templates missing", bundle.templates);
            assertFalse(lang + ": no reviewed templates", bundle.templates.isEmpty());
            assertNotNull(lang + ": slot catalog missing", bundle.slots);

            for (var template : bundle.templates) {
                assertDeclaredSlotsResolve(lang, template.id, template.pattern, bundle);
            }
            for (var entry : bundle.modeTemplates.entrySet()) {
                for (var template : entry.getValue()) {
                    assertDeclaredSlotsResolve(lang, template.id, template.pattern, bundle);
                    assertDeclaredSlotsResolve(lang, template.id, template.title, bundle);
                    assertDeclaredSlotsResolve(lang, template.id, template.secondaryPattern, bundle);
                }
            }
        }
    }

    @Test
    public void proceduralCardsOnlyComeFromReviewedFullSentenceTemplates() throws IOException {
        for (String lang : LANGS) {
            GeneratorBundleDto bundle = loadBundle(lang);
            Set<String> reviewedIds = new HashSet<>();
            for (var template : bundle.templates) {
                reviewedIds.add(template.id);
            }

            ProceduralTaskGenerator generator =
                    new ProceduralTaskGenerator(null, new Random(42L));
            for (int i = 0; i < 30; i++) {
                TaskCard card = generator.generateFromBundle(bundle, 4, null, null);
                assertNotNull(lang + ": generated card missing", card);
                assertFalse(lang + ": generated card is blank", card.text.trim().isEmpty());
                assertFalse(lang + ": unresolved slot in generated card",
                        card.text.contains("{") || card.text.contains("}"));

                boolean cameFromReviewedTemplate = false;
                for (String templateId : reviewedIds) {
                    if (card.id.startsWith("proc_" + templateId + "_")) {
                        cameFromReviewedTemplate = true;
                        break;
                    }
                }
                assertTrue(lang + ": card did not come from a reviewed template: " + card.id,
                        cameFromReviewedTemplate);
            }
        }
    }

    @Test
    public void modePromptsOnlyComeFromReviewedModeTemplates() throws IOException {
        for (String lang : LANGS) {
            GeneratorBundleDto bundle = loadBundle(lang);
            Set<String> reviewedIds = new HashSet<>();
            for (var template : bundle.modeTemplates.get("bomb")) {
                reviewedIds.add(template.id);
            }
            assertFalse(lang + ": no reviewed bomb templates", reviewedIds.isEmpty());

            List<SimplePromptDto> prompts = new ModePromptSynthesizer(new Random(42L))
                    .synthesizeSimplePrompts(bundle, "bomb", null, 4, 20);
            assertFalse(lang + ": no bomb prompts synthesized", prompts.isEmpty());
            for (SimplePromptDto prompt : prompts) {
                boolean cameFromReviewedTemplate = false;
                for (String templateId : reviewedIds) {
                    if (prompt.id.startsWith("syn_bomb_" + templateId + "_")) {
                        cameFromReviewedTemplate = true;
                        break;
                    }
                }
                assertTrue(lang + ": bomb prompt did not come from reviewed content: " + prompt.id,
                        cameFromReviewedTemplate);
                assertFalse(lang + ": unresolved slot in bomb prompt",
                        prompt.text.contains("{") || prompt.text.contains("}"));
            }
        }
    }

    @Test
    public void localizedQuizQuestionsKeepCompleteUniqueOptionGroups() throws IOException {
        for (String lang : LANGS) {
            File file = new File(ASSET_ROOT + lang + "/couple_quiz.json");
            assertTrue(lang + ": couple quiz asset missing", file.isFile());
            String json = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
            QuizRootDto bank = GSON.fromJson(json, QuizRootDto.class);
            assertNotNull(lang + ": quiz bank missing", bank.questions);
            assertFalse(lang + ": quiz bank is empty", bank.questions.isEmpty());

            for (QuizQuestionDto question : bank.questions) {
                assertNotNull(lang + ": question missing", question);
                assertNotNull(lang + ": question prompt missing", question.prompt);
                assertFalse(lang + ": blank question prompt", question.prompt.trim().isEmpty());
                Matcher promptSlots = SLOT.matcher(question.prompt);
                while (promptSlots.find()) {
                    assertEquals(lang + ": unsupported placeholder in " + question.id,
                            "p1", promptSlots.group(1));
                }
                assertNotNull(lang + ": options missing for " + question.id, question.options);
                assertTrue(lang + ": question needs four options: " + question.id,
                        question.options.size() == 4);
                Set<String> uniqueOptions = new HashSet<>();
                for (String option : question.options) {
                    assertNotNull(lang + ": null option in " + question.id, option);
                    assertFalse(lang + ": blank option in " + question.id, option.trim().isEmpty());
                    assertTrue(lang + ": duplicate option in " + question.id,
                            uniqueOptions.add(option.trim().toLowerCase(java.util.Locale.ROOT)));
                }
            }
        }
    }

    @Test
    public void localizedQuizBanksAreDeduplicatedAndKeepTheCuratedExpansion() throws IOException {
        for (String lang : LANGS) {
            File file = new File(ASSET_ROOT + lang + "/couple_quiz.json");
            String json = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
            QuizRootDto bank = GSON.fromJson(json, QuizRootDto.class);
            assertEquals(lang + ": unexpected curated question count", 200, bank.questions.size());

            Set<String> ids = new HashSet<>();
            Set<String> optionGroups = new HashSet<>();
            Set<String> expansionPrompts = new HashSet<>();
            int curatedCount = 0;
            int affectionBoundaryCount = 0;
            int expansionCount = 0;
            int retainedScenarioCount = 0;
            for (QuizQuestionDto question : bank.questions) {
                assertTrue(lang + ": duplicate question id", ids.add(question.id));
                if (question.id.startsWith("curated_qz_")) {
                    curatedCount++;
                    if (question.id.matches("curated_qz_(3[4-9]|4[0-5])")) {
                        affectionBoundaryCount++;
                        assertTrue(lang + ": new question must use the player-name slot",
                                question.prompt.contains("{p1}"));
                    }
                    if (question.id.matches("curated_qz_(09[5-9]|1\\d\\d|200)")) {
                        expansionCount++;
                        assertTrue(lang + ": expanded question must use the player-name slot",
                                question.prompt.contains("{p1}"));
                        assertTrue(lang + ": duplicate expanded question prompt",
                                expansionPrompts.add(
                                        question.prompt.trim().toLowerCase(Locale.ROOT)));
                    }
                }
                if (question.id.startsWith("qz_v21_")) retainedScenarioCount++;
                assertFalse(lang + ": old generated quiz prompt remains",
                        question.id.startsWith("qz_v2_") || question.id.startsWith("ai_qz_"));

                List<String> sortedOptions = new ArrayList<>(question.options);
                for (int i = 0; i < sortedOptions.size(); i++) {
                    sortedOptions.set(i, sortedOptions.get(i).trim().toLowerCase(Locale.ROOT));
                    assertFalse(lang + ": answer option contains an unresolved placeholder",
                            SLOT.matcher(sortedOptions.get(i)).find());
                }
                Collections.sort(sortedOptions);
                assertTrue(lang + ": duplicate question/answer group",
                        optionGroups.add(String.join("\u001f", sortedOptions)));
            }
            assertEquals(lang + ": expected 151 original questions", 151, curatedCount);
            assertEquals(lang + ": expected 12 new affection/boundary questions",
                    12, affectionBoundaryCount);
            assertEquals(lang + ": expected 106 questions in the expansion",
                    106, expansionCount);
            assertEquals(lang + ": repeated scenario block was not deduplicated",
                    24, retainedScenarioCount);
        }
    }

    @Test
    public void originalPilotAddsQuestionsAndTemplatesAcrossAllLocalesAndModes()
            throws IOException {
        String[] modes = {
                "scratch", "bomb", "heartbeat", "blackjack", "auction", "desire_match",
                "props", "connect4", "ladder", "bodymap_normal", "bodymap_hot", "nhie",
                "foreplay", "roleplay", "positions"
        };
        for (String lang : LANGS) {
            File quizFile = new File(ASSET_ROOT + lang + "/couple_quiz.json");
            String quizJson = new String(Files.readAllBytes(quizFile.toPath()),
                    StandardCharsets.UTF_8);
            QuizRootDto quiz = GSON.fromJson(quizJson, QuizRootDto.class);
            int pilotQuestions = 0;
            Set<String> pilotQuestionIds = new HashSet<>();
            for (QuizQuestionDto question : quiz.questions) {
                if (question.id != null && question.id.startsWith("pilot_qz_")) {
                    pilotQuestions++;
                    assertTrue(lang + ": duplicate pilot question id",
                            pilotQuestionIds.add(question.id));
                    assertNotNull(lang + ": pilot question options missing", question.options);
                    assertEquals(lang + ": pilot question must retain its four options",
                            4, question.options.size());
                }
            }
            assertEquals(lang + ": expected five original pilot questions", 5, pilotQuestions);

            GeneratorBundleDto bundle = loadBundle(lang);
            assertDeclaredSlotsResolve(lang, "pilot_bodymap_normal",
                    bundle.modeTemplates.get("bodymap_normal").get(
                            bundle.modeTemplates.get("bodymap_normal").size() - 1).pattern,
                    bundle);
            assertDeclaredSlotsResolve(lang, "pilot_bodymap_hot",
                    bundle.modeTemplates.get("bodymap_hot").get(
                            bundle.modeTemplates.get("bodymap_hot").size() - 1).pattern,
                    bundle);
            for (String mode : modes) {
                int pilotTemplates = 0;
                for (var template : bundle.modeTemplates.get(mode)) {
                    if (template.id != null && template.id.startsWith("pilot_")) {
                        pilotTemplates++;
                    }
                }
                assertEquals(lang + "/" + mode + ": expected one original pilot template",
                        1, pilotTemplates);
            }
        }
    }

    @Test
    public void previouslyBrokenLocalizedPromptsStayCorrected() throws IOException {
        assertCopyDoesNotContain("en", "generator_templates.json", "If you both agree beforehand, Have");
        assertCopyDoesNotContain("zh", "generator_templates.json", "把手愿意的话就");
        assertCopyDoesNotContain("zh_tw", "generator_templates.json", "讓你更深陷");
        assertCopyDoesNotContain("es", "generator_templates.json", "de antemano, Pide");
        assertCopyDoesNotContain("es", "generator_templates.json", "Fingid ser desconocidos");
        assertCopyDoesNotContain("pt", "generator_templates.json", "de antemão, Peça");
    }

    private static GeneratorBundleDto loadBundle(String lang) throws IOException {
        File file = new File(ASSET_ROOT + lang + "/generator_templates.json");
        assertTrue(lang + ": generator asset missing", file.isFile());
        String json = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        return GSON.fromJson(json, GeneratorBundleDto.class);
    }

    private static void assertCopyDoesNotContain(String lang, String fileName, String phrase)
            throws IOException {
        File file = new File(ASSET_ROOT + lang + "/" + fileName);
        assertTrue(lang + ": asset missing", file.isFile());
        String text = new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8);
        assertFalse(lang + ": old malformed copy found: " + phrase, text.contains(phrase));
    }

    private static void assertDeclaredSlotsResolve(String lang, String templateId, String text,
                                                   GeneratorBundleDto bundle) {
        if (text == null) return;
        Matcher matcher = SLOT.matcher(text);
        while (matcher.find()) {
            String slot = matcher.group(1);
            if ("zone".equals(slot) || "prop".equals(slot)) continue;
            List<String> values = bundle.slots.get(slot);
            assertNotNull(lang + "/" + templateId + ": undeclared slot {" + slot + "}", values);
            assertFalse(lang + "/" + templateId + ": empty slot {" + slot + "}", values.isEmpty());
            for (String value : values) {
                assertNotNull(lang + "/" + templateId + ": null value in {" + slot + "}", value);
                assertFalse(lang + "/" + templateId + ": blank value in {" + slot + "}",
                        value.trim().isEmpty());
            }
        }
    }
}
