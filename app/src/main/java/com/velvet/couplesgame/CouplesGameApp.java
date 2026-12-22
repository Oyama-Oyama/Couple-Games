package com.velvet.couplesgame;

import android.app.Application;
import android.os.Build;
import com.velvet.couplesgame.core.backup.AppBackupManager;
import com.velvet.couplesgame.core.daily.DailyReminderReceiver;
import com.velvet.couplesgame.core.dateplanner.DatePlanReminderReceiver;
import com.velvet.couplesgame.core.i18n.LocaleManager;
import java.io.BufferedReader;
import java.io.FileReader;

public class CouplesGameApp extends Application {
    private AppContainer appContainer;

    @Override
    public void onCreate() {
        super.onCreate();
        // The restart helper lives in its own process; only the main process owns data.
        if (!isMainProcess()) return;
        LocaleManager.normalizeApplicationLocale();
        // Apply a restored backup before any database or preference file is opened.
        AppBackupManager.applyPendingRestore(this);
        appContainer = new AppContainer(this);
        appContainer.disguiseIconManager.ensureConsistentState();
        DailyReminderReceiver.ensureChannel(this);
        DatePlanReminderReceiver.ensureChannel(this);
    }

    public AppContainer getContainer() {
        return appContainer;
    }

    private boolean isMainProcess() {
        String mainProcess = getApplicationInfo().processName;
        String current = null;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            current = Application.getProcessName();
        } else {
            try (BufferedReader reader = new BufferedReader(new FileReader("/proc/self/cmdline"))) {
                current = reader.readLine();
            } catch (Exception ignored) {
                // Fall back to treating this as the main process.
            }
        }
        return current == null || mainProcess.equals(current.trim());
    }
}
