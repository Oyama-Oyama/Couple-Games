package com.velvet.couplesgame.core.daily;

import com.velvet.couplesgame.core.model.TaskCard;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Picks the same "question of the day" for the whole day, on every device and language build.
 *
 * <p>The pool is sorted by id first so the result never depends on asset/cache ordering, then the
 * day number is offset by a per-language salt so different languages do not always show the same
 * numbered question.
 */
public final class DailyQuestionProvider {

    private DailyQuestionProvider() {
    }

    public static TaskCard pickForDate(List<TaskCard> cards, LocalDate date, String langDir) {
        if (cards == null || cards.isEmpty() || date == null) return null;
        List<TaskCard> sorted = new ArrayList<>(cards);
        sorted.sort(Comparator.comparing(card -> card.id == null ? "" : card.id));
        long salt = langDir == null ? 0L : langDir.hashCode();
        int index = (int) Math.floorMod(date.toEpochDay() + salt, (long) sorted.size());
        return sorted.get(index);
    }
}
