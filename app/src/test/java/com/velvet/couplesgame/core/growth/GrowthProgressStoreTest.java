package com.velvet.couplesgame.core.growth;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import com.velvet.couplesgame.testing.FakeContext;
import com.velvet.couplesgame.testing.FakeSharedPreferences;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.Test;

public class GrowthProgressStoreTest {

    private static final String SET = "connection";

    private static GrowthProgressStore store(FakeSharedPreferences prefs) {
        return new GrowthProgressStore(new FakeContext(prefs));
    }

    @Test
    public void assessmentResultIsPersistedPerSet() {
        GrowthProgressStore store = store(new FakeSharedPreferences());
        assertFalse(store.hasAssessment(SET));

        Map<String, Integer> dimensions = new HashMap<>();
        dimensions.put("communication", 4);
        dimensions.put("intimacy", 3);
        dimensions.put("trust", 5);
        store.saveAssessmentResult(SET, 12, dimensions);

        assertTrue(store.hasAssessment(SET));
        assertEquals(12, store.getLastTotal(SET));
        assertEquals(4, store.getDimensionScore(SET, "communication"));
        assertEquals(3, store.getDimensionScore(SET, "intimacy"));
        assertEquals(5, store.getDimensionScore(SET, "trust"));
        assertFalse(store.getLastAssessmentDate(SET).isEmpty());

        assertFalse("other sets must stay untouched", store.hasAssessment("trust"));
        assertEquals(0, store.getLastTotal("trust"));
    }

    @Test
    public void lessonsTrackCompletionPerCourse() {
        GrowthProgressStore store = store(new FakeSharedPreferences());
        List<String> ids = Arrays.asList("l1", "l2");

        assertFalse(store.isCourseComplete("communication", ids));
        assertEquals(0, store.countCompletedLessons("communication", ids));

        store.setLessonComplete("communication", "l1", true);
        assertTrue(store.isLessonComplete("communication", "l1"));
        assertEquals(1, store.countCompletedLessons("communication", ids));
        assertFalse(store.isCourseComplete("communication", ids));

        store.setLessonComplete("communication", "l2", true);
        assertTrue(store.isCourseComplete("communication", ids));

        store.setLessonComplete("communication", "l1", false);
        assertFalse(store.isCourseComplete("communication", ids));
        assertTrue(store.isLessonComplete("communication", "l2"));
    }

    @Test
    public void missingScoresReadAsZero() {
        GrowthProgressStore store = store(new FakeSharedPreferences());
        assertEquals(0, store.getLastTotal("unknown"));
        assertEquals(0, store.getDimensionScore("unknown", "trust"));
        assertFalse(store.isLessonComplete("unknown", "lesson"));
    }
}
