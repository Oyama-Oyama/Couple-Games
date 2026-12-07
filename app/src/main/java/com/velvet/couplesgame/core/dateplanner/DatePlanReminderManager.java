package com.velvet.couplesgame.core.dateplanner;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import java.time.LocalDate;
import java.time.ZoneId;

/**
 * Arms a single alarm for the nearest upcoming date plan that has reminders enabled.
 *
 * <p>Re-arming picks the soonest future plan, so saving, replacing or removing a plan only needs
 * one call to {@link #scheduleNext()}. Uses {@link AlarmManager#setAndAllowWhileIdle} to avoid the
 * exact-alarm permission while still delivering close to the chosen time slot.
 */
public final class DatePlanReminderManager {

    public static final String EXTRA_TITLE = "plan_title";
    public static final String EXTRA_DATE = "plan_date";
    private static final int REQUEST_CODE = 7201;

    private final Context appContext;
    private final DatePlanManager planManager;

    public DatePlanReminderManager(Context context) {
        this.appContext = context.getApplicationContext();
        this.planManager = new DatePlanManager(appContext);
    }

    public void scheduleNext() {
        AlarmManager alarmManager =
                (AlarmManager) appContext.getSystemService(Context.ALARM_SERVICE);
        if (alarmManager == null) return;

        long now = System.currentTimeMillis();
        DatePlanManager.Plan next = null;
        long nextAt = Long.MAX_VALUE;
        for (DatePlanManager.Plan plan : planManager.getPlans()) {
            if (plan == null || !plan.remind) continue;
            long at = reminderMillis(plan);
            if (at > now && at < nextAt) {
                nextAt = at;
                next = plan;
            }
        }

        alarmManager.cancel(buildPendingIntent(null, null));
        if (next == null) return;

        try {
            alarmManager.setAndAllowWhileIdle(
                    AlarmManager.RTC_WAKEUP,
                    nextAt,
                    buildPendingIntent(next.title, next.dateIso)
            );
        } catch (SecurityException ignored) {
            // Reminders are a convenience; never crash the app if the OEM blocks the alarm.
        }
    }

    /** Epoch millis of the plan's start slot in the device timezone. */
    public static long reminderMillis(DatePlanManager.Plan plan) {
        if (plan == null) return 0L;
        LocalDate date = plan.getDate();
        if (date == null) return 0L;
        return date.atTime(hourForSlot(plan.slot), 0)
                .atZone(ZoneId.systemDefault())
                .toInstant()
                .toEpochMilli();
    }

    public static int hourForSlot(String slot) {
        if ("day".equals(slot)) return 11;
        if ("night".equals(slot)) return 21;
        return 18;
    }

    private PendingIntent buildPendingIntent(String title, String dateIso) {
        Intent intent = new Intent(appContext, DatePlanReminderReceiver.class);
        intent.setAction(DatePlanReminderReceiver.ACTION_SHOW_REMINDER);
        if (title != null) intent.putExtra(EXTRA_TITLE, title);
        if (dateIso != null) intent.putExtra(EXTRA_DATE, dateIso);
        return PendingIntent.getBroadcast(
                appContext,
                REQUEST_CODE,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
    }
}
