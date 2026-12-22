package com.velvet.couplesgame.core.growth;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.google.gson.Gson;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.AssessmentOptionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.AssessmentQuestionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.BandDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.CourseDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.GrowthHubRootDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.GrowthSetDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.LessonDto;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashSet;
import java.util.Set;
import org.junit.Test;

/** Guarantees the 10+ growth sets stay structurally identical across all 7 supported languages. */
public class GrowthContentTest {

    private static final String[] LANGS = {"en", "zh", "zh_tw", "ja", "ko", "es", "pt"};
    private static final String ASSET_ROOT = "src/main/assets/content/";
    private static final int MIN_SETS = 10;

    private GrowthHubRootDto load(String lang) throws Exception {
        File file = new File(ASSET_ROOT + lang + "/growth_hub.json");
        assertTrue("missing asset " + file.getPath(), file.exists());
        try (InputStream is = new FileInputStream(file)) {
            InputStreamReader reader = new InputStreamReader(is, StandardCharsets.UTF_8);
            return new Gson().fromJson(reader, GrowthHubRootDto.class);
        }
    }

    @Test
    public void sharedAssessmentConfigIsIdenticalInEveryLanguage() throws Exception {
        Set<String> baselineDimensionIds = null;
        for (String lang : LANGS) {
            GrowthHubRootDto root = load(lang);
            assertNotNull("empty root for " + lang, root);
            assertEquals("version should be 2 in " + lang, 2, root.version);
            assertNotNull("missing options in " + lang, root.options);
            assertNotNull("missing dimensions in " + lang, root.dimensions);
            assertNotNull("missing bands in " + lang, root.bands);
            assertEquals("option count changed in " + lang, 4, root.options.size());
            assertEquals("dimension count changed in " + lang, 3, root.dimensions.size());
            assertEquals("band count changed in " + lang, 3, root.bands.size());

            for (AssessmentOptionDto option : root.options) {
                assertFalse("empty option label in " + lang, isBlank(option.label));
                assertTrue("option score out of range in " + lang,
                        option.score >= 0 && option.score <= 3);
            }

            int previousMin = -1;
            for (BandDto band : root.bands) {
                assertTrue("band min scores must ascend in " + lang,
                        band.minScore > previousMin);
                previousMin = band.minScore;
                assertFalse("empty band title in " + lang, isBlank(band.title));
                assertFalse("empty band body in " + lang, isBlank(band.body));
            }
            assertEquals("first band must start at 0 in " + lang,
                    0, root.bands.get(0).minScore);

            Set<String> dimensionIds = new LinkedHashSet<>();
            for (int i = 0; i < root.dimensions.size(); i++) {
                String id = root.dimensions.get(i).id;
                dimensionIds.add(id);
                assertFalse("empty dimension label in " + lang,
                        isBlank(root.dimensions.get(i).label));
            }
            if (baselineDimensionIds == null) {
                baselineDimensionIds = dimensionIds;
            } else {
                assertEquals("dimension ids differ in " + lang,
                        baselineDimensionIds, dimensionIds);
            }
        }
    }

    @Test
    public void everyLanguageHasAtLeastTenCompleteSets() throws Exception {
        Set<String> baselineSetIds = null;
        Set<String> baselineQuestionIds = null;
        Set<String> baselineCourseIds = null;
        Set<String> baselineLessonIds = null;

        for (String lang : LANGS) {
            GrowthHubRootDto root = load(lang);
            assertNotNull("missing sets in " + lang, root.sets);
            assertTrue("need at least " + MIN_SETS + " sets in " + lang,
                    root.sets.size() >= MIN_SETS);

            Set<String> setIds = new LinkedHashSet<>();
            Set<String> questionIds = new LinkedHashSet<>();
            Set<String> courseIds = new LinkedHashSet<>();
            Set<String> lessonIds = new LinkedHashSet<>();

            for (GrowthSetDto set : root.sets) {
                assertNotNull("null set in " + lang, set);
                assertFalse("empty set id in " + lang, isBlank(set.id));
                assertFalse("empty set title in " + lang, isBlank(set.title));
                assertFalse("empty set subtitle in " + lang, isBlank(set.subtitle));
                assertFalse("empty set intro in " + lang, isBlank(set.intro));
                assertTrue("duplicate set id " + set.id + " in " + lang,
                        setIds.add(set.id));

                assertNotNull("missing questions in " + set.id + " (" + lang + ")",
                        set.questions);
                assertEquals("every set needs 6 questions in " + set.id + " (" + lang + ")",
                        6, set.questions.size());
                for (AssessmentQuestionDto question : set.questions) {
                    assertFalse("empty question id in " + lang, isBlank(question.id));
                    assertFalse("empty question text in " + lang, isBlank(question.text));
                    assertFalse("question " + question.id + " must have a dimension in " + lang,
                            isBlank(question.dimension));
                    assertTrue("duplicate question id " + question.id + " in " + lang,
                            questionIds.add(question.id));
                }
                for (String dimensionId : baselineDimensionIds(root)) {
                    int count = 0;
                    for (AssessmentQuestionDto question : set.questions) {
                        if (dimensionId.equals(question.dimension)) count++;
                    }
                    assertEquals("dimension " + dimensionId + " needs 2 questions in "
                            + set.id + " (" + lang + ")", 2, count);
                }

                assertNotNull("missing courses in " + set.id + " (" + lang + ")",
                        set.courses);
                assertFalse("every set needs a course in " + set.id + " (" + lang + ")",
                        set.courses.isEmpty());
                for (CourseDto course : set.courses) {
                    assertFalse("empty course id in " + lang, isBlank(course.id));
                    assertFalse("empty course title in " + lang, isBlank(course.title));
                    assertFalse("empty course subtitle in " + lang, isBlank(course.subtitle));
                    assertTrue("course needs a duration in " + lang, course.minutes > 0);
                    assertTrue("duplicate course id " + course.id + " in " + lang,
                            courseIds.add(course.id));

                    assertNotNull("missing lessons in " + course.id + " (" + lang + ")",
                            course.lessons);
                    assertEquals("every course needs 2 lessons in " + course.id
                            + " (" + lang + ")", 2, course.lessons.size());
                    for (LessonDto lesson : course.lessons) {
                        assertFalse("empty lesson id in " + lang, isBlank(lesson.id));
                        assertFalse("empty lesson title in " + lang, isBlank(lesson.title));
                        assertFalse("empty lesson body in " + lang, isBlank(lesson.body));
                        assertFalse("empty lesson action in " + lang, isBlank(lesson.action));
                        assertTrue("duplicate lesson id " + lesson.id + " in " + lang,
                                lessonIds.add(lesson.id));
                    }
                }
            }

            if (baselineSetIds == null) {
                baselineSetIds = setIds;
                baselineQuestionIds = questionIds;
                baselineCourseIds = courseIds;
                baselineLessonIds = lessonIds;
            } else {
                assertEquals("set ids differ in " + lang, baselineSetIds, setIds);
                assertEquals("question ids differ in " + lang,
                        baselineQuestionIds, questionIds);
                assertEquals("course ids differ in " + lang, baselineCourseIds, courseIds);
                assertEquals("lesson ids differ in " + lang, baselineLessonIds, lessonIds);
            }
        }
    }

    private static Set<String> baselineDimensionIds(GrowthHubRootDto root) {
        Set<String> ids = new LinkedHashSet<>();
        for (int i = 0; i < root.dimensions.size(); i++) {
            ids.add(root.dimensions.get(i).id);
        }
        return ids;
    }

    private static boolean isBlank(String value) {
        return value == null || value.trim().isEmpty();
    }
}
