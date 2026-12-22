package com.velvet.couplesgame.core.i18n;

import androidx.appcompat.app.AppCompatDelegate;
import androidx.core.os.LocaleListCompat;
import java.util.Locale;

/**
 * Manages in-app per-locale switching across the seven supported languages.
 */
public final class LocaleManager {
    public static final String LANG_EN = "en";
    public static final String LANG_ZH_CN = "zh-CN";
    public static final String LANG_ZH_TW = "zh-TW";
    public static final String LANG_JA = "ja";
    public static final String LANG_KO = "ko";
    public static final String LANG_ES = "es";
    public static final String LANG_PT_BR = "pt-BR";

    /** Legacy alias kept for compatibility. */
    public static final String LANG_ZH = LANG_ZH_CN;

    private static final String[] SUPPORTED_LANGUAGE_TAGS = {
            LANG_EN, LANG_ZH_CN, LANG_ZH_TW, LANG_JA, LANG_KO, LANG_ES, LANG_PT_BR
    };

    private LocaleManager() {}

    public static void switchLanguage(String languageTag) {
        String supportedTag = LANG_EN;
        for (String tag : SUPPORTED_LANGUAGE_TAGS) {
            if (tag.equalsIgnoreCase(languageTag)) {
                supportedTag = tag;
                break;
            }
        }
        LocaleListCompat locales = LocaleListCompat.forLanguageTags(supportedTag);
        AppCompatDelegate.setApplicationLocales(locales);
    }

    public static void normalizeApplicationLocale() {
        LocaleListCompat current = AppCompatDelegate.getApplicationLocales();
        if (!current.isEmpty() && !isSupportedLocale(current.get(0))) {
            switchLanguage(LANG_EN);
        }
    }

    public static String resolveAssetLangDir() {
        LocaleListCompat current = AppCompatDelegate.getApplicationLocales();
        Locale locale = !current.isEmpty() ? current.get(0) : Locale.getDefault();
        return resolveAssetLangDirForLocale(locale);
    }

    private static boolean isSupportedLocale(Locale locale) {
        String language = locale.getLanguage();
        if ("en".equals(language) || "es".equals(language)
                || "ja".equals(language) || "ko".equals(language)
                || "zh".equals(language)) {
            return true;
        }
        return "pt".equals(language) && "BR".equalsIgnoreCase(locale.getCountry());
    }

    /** Pure-Java resolver mapping Android Locale instances to assets/content/{dir}/ folders. */
    public static String resolveAssetLangDirForLocale(Locale locale) {
        if (locale == null) return "en";
        String lang = locale.getLanguage();
        if ("zh".equals(lang)) {
            String country = locale.getCountry();
            String script = locale.getScript();
            if ("TW".equalsIgnoreCase(country)
                    || "HK".equalsIgnoreCase(country)
                    || "MO".equalsIgnoreCase(country)
                    || "Hant".equalsIgnoreCase(script)) {
                return "zh_tw";
            }
            return "zh";
        }
        if ("ja".equals(lang)) return "ja";
        if ("ko".equals(lang)) return "ko";
        if ("es".equals(lang)) return "es";
        if ("pt".equals(lang) && "BR".equalsIgnoreCase(locale.getCountry())) return "pt";
        return "en";
    }
}
