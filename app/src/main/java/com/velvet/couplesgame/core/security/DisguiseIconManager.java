package com.velvet.couplesgame.core.security;

import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;

/**
 * Switches the launcher entry between the real icon and five discreet disguises.
 *
 * <p>Visible aliases ({@code .LauncherStock}, {@code .LauncherNotes}, ...) all target
 * {@code GameActivity}; exactly one is enabled at a time.
 *
 * <p>Two entries are never touched by switching:
 * <ul>
 *     <li>{@code .MainActivity} is the pre-disguise component name kept as an
 *     always-enabled, explicit-only alias (no launcher filter). Old home-screen shortcuts,
 *     Android Studio run configurations and {@code am start -n .../.MainActivity} keep
 *     resolving under every disguise, and it never adds a second home-screen icon.</li>
 *     <li>{@code .LauncherDefault} is a hidden, always-enabled alias (its intent filter
 *     carries a data scheme, so launchers ignore it) used for explicit launches too.</li>
 * </ul>
 */
public final class DisguiseIconManager {

    public static final String OPTION_DEFAULT = "default";
    private static final String[] OPTIONS = {
            OPTION_DEFAULT, "notes", "calendar", "weather", "photos", "music"
    };
    private static final String PREF_NAME = "velvet_disguise_icon";
    private static final String KEY_SELECTED = "selected";
    /** Visible default entry used when no disguise is selected. */
    private static final String DEFAULT_COMPONENT = ".LauncherStock";
    /** Legacy name kept permanently enabled so old shortcuts and tooling never break. */
    private static final String LEGACY_COMPONENT = ".MainActivity";
    /** Hidden entry kept enabled so explicit launches always resolve. */
    private static final String DEVELOPER_COMPONENT = ".LauncherDefault";

    private final Context appContext;
    private final PackageManager packageManager;
    private final SharedPreferences prefs;
    private final ComponentName[] components;
    private final ComponentName developerEntry;
    private final ComponentName legacyEntry;

    public DisguiseIconManager(Context context) {
        this.appContext = context.getApplicationContext();
        this.packageManager = appContext.getPackageManager();
        this.prefs = appContext.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
        String packageName = appContext.getPackageName();
        this.developerEntry = new ComponentName(packageName, packageName + DEVELOPER_COMPONENT);
        this.legacyEntry = new ComponentName(packageName, packageName + LEGACY_COMPONENT);
        this.components = new ComponentName[OPTIONS.length];
        for (int i = 0; i < OPTIONS.length; i++) {
            components[i] = new ComponentName(packageName, componentName(packageName, OPTIONS[i]));
        }
    }

    public String[] getOptionIds() {
        return OPTIONS.clone();
    }

    public String getSelectedOption() {
        String selected = prefs.getString(KEY_SELECTED, OPTION_DEFAULT);
        return isKnown(selected) ? selected : OPTION_DEFAULT;
    }

    /** Called at startup and after an update so a stale disabled state is repaired. */
    public void ensureConsistentState() {
        String selected = getSelectedOption();
        prefs.edit().putString(KEY_SELECTED, selected).apply();
        applySelection(selected);
    }

    public boolean setOption(String optionId) {
        if (!isKnown(optionId)) return false;
        if (!applySelection(optionId)) return false;
        prefs.edit().putString(KEY_SELECTED, optionId).apply();
        return true;
    }

    private boolean applySelection(String selected) {
        try {
            // These two entries are fixed: they must stay launchable in every disguise
            // state (old shortcuts, Android Studio, `am start -n`), so never disable them.
            packageManager.setComponentEnabledSetting(
                    developerEntry,
                    PackageManager.COMPONENT_ENABLED_STATE_ENABLED,
                    PackageManager.DONT_KILL_APP
            );
            packageManager.setComponentEnabledSetting(
                    legacyEntry,
                    PackageManager.COMPONENT_ENABLED_STATE_ENABLED,
                    PackageManager.DONT_KILL_APP
            );
            for (int i = 0; i < OPTIONS.length; i++) {
                packageManager.setComponentEnabledSetting(
                        components[i],
                        OPTIONS[i].equals(selected)
                                ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED
                                : PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
                        PackageManager.DONT_KILL_APP
                );
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private static String componentName(String packageName, String optionId) {
        if (OPTION_DEFAULT.equals(optionId)) {
            return packageName + DEFAULT_COMPONENT;
        }
        return packageName + ".Launcher" + capitalize(optionId);
    }

    private static boolean isKnown(String optionId) {
        for (String option : OPTIONS) {
            if (option.equals(optionId)) return true;
        }
        return false;
    }

    private static String capitalize(String value) {
        if (value == null || value.isEmpty()) return value;
        return Character.toUpperCase(value.charAt(0)) + value.substring(1);
    }
}
