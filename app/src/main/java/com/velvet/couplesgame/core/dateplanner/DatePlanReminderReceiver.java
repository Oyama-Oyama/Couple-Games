package com.velvet.couplesgame.core.dateplanner;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import com.velvet.couplesgame.GameActivity;
import com.velvet.couplesgame.R;

/** Posts the "your date is starting" nudge for a saved date plan. */
public final class DatePlanReminderReceiver extends BroadcastReceiver {

    public static final String ACTION_SHOW_REMINDER = "com.velvet.couplesgame.DATE_PLAN_REMINDER";
    public static final String CHANNEL_ID = "date_plan";
    private static final int NOTIFICATION_ID = 4201;

    @Override
    public void onReceive(Context context, Intent intent) {
        ensureChannel(context);
        // This is a one-shot alarm; re-arm the next plan even if notifications
        // were disabled after the reminder was scheduled.
        new DatePlanReminderManager(context).scheduleNext();
        if (!NotificationManagerCompat.from(context).areNotificationsEnabled()) return;

        String title = intent != null
                ? intent.getStringExtra(DatePlanReminderManager.EXTRA_TITLE) : null;
        String body = context.getString(
                R.string.date_plan_notification_body_fmt,
                title != null && !title.isEmpty()
                        ? title : context.getString(R.string.date_plan_notification_title)
        );

        Intent open = new Intent(context, GameActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_CLEAR_TOP
                | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        open.putExtra(GameActivity.EXTRA_NAVIGATE_TO, GameActivity.NAV_DATE_PLANNER);
        PendingIntent contentIntent = PendingIntent.getActivity(
                context,
                NOTIFICATION_ID,
                open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );

        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_daily_question)
                .setContentTitle(context.getString(R.string.date_plan_notification_title))
                .setContentText(body)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
                .setContentIntent(contentIntent)
                .setAutoCancel(true)
                .setPriority(NotificationCompat.PRIORITY_DEFAULT)
                .setCategory(NotificationCompat.CATEGORY_REMINDER);

        try {
            NotificationManagerCompat.from(context).notify(NOTIFICATION_ID, builder.build());
        } catch (SecurityException ignored) {
            // Notification permission revoked after scheduling.
        }

    }

    public static void ensureChannel(Context context) {
        NotificationManager manager =
                (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager == null) return;
        NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID,
                context.getString(R.string.date_plan_channel_name),
                NotificationManager.IMPORTANCE_DEFAULT
        );
        channel.setDescription(context.getString(R.string.date_plan_channel_desc));
        manager.createNotificationChannel(channel);
    }
}
