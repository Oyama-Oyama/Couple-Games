package com.velvet.couplesgame.core.growth;

import com.velvet.couplesgame.core.i18n.AssetContentLoader.AssessmentQuestionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.BandDto;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Pure scoring helpers for the relationship check-in. */
public final class GrowthScoring {

    private GrowthScoring() {
    }

    /** Total score from the chosen option scores (0-3 each). Invalid entries count as 0. */
    public static int totalScore(List<Integer> optionScores) {
        if (optionScores == null) return 0;
        int total = 0;
        for (Integer score : optionScores) {
            if (score != null) total += score;
        }
        return total;
    }

    /**
     * Per-dimension totals. {@code selectedOptionIndexes} holds one entry per question, in order;
     * a negative index means the question was skipped.
     */
    public static Map<String, Integer> dimensionScores(
            List<AssessmentQuestionDto> questions,
            List<Integer> selectedOptionIndexes,
            List<Integer> optionScores) {
        if (questions == null || questions.isEmpty()) return Collections.emptyMap();
        Map<String, Integer> result = new LinkedHashMap<>();
        for (int i = 0; i < questions.size(); i++) {
            AssessmentQuestionDto question = questions.get(i);
            if (question == null || question.dimension == null) continue;
            int score = 0;
            if (selectedOptionIndexes != null && i < selectedOptionIndexes.size()) {
                Integer optionIndex = selectedOptionIndexes.get(i);
                if (optionIndex != null && optionIndex >= 0
                        && optionScores != null && optionIndex < optionScores.size()) {
                    Integer value = optionScores.get(optionIndex);
                    if (value != null) score = value;
                }
            }
            result.merge(question.dimension, score, Integer::sum);
        }
        return result;
    }

    /** Highest band whose minimum the total reaches; null when no band matches. */
    public static BandDto pickBand(List<BandDto> bands, int total) {
        if (bands == null) return null;
        BandDto best = null;
        for (BandDto band : bands) {
            if (band == null) continue;
            if (total >= band.minScore && (best == null || band.minScore > best.minScore)) {
                best = band;
            }
        }
        return best;
    }

    /** Maximum score a single dimension can reach for the given question set. */
    public static int maxDimensionScore(List<AssessmentQuestionDto> questions, String dimensionId,
                                        int maxOptionScore) {
        if (questions == null || dimensionId == null) return 0;
        int count = 0;
        for (AssessmentQuestionDto question : questions) {
            if (question != null && dimensionId.equals(question.dimension)) count++;
        }
        return count * Math.max(0, maxOptionScore);
    }
}
