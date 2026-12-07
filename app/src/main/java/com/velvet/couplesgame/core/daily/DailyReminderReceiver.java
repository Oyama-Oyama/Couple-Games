package com.velvet.couplesgame.core.daily;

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

/** Posts the once-a-day "question of the day" nudge; tapping it opens today's reveal. */
public final class DailyReminderReceiver extends BroadcastReceiver {

    public static final String ACTION_SHOW_REMINDER = "com.velvet.couplesgame.DAILY_REMINDER";
    public static final String CHANNEL_ID = "daily_question";
    private static final int NOTIFICATION_ID = 4101;

    @Override
    public void onReceive(Context context, Intent intent) {
        DailyReminderManager manager = new DailyReminderManager(context);
        if (!manager.isEnabled()) return;
        if (!NotificationManagerCompat.from(context).areNotificationsEnabled()) return;

        ensureChannel(context);

        Intent open = new Intent(context, GameActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_CLEAR_TOP
                | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        open.putExtra(GameActivity.EXTRA_NAVIGATE_TO, GameActivity.NAV_DAILY_REVEAL);
        PendingIntent contentIntent = PendingIntent.getActivity(
                context,
                NOTIFICATION_ID,
                open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );

        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_daily_question)
                .setContentTitle(context.getString(R.string.daily_reminder_notification_title))
                .setContentText(context.getString(R.string.daily_reminder_notification_body))
                .setStyle(new NotificationCompat.BigTextStyle()
                        .bigText(context.getString(R.string.daily_reminder_notification_body)))
                .setContentIntent(contentIntent)
                .setAutoCancel(true)
                .setPriority(NotificationCompat.PRIORITY_DEFAULT)
                .setCategory(NotificationCompat.CATEGORY_REMINDER);

        try {
            NotificationManagerCompat.from(context)
                    .notify(NOTIFICATION_ID, builder.build());
        } catch (SecurityException ignored) {
            // Notification permission revoked after scheduling: stay silent.
        }
    }

    /** Creates the channel once; safe to call from the app process too. */
    public static void ensureChannel(Context context) {
        NotificationManager manager =
                (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager == null) return;
        NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID,
                context.getString(R.string.daily_reminder_channel_name),
                NotificationManager.IMPORTANCE_DEFAULT
        );
        channel.setDescription(context.getString(R.string.daily_reminder_channel_desc));
        manager.createNotificationChannel(channel);
    }
}
