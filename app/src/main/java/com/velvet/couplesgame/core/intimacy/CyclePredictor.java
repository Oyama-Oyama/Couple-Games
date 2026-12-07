package com.velvet.couplesgame.core.intimacy;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Pure local cycle math: no network, no analytics, no identifiers.
 *
 * <p>Predictions are derived only from the period starts the couple logged on this
 * device. The next period is estimated from the average of the recent intervals,
 * ovulation is placed 14 days before the next predicted period, and the fertile
 * window is the five days before plus one day after ovulation.
 */
public final class CyclePredictor {
    public enum DayKind { NORMAL, PERIOD, PREDICTED_PERIOD, OVULATION, FERTILE }

    public enum Phase { MENSTRUAL, FOLLICULAR, OVULATION, LUTEAL, UNKNOWN }

    public static final int MIN_CYCLE = 21;
    public static final int MAX_CYCLE = 40;
    public static final int DEFAULT_CYCLE = 28;

    private static final int LUTEAL_DAYS = 14;
    private static final int FERTILE_BEFORE = 5;
    private static final int FERTILE_AFTER = 1;
    private static final int MAX_PREDICTED_CYCLES = 48;

    private final List<LocalDate> periodStarts;
    private final Set<LocalDate> loggedPeriodDays;
    private final int periodLength;
    private final int cycleLength;

    public CyclePredictor(List<LocalDate> periodStarts,
                          Set<LocalDate> loggedPeriodDays,
                          int fallbackCycleLength,
                          int periodLength) {
        List<LocalDate> starts = new ArrayList<>();
        LocalDate today = LocalDate.now();
        if (periodStarts != null) {
            for (LocalDate date : periodStarts) {
                if (date != null && !date.isAfter(today)) starts.add(date);
            }
        }
        Collections.sort(starts);

        List<LocalDate> unique = new ArrayList<>(starts.size());
        for (LocalDate date : starts) {
            if (unique.isEmpty() || !unique.get(unique.size() - 1).equals(date)) unique.add(date);
        }
        this.periodStarts = Collections.unmodifiableList(unique);
        Set<LocalDate> recordedDays = new HashSet<>();
        if (loggedPeriodDays != null) {
            for (LocalDate date : loggedPeriodDays) {
                if (date != null && !date.isAfter(today)) recordedDays.add(date);
            }
        }
        this.loggedPeriodDays = Collections.unmodifiableSet(recordedDays);
        this.periodLength = Math.max(1, periodLength);
        this.cycleLength = computeCycleLength(fallbackCycleLength);
    }

    public int cycleLength() {
        return cycleLength;
    }

    public int periodLength() {
        return periodLength;
    }

    public boolean hasData() {
        return !periodStarts.isEmpty();
    }

    public List<LocalDate> periodStarts() {
        return periodStarts;
    }

    public LocalDate lastPeriodStart() {
        return periodStarts.isEmpty() ? null : periodStarts.get(periodStarts.size() - 1);
    }

    /** Predicted start of the next cycle, or {@code null} when nothing was logged yet. */
    public LocalDate nextPeriodStart() {
        LocalDate last = lastPeriodStart();
        return last == null ? null : last.plusDays(cycleLength);
    }

    /**
     * Predicted start of the cycle the couple is currently waiting for.
     *
     * <p>This date is <b>not</b> rolled forward when it is already in the past: a late period
     * must stay visible as "overdue" instead of being silently replaced by the following cycle.
     */
    public LocalDate nextPeriodOnOrAfter(LocalDate today) {
        return nextPeriodStart();
    }

    public LocalDate ovulationFor(LocalDate predictedPeriodStart) {
        return predictedPeriodStart == null ? null : predictedPeriodStart.minusDays(LUTEAL_DAYS);
    }

    /** Days until the expected period; negative means the period is already late. */
    public int daysUntilNextPeriod(LocalDate today) {
        LocalDate next = nextPeriodStart();
        if (next == null || today == null) return -1;
        return (int) ChronoUnit.DAYS.between(today, next);
    }

    public LocalDate predictedOvulation() {
        return ovulationFor(nextPeriodOnOrAfter(LocalDate.now()));
    }

    public LocalDate fertileStart(LocalDate predictedPeriodStart) {
        LocalDate ovulation = ovulationFor(predictedPeriodStart);
        return ovulation == null ? null : ovulation.minusDays(FERTILE_BEFORE);
    }

