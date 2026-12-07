package com.velvet.couplesgame.ui.intimacy;

import android.content.Context;
import android.text.format.DateFormat;
import android.util.TypedValue;
import com.velvet.couplesgame.R;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.format.DateTimeFormatter;
import java.time.format.FormatStyle;
import java.util.Locale;

/** Shared formatting and colour helpers for the private calendar. */
final class IntimacyUi {
    static final int PERIOD_COLOR = 0xFFE91E63;
    static final int PREDICTED_COLOR = 0xFFF06292;
    static final int OVULATION_COLOR = 0xFF7E57C2;
    static final int FERTILE_COLOR = 0xFFB39DDB;

    private IntimacyUi() {
    }

    static String formatDate(Context context, LocalDate date) {
        if (date == null) return "";
        return date.format(DateTimeFormatter.ofLocalizedDate(FormatStyle.MEDIUM)
                .withLocale(locale(context)));
    }

    static String formatMonth(Context context, YearMonth month) {
        Locale locale = locale(context);
        String pattern = DateFormat.getBestDateTimePattern(locale, "yMMMM");
        return month.atDay(1).format(DateTimeFormatter.ofPattern(pattern, locale));
    }

    static String moodEmoji(int mood) {
        switch (mood) {
            case 1: return "😞";
            case 2: return "😕";
            case 3: return "😐";
            case 4: return "🙂";
            case 5: return "😊";
            default: return "";
        }
    }

    static int moodLabelRes(int mood) {
        switch (mood) {
            case 1: return R.string.mood_1;
            case 2: return R.string.mood_2;
            case 3: return R.string.mood_3;
            case 4: return R.string.mood_4;
            case 5: return R.string.mood_5;
            default: return 0;
        }
    }

    static int themeColor(Context context, int attrRes, int fallback) {
        TypedValue value = new TypedValue();
        if (context.getTheme().resolveAttribute(attrRes, value, true)) {
            if (value.resourceId != 0) return context.getColor(value.resourceId);
            if (value.type >= TypedValue.TYPE_FIRST_COLOR_INT
                    && value.type <= TypedValue.TYPE_LAST_COLOR_INT) {
                return value.data;
            }
        }
        return fallback;
    }

    private static Locale locale(Context context) {
        return context.getResources().getConfiguration().getLocales().get(0);
    }
}
