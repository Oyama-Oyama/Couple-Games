package com.velvet.couplesgame.core.growth;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

import com.velvet.couplesgame.core.i18n.AssetContentLoader.AssessmentQuestionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.BandDto;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import org.junit.Test;

public class GrowthScoringTest {

    private static AssessmentQuestionDto question(String dimension) {
        AssessmentQuestionDto dto = new AssessmentQuestionDto();
        dto.dimension = dimension;
        return dto;
    }

    private static BandDto band(int min, String title) {
        BandDto dto = new BandDto();
        dto.minScore = min;
        dto.title = title;
        return dto;
    }

    @Test
    public void totalScoreAddsEveryAnswer() {
        assertEquals(9, GrowthScoring.totalScore(Arrays.asList(3, 2, 1, 3)));
        assertEquals(0, GrowthScoring.totalScore(null));
        assertEquals(3, GrowthScoring.totalScore(Arrays.asList(3, null)));
    }

    @Test
    public void dimensionScoresGroupByQuestionDimension() {
        List<AssessmentQuestionDto> questions = Arrays.asList(
                question("communication"),
                question("communication"),
                question("intimacy")
        );
        List<Integer> answers = Arrays.asList(2, 3, 1);
        List<Integer> optionScores = Arrays.asList(0, 1, 2, 3);

        Map<String, Integer> scores =
                GrowthScoring.dimensionScores(questions, answers, optionScores);
        assertEquals(Integer.valueOf(5), scores.get("communication"));
        assertEquals(Integer.valueOf(1), scores.get("intimacy"));
    }

    @Test
    public void skippedAnswersScoreZero() {
        List<AssessmentQuestionDto> questions = Arrays.asList(
                question("trust"), question("trust"));
        Map<String, Integer> scores = GrowthScoring.dimensionScores(
                questions, Arrays.asList(-1, 3), Arrays.asList(0, 1, 2, 3));
        assertEquals(Integer.valueOf(3), scores.get("trust"));
    }

    @Test
    public void highestReachedBandWins() {
        List<BandDto> bands = Arrays.asList(band(0, "low"), band(13, "mid"), band(25, "high"));
        assertEquals("low", GrowthScoring.pickBand(bands, 0).title);
        assertEquals("mid", GrowthScoring.pickBand(bands, 12 + 1).title);
        assertEquals("high", GrowthScoring.pickBand(bands, 36).title);
        assertNull(GrowthScoring.pickBand(new ArrayList<>(), 10));
    }

    @Test
    public void maxDimensionScoreCountsQuestions() {
        List<AssessmentQuestionDto> questions = Arrays.asList(
                question("communication"), question("communication"), question("trust"));
        assertEquals(6, GrowthScoring.maxDimensionScore(questions, "communication", 3));
        assertEquals(3, GrowthScoring.maxDimensionScore(questions, "trust", 3));
        assertEquals(0, GrowthScoring.maxDimensionScore(questions, "intimacy", 3));
    }
}