    public LocalDate fertileEnd(LocalDate predictedPeriodStart) {
        LocalDate ovulation = ovulationFor(predictedPeriodStart);
        return ovulation == null ? null : ovulation.plusDays(FERTILE_AFTER);
    }

    public DayKind kindFor(LocalDate date) {
        if (date == null) return DayKind.NORMAL;
        if (isRecordedPeriodDay(date)) return DayKind.PERIOD;
        if (periodStarts.isEmpty()) return DayKind.NORMAL;

        LocalDate cursor = lastPeriodStart();
        for (int i = 0; i < MAX_PREDICTED_CYCLES; i++) {
            LocalDate predictedStart = cursor.plusDays(cycleLength);
            if (inPeriod(predictedStart, date)) return DayKind.PREDICTED_PERIOD;

            LocalDate ovulation = predictedStart.minusDays(LUTEAL_DAYS);
            if (date.equals(ovulation)) return DayKind.OVULATION;
            if (!date.isBefore(ovulation.minusDays(FERTILE_BEFORE))
                    && !date.isAfter(ovulation.plusDays(FERTILE_AFTER))) {
                return DayKind.FERTILE;
            }
            cursor = predictedStart;
        }
        return DayKind.NORMAL;
    }

    public Phase phaseFor(LocalDate date) {
        if (date == null) return Phase.UNKNOWN;
        if (isRecordedPeriodDay(date)) return Phase.MENSTRUAL;
        if (periodStarts.isEmpty()) return Phase.UNKNOWN;

        LocalDate cycleStart = cycleStartOnOrBefore(date);
        if (cycleStart == null) return Phase.UNKNOWN;
        LocalDate ovulation = cycleStart.plusDays(cycleLength - LUTEAL_DAYS);
        LocalDate fertileEnd = ovulation.plusDays(FERTILE_AFTER);
        if (!date.isBefore(ovulation.minusDays(FERTILE_BEFORE))
                && !date.isAfter(fertileEnd)) {
            return Phase.OVULATION;
        }
        if (date.isAfter(fertileEnd)) return Phase.LUTEAL;
        return Phase.FOLLICULAR;
    }

    private LocalDate cycleStartOnOrBefore(LocalDate date) {
        LocalDate candidate = null;
        for (LocalDate start : periodStarts) {
            if (start.isAfter(date)) break;
            candidate = start;
        }
        if (candidate == null) {
            candidate = periodStarts.get(0);
            for (int i = 0; i < MAX_PREDICTED_CYCLES && candidate.isAfter(date); i++) {
                candidate = candidate.minusDays(cycleLength);
            }
            return candidate.isAfter(date) ? null : candidate;
        }
        for (int i = 0; i < MAX_PREDICTED_CYCLES; i++) {
            LocalDate nextStart = candidate.plusDays(cycleLength);
            if (nextStart.isAfter(date)) return candidate;
            candidate = nextStart;
        }
        return candidate.plusDays(cycleLength).isAfter(date) ? candidate : null;
    }

    /** True when the date is a logged period day or inside a logged period window. */
    public boolean isRecordedPeriodDay(LocalDate date) {
        if (date == null) return false;
        if (loggedPeriodDays.contains(date)) return true;
        for (LocalDate start : periodStarts) {
            if (inPeriod(start, date)) return true;
        }
        return false;
    }

    private boolean inPeriod(LocalDate start, LocalDate date) {
        return !date.isBefore(start) && date.isBefore(start.plusDays(periodLength));
    }

    private int computeCycleLength(int fallbackCycleLength) {
        int fallback = clamp(fallbackCycleLength <= 0 ? DEFAULT_CYCLE : fallbackCycleLength);
        if (periodStarts.size() < 2) return fallback;

        int from = Math.max(1, periodStarts.size() - 6);
        long sum = 0;
        int count = 0;
        for (int i = from; i < periodStarts.size(); i++) {
            long days = ChronoUnit.DAYS.between(periodStarts.get(i - 1), periodStarts.get(i));
            if (days >= 15 && days <= 60) {
                sum += days;
                count++;
            }
        }
        if (count == 0) return fallback;
        return clamp((int) Math.round(sum / (double) count));
    }

    private static int clamp(int value) {
        return Math.max(MIN_CYCLE, Math.min(MAX_CYCLE, value));
    }
}
