package com.velvet.couplesgame.core.intimacy;

import java.time.LocalDate;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;

/** One day of the private cycle diary. Stored only in the on-device database. */
public final class CycleLog {
    public static final int FLOW_NONE = 0;
    public static final int FLOW_LIGHT = 1;
    public static final int FLOW_MEDIUM = 2;
    public static final int FLOW_HEAVY = 3;

    public static final int MOOD_UNSET = 0;

    public final String dateIso;
    public final int flow;
    public final int mood;
    /** Comma separated symptom keys such as cramps / headache. */
    public final String symptoms;
    public final String note;
    public final long updatedAt;

    public CycleLog(String dateIso, int flow, int mood, String symptoms, String note, long updatedAt) {
        this.dateIso = dateIso;
        this.flow = clamp(flow, FLOW_NONE, FLOW_HEAVY);
        this.mood = clamp(mood, MOOD_UNSET, 5);
        this.symptoms = symptoms == null ? "" : symptoms;
        this.note = note == null ? "" : note;
        this.updatedAt = updatedAt;
    }

    public LocalDate date() {
        return LocalDate.parse(dateIso);
    }

    public boolean hasPeriod() {
        return flow > FLOW_NONE;
    }

    public boolean isEmpty() {
        return flow == FLOW_NONE && mood == MOOD_UNSET
                && symptoms.isEmpty() && note.isEmpty();
    }

    public Set<String> symptomKeys() {
        if (symptoms.isEmpty()) return Collections.emptySet();
        Set<String> keys = new LinkedHashSet<>();
        for (String raw : symptoms.split(",")) {
            String key = raw.trim();
            if (!key.isEmpty()) keys.add(key);
        }
        return keys;
    }

    public static String joinSymptoms(Set<String> keys) {
        if (keys == null || keys.isEmpty()) return "";
        return String.join(",", keys);
    }

    private static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }
}
