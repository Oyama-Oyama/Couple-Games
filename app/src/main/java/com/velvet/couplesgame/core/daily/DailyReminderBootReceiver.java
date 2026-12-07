package com.velvet.couplesgame.core.daily;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import com.velvet.couplesgame.core.dateplanner.DatePlanReminderManager;

/** Re-arms the daily reminder and date-plan alarm after a reboot, app update or clock change. */
public final class DailyReminderBootReceiver extends BroadcastReceiver {

    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null || intent.getAction() == null) return;
        String action = intent.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(action)
                || Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)
                || Intent.ACTION_TIME_CHANGED.equals(action)
                || Intent.ACTION_TIMEZONE_CHANGED.equals(action)) {
            // Starting this receiver also runs Application.onCreate(), which restores the
            // launcher entry right after an update so dev/tooling launches keep working.
            new DailyReminderManager(context).scheduleIfEnabled();
            new DatePlanReminderManager(context).scheduleNext();
        }
    }
}
