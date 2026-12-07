package com.velvet.couplesgame.widget;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;
import com.velvet.couplesgame.GameActivity;
import com.velvet.couplesgame.R;
import com.velvet.couplesgame.core.profile.CoupleProfileManager;

/** Home-screen countdown for the couple's anniversary. Reads only local profile data. */
public class AnniversaryWidgetProvider extends AppWidgetProvider {
    public static void refreshAll(Context context) {
        AppWidgetManager manager = AppWidgetManager.getInstance(context);
        ComponentName component = new ComponentName(context, AnniversaryWidgetProvider.class);
        int[] ids = manager.getAppWidgetIds(component);
        for (int id : ids) {
            update(context, manager, id);
        }
    }

    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] appWidgetIds) {
        for (int id : appWidgetIds) {
            update(context, manager, id);
        }
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        super.onReceive(context, intent);
        if (intent != null && (Intent.ACTION_DATE_CHANGED.equals(intent.getAction())
                || Intent.ACTION_TIMEZONE_CHANGED.equals(intent.getAction())
                || Intent.ACTION_TIME_CHANGED.equals(intent.getAction()))) {
            refreshAll(context);
        }
    }

    private static void update(Context context, AppWidgetManager manager, int widgetId) {
        CoupleProfileManager profile = new CoupleProfileManager(context);
        CoupleProfileManager.CoupleState state = profile.getState();
        int daysTogether = CoupleProfileManager.daysTogetherFrom(state.togetherSince);
        int countdown = CoupleProfileManager.anniversaryCountdownFrom(state.togetherSince);

        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.widget_anniversary);
        views.setTextViewText(R.id.tv_widget_title, context.getString(R.string.widget_anniversary_label));
        if (daysTogether < 0 || countdown < 0) {
            views.setTextViewText(R.id.tv_widget_count, "—");
            views.setTextViewText(R.id.tv_widget_caption, context.getString(R.string.widget_anniversary_unset));
        } else if (countdown == 0) {
            views.setTextViewText(R.id.tv_widget_count, context.getString(R.string.widget_anniversary_today_count));
            views.setTextViewText(R.id.tv_widget_caption,
                    context.getString(R.string.widget_anniversary_today, daysTogether));
        } else {
            views.setTextViewText(R.id.tv_widget_count, String.valueOf(countdown));
            views.setTextViewText(R.id.tv_widget_caption,
                    context.getString(R.string.widget_anniversary_caption, daysTogether));
        }

        Intent open = new Intent(context, GameActivity.class);
        PendingIntent pending = PendingIntent.getActivity(
                context, widgetId, open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        views.setOnClickPendingIntent(R.id.widget_anniversary_root, pending);
        manager.updateAppWidget(widgetId, views);
    }
}
