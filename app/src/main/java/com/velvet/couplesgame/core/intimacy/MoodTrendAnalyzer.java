package com.velvet.couplesgame.core.intimacy;

import java.time.LocalDate;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * Estimates how the couple usually feels during each cycle phase.
 * Everything is computed from locally logged moods; nothing leaves the device.
 */
public final class MoodTrendAnalyzer {
    private MoodTrendAnalyzer() {
    }

    /** Returns a mood score 1..5, or 0 when there is no mood history yet. */
    public static int predictMood(CyclePredictor predictor, List<CycleLog> logs, LocalDate date) {
        if (logs == null || logs.isEmpty()) return 0;

        Map<CyclePredictor.Phase, long[]> byPhase = new EnumMap<>(CyclePredictor.Phase.class);
        long[] overall = new long[2];
        for (CycleLog log : logs) {
            if (log == null || log.mood <= CycleLog.MOOD_UNSET) continue;
            LocalDate loggedDate;
            try {
                loggedDate = LocalDate.parse(log.dateIso);
            } catch (java.time.format.DateTimeParseException e) {
                android.util.Log.w("MoodTrendAnalyzer",
                        "Ignoring mood entry with invalid date");
                continue;
            }
            if (date != null && loggedDate.isAfter(date)) continue;
            overall[0] += log.mood;
            overall[1]++;
            CyclePredictor.Phase phase = predictor == null
                    ? CyclePredictor.Phase.UNKNOWN
                    : predictor.phaseFor(loggedDate);
            long[] bucket = byPhase.get(phase);
            if (bucket == null) {
                bucket = new long[2];
                byPhase.put(phase, bucket);
            }
            bucket[0] += log.mood;
            bucket[1]++;
        }

        CyclePredictor.Phase target = predictor == null
                ? CyclePredictor.Phase.UNKNOWN
                : predictor.phaseFor(date);
        long[] bucket = byPhase.get(target);
        if (bucket != null && bucket[1] > 0) {
            return clamp(Math.round(bucket[0] / (float) bucket[1]));
        }
        if (overall[1] > 0) {
            return clamp(Math.round(overall[0] / (float) overall[1]));
        }
        return 0;
    }

    /** Average of every logged mood, 0 when empty. */
    public static int averageMood(List<CycleLog> logs) {
        if (logs == null) return 0;
        long sum = 0;
        int count = 0;
        for (CycleLog log : logs) {
            if (log != null && log.mood > CycleLog.MOOD_UNSET) {
                sum += log.mood;
                count++;
            }
        }
        return count == 0 ? 0 : clamp(Math.round(sum / (float) count));
    }

    private static int clamp(int value) {
        return Math.max(1, Math.min(5, value));
    }
}
