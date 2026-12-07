package com.velvet.couplesgame.core.daily;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotEquals;
import static org.junit.Assert.assertNull;

import com.velvet.couplesgame.core.model.TaskCard;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.junit.Test;

public class DailyQuestionProviderTest {

    private static TaskCard card(String id) {
        return new TaskCard(id, "deck", 1, "TRUTH",
                Collections.singletonList("deep_talk"), 0, "prompt " + id, false, false);
    }

    private static List<TaskCard> pool() {
        return new ArrayList<>(Arrays.asList(
                card("c1"), card("c2"), card("c3"), card("c4"), card("c5")
        ));
    }

    @Test
    public void sameDateAndLanguageAlwaysPickTheSameQuestion() {
        LocalDate date = LocalDate.of(2026, 11, 30);
        TaskCard first = DailyQuestionProvider.pickForDate(pool(), date, "en");
        for (int i = 0; i < 25; i++) {
            List<TaskCard> shuffled = pool();
            Collections.shuffle(shuffled);
            TaskCard again = DailyQuestionProvider.pickForDate(shuffled, date, "en");
            assertEquals(first.id, again.id);
        }
    }

    @Test
    public void consecutiveDaysRotateThroughThePool() {
        LocalDate date = LocalDate.of(2026, 11, 30);
        TaskCard today = DailyQuestionProvider.pickForDate(pool(), date, "en");
        TaskCard tomorrow = DailyQuestionProvider.pickForDate(pool(), date.plusDays(1), "en");
        assertNotEquals(today.id, tomorrow.id);
    }

    @Test
    public void eachLanguageIsStableOnItsOwn() {
        LocalDate date = LocalDate.of(2026, 11, 30);
        assertEquals(
                DailyQuestionProvider.pickForDate(pool(), date, "ja").id,
                DailyQuestionProvider.pickForDate(pool(), date, "ja").id
        );
        assertEquals(
                DailyQuestionProvider.pickForDate(pool(), date, "pt").id,
                DailyQuestionProvider.pickForDate(pool(), date, "pt").id
        );
    }

    @Test
    public void emptyOrNullInputIsSafe() {
        assertNull(DailyQuestionProvider.pickForDate(null, LocalDate.now(), "en"));
        assertNull(DailyQuestionProvider.pickForDate(new ArrayList<>(), LocalDate.now(), "en"));
        assertNull(DailyQuestionProvider.pickForDate(pool(), null, "en"));
    }
}
