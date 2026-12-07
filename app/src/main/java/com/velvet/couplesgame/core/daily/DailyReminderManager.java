package com.velvet.couplesgame.core.daily;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import java.util.Calendar;

/**
 * Persists the "daily question reminder" toggle and keeps one repeating alarm in sync with it.
 *
 * <p>Uses {@link AlarmManager#setInexactRepeating} so no exact-alarm permission is needed; the
 * reminder may drift by a few minutes, which is fine for a daily nudge at 20:00.
 */
public final class DailyReminderManager {

    public static final int REMINDER_HOUR = 20;

    private static final String PREF_NAME = "velvet_daily_reminder";
    private static final String KEY_ENABLED = "enabled";
    private static final int REQUEST_CODE = 7101;

    private final Context appContext;
    private final SharedPreferences prefs;

    public DailyReminderManager(Context context) {
        this.appContext = context.getApplicationContext();
        this.prefs = appContext.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
    }

    public boolean isEnabled() {
        return prefs.getBoolean(KEY_ENABLED, false);
    }

    public void enable() {
        prefs.edit().putBoolean(KEY_ENABLED, true).apply();
        scheduleNext();
    }

    public void disable() {
        prefs.edit().putBoolean(KEY_ENABLED, false).apply();
        cancel();
    }

    /** Re-arms the alarm after boot, time changes or a locale change. */
    public void scheduleIfEnabled() {
        if (isEnabled()) scheduleNext();
    }

    private void scheduleNext() {
        AlarmManager alarmManager =
                (AlarmManager) appContext.getSystemService(Context.ALARM_SERVICE);
        if (alarmManager == null) return;

        Calendar next = Calendar.getInstance();
        next.set(Calendar.HOUR_OF_DAY, REMINDER_HOUR);
        next.set(Calendar.MINUTE, 0);
        next.set(Calendar.SECOND, 0);
        next.set(Calendar.MILLISECOND, 0);
        if (next.getTimeInMillis() <= System.currentTimeMillis()) {
            next.add(Calendar.DAY_OF_YEAR, 1);
        }

        try {
            alarmManager.setInexactRepeating(
                    AlarmManager.RTC_WAKEUP,
                    next.getTimeInMillis(),
                    AlarmManager.INTERVAL_DAY,
                    buildPendingIntent()
            );
        } catch (SecurityException ignored) {
            // Some OEMs restrict repeating alarms; the reminder simply stays silent.
        }
    }

    private void cancel() {
        AlarmManager alarmManager =
                (AlarmManager) appContext.getSystemService(Context.ALARM_SERVICE);
        if (alarmManager == null) return;
        alarmManager.cancel(buildPendingIntent());
    }

    private PendingIntent buildPendingIntent() {
        Intent intent = new Intent(appContext, DailyReminderReceiver.class);
        intent.setAction(DailyReminderReceiver.ACTION_SHOW_REMINDER);
        return PendingIntent.getBroadcast(
                appContext,
                REQUEST_CODE,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
    }
}
