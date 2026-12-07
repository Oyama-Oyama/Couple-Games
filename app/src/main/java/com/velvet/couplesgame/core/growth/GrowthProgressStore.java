package com.velvet.couplesgame.core.growth;

import android.content.Context;
import android.content.SharedPreferences;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;

/** Local-only storage for each growth set's last check-in and per-lesson completion. */
public final class GrowthProgressStore {

    private static final String PREF_NAME = "velvet_growth";
    private static final String KEY_LESSON_PREFIX = "lesson_";

    private final SharedPreferences prefs;

    public GrowthProgressStore(Context context) {
        this.prefs = context.getApplicationContext()
                .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
    }

    public void saveAssessmentResult(String setId, int total, Map<String, Integer> scores) {
        String prefix = assessmentPrefix(setId);
        SharedPreferences.Editor editor = prefs.edit()
                .putString(prefix + "date", LocalDate.now().toString())
                .putInt(prefix + "total", total);
        if (scores != null) {
            for (Map.Entry<String, Integer> entry : scores.entrySet()) {
                if (entry.getKey() == null || entry.getValue() == null) continue;
                editor.putInt(prefix + "dim_" + entry.getKey(), entry.getValue());
            }
        }
        editor.apply();
    }

    public boolean hasAssessment(String setId) {
        return prefs.contains(assessmentPrefix(setId) + "date");
    }

    public String getLastAssessmentDate(String setId) {
        return prefs.getString(assessmentPrefix(setId) + "date", "");
    }

    public int getLastTotal(String setId) {
        return prefs.getInt(assessmentPrefix(setId) + "total", 0);
    }

    public int getDimensionScore(String setId, String dimensionId) {
        if (dimensionId == null) return 0;
        return prefs.getInt(assessmentPrefix(setId) + "dim_" + dimensionId, 0);
    }

    public void setLessonComplete(String courseId, String lessonId, boolean complete) {
        if (courseId == null || lessonId == null) return;
        prefs.edit().putBoolean(lessonKey(courseId, lessonId), complete).apply();
    }

    public boolean isLessonComplete(String courseId, String lessonId) {
        if (courseId == null || lessonId == null) return false;
        return prefs.getBoolean(lessonKey(courseId, lessonId), false);
    }

    public int countCompletedLessons(String courseId, List<String> lessonIds) {
        if (lessonIds == null) return 0;
        int done = 0;
        for (String lessonId : lessonIds) {
            if (isLessonComplete(courseId, lessonId)) done++;
        }
        return done;
    }

    public boolean isCourseComplete(String courseId, List<String> lessonIds) {
        if (lessonIds == null || lessonIds.isEmpty()) return false;
        return countCompletedLessons(courseId, lessonIds) == lessonIds.size();
    }

    private static String assessmentPrefix(String setId) {
        return "assessment_" + (setId == null || setId.isEmpty() ? "default" : setId) + "_";
    }

    private static String lessonKey(String courseId, String lessonId) {
        return KEY_LESSON_PREFIX + courseId + "_" + lessonId;
    }
}
