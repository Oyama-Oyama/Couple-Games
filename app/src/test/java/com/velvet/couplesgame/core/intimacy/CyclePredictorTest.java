package com.velvet.couplesgame.core.intimacy;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.junit.Test;

public class CyclePredictorTest {

    private static CyclePredictor predictor(LocalDate... starts) {
        List<LocalDate> list = new ArrayList<>(Arrays.asList(starts));
        return new CyclePredictor(list, Collections.emptySet(), 28, 5);
    }

    @Test
    public void noHistoryMeansNoPredictions() {
        CyclePredictor predictor = predictor();
        assertFalse(predictor.hasData());
        assertNull(predictor.nextPeriodStart());
        assertEquals(-1, predictor.daysUntilNextPeriod(LocalDate.of(2026, 3, 1)));
        assertEquals(CyclePredictor.DayKind.NORMAL,
                predictor.kindFor(LocalDate.of(2026, 3, 1)));
    }

    @Test
    public void averagesRecentCycleLength() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 1, 1),
                LocalDate.of(2026, 1, 29),
                LocalDate.of(2026, 2, 26));
        assertEquals(28, predictor.cycleLength());
        assertEquals(LocalDate.of(2026, 3, 26), predictor.nextPeriodStart());
        assertEquals(LocalDate.of(2026, 3, 12),
                predictor.ovulationFor(LocalDate.of(2026, 3, 26)));
        assertEquals(LocalDate.of(2026, 3, 7),
                predictor.fertileStart(LocalDate.of(2026, 3, 26)));
        assertEquals(LocalDate.of(2026, 3, 13),
                predictor.fertileEnd(LocalDate.of(2026, 3, 26)));
    }

    @Test
    public void marksPredictedPeriodOvulationAndFertileDays() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 1, 1),
                LocalDate.of(2026, 1, 29),
                LocalDate.of(2026, 2, 26));

        assertEquals(CyclePredictor.DayKind.PREDICTED_PERIOD,
                predictor.kindFor(LocalDate.of(2026, 3, 26)));
        assertEquals(CyclePredictor.DayKind.OVULATION,
                predictor.kindFor(LocalDate.of(2026, 3, 12)));
        assertEquals(CyclePredictor.DayKind.FERTILE,
                predictor.kindFor(LocalDate.of(2026, 3, 8)));
        assertEquals(CyclePredictor.DayKind.NORMAL,
                predictor.kindFor(LocalDate.of(2026, 3, 20)));
    }

    @Test
    public void recordedFlowDaysArePeriodDays() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 2, 26),
                LocalDate.of(2026, 3, 26));
        assertEquals(CyclePredictor.DayKind.PERIOD,
                predictor.kindFor(LocalDate.of(2026, 2, 27)));
        assertEquals(CyclePredictor.Phase.MENSTRUAL,
                predictor.phaseFor(LocalDate.of(2026, 2, 27)));
    }

    @Test
    public void historicalMoodPhasesUseTheMatchingCycle() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 1, 1),
                LocalDate.of(2026, 1, 29),
                LocalDate.of(2026, 2, 26));

        assertEquals(CyclePredictor.Phase.LUTEAL,
                predictor.phaseFor(LocalDate.of(2026, 1, 20)));
        assertEquals(CyclePredictor.Phase.FOLLICULAR,
                predictor.phaseFor(LocalDate.of(2026, 1, 7)));
    }

    @Test
    public void irregularLongGapsAreClamped() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 1, 1),
                LocalDate.of(2026, 2, 20));
        assertEquals(CyclePredictor.MAX_CYCLE, predictor.cycleLength());
    }

    @Test
    public void futurePeriodEntriesDoNotAffectPredictions() {
        LocalDate today = LocalDate.now();
        CyclePredictor predictor = new CyclePredictor(
                Collections.singletonList(today.plusDays(2)),
                Collections.singleton(today.plusDays(2)), 28, 5);

        assertFalse(predictor.hasData());
        assertNull(predictor.nextPeriodStart());
        assertEquals(CyclePredictor.DayKind.NORMAL, predictor.kindFor(today.plusDays(2)));
    }

    @Test
    public void overduePredictionStaysVisibleInsteadOfRollingForward() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 1, 1),
                LocalDate.of(2026, 1, 29));
        LocalDate today = LocalDate.of(2026, 4, 1);
        LocalDate next = predictor.nextPeriodOnOrAfter(today);
        assertEquals(LocalDate.of(2026, 2, 26), next);
        assertEquals(-34, predictor.daysUntilNextPeriod(today));
    }

    @Test
    public void moodTrendUsesPhaseHistory() {
        CyclePredictor predictor = predictor(
                LocalDate.of(2026, 1, 1),
                LocalDate.of(2026, 1, 29),
                LocalDate.of(2026, 2, 26));
        List<CycleLog> logs = Arrays.asList(
                new CycleLog("2026-03-12", CycleLog.FLOW_NONE, 5, "", "", 0),
                new CycleLog("2026-03-13", CycleLog.FLOW_NONE, 5, "", "", 0),
                new CycleLog("2026-03-20", CycleLog.FLOW_NONE, 2, "", "", 0),
                new CycleLog("2026-03-21", CycleLog.FLOW_NONE, 2, "", "", 0));
        assertEquals(5, MoodTrendAnalyzer.predictMood(
                predictor, logs, LocalDate.of(2026, 3, 12)));
        assertEquals(2, MoodTrendAnalyzer.predictMood(
                predictor, logs, LocalDate.of(2026, 3, 22)));
    }

    @Test
    public void moodIsUnknownWithoutEntries() {
        assertEquals(0, MoodTrendAnalyzer.predictMood(null, Collections.emptyList(),
                LocalDate.of(2026, 3, 1)));
    }

    @Test
    public void futureMoodEntriesDoNotInfluencePastForecasts() {
        List<CycleLog> logs = Arrays.asList(
                new CycleLog("2026-03-12", CycleLog.FLOW_NONE, 2, "", "", 0),
                new CycleLog("2026-03-13", CycleLog.FLOW_NONE, 5, "", "", 0));

        assertEquals(2, MoodTrendAnalyzer.predictMood(null, logs,
                LocalDate.of(2026, 3, 12)));
    }
}
