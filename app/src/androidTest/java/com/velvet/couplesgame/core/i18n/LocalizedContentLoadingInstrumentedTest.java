package com.velvet.couplesgame.core.i18n;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import android.content.Context;
import androidx.appcompat.app.AppCompatDelegate;
import androidx.core.os.LocaleListCompat;
import androidx.test.core.app.ApplicationProvider;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.ExtremeModesBundleDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.GeneratorBundleDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.IntimateModesBundleDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizRootDto;
import com.velvet.couplesgame.core.model.DeckMeta;
import com.velvet.couplesgame.core.model.DrawWord;
import java.util.List;
import java.util.Locale;
import org.junit.Test;
import org.junit.runner.RunWith;

@RunWith(AndroidJUnit4.class)
public class LocalizedContentLoadingInstrumentedTest {

    private static final String[] LANGUAGE_TAGS = {
            "en", "zh-CN", "zh-TW", "ja", "ko", "es", "pt-BR"
    };
    private static final String[] ASSET_DIRS = {
            "en", "zh", "zh_tw", "ja", "ko", "es", "pt"
    };

    @Test
    public void changingAppLocaleResolvesAndLoadsGamePromptsForEveryLanguage() {
        LocaleListCompat originalLocales = AppCompatDelegate.getApplicationLocales();
        Context context = ApplicationProvider.getApplicationContext();
        AssetContentLoader loader = new AssetContentLoader(context);

        try {
            for (int i = 0; i < LANGUAGE_TAGS.length; i++) {
                LocaleManager.switchLanguage(LANGUAGE_TAGS[i]);
                String langDir = LocaleManager.resolveAssetLangDir();
                assertEquals("asset locale for " + LANGUAGE_TAGS[i], ASSET_DIRS[i], langDir);
                loader.clearCache();

                List<DeckMeta> decks = loader.loadDecks();
                assertFalse("missing decks for " + langDir, decks.isEmpty());
                assertFalse("missing cards for " + langDir, decks.get(0).cards.isEmpty());
                assertFalse("blank deck prompt for " + langDir,
                        isBlank(decks.get(0).cards.get(0).text));

                List<DrawWord> drawWords = loader.loadDrawWords();
                assertFalse("missing draw words for " + langDir, drawWords.isEmpty());
                assertFalse("blank draw word for " + langDir,
                        isBlank(drawWords.get(0).word));

                QuizRootDto quiz = loader.loadCoupleQuiz();
                assertNotNull("missing quiz for " + langDir, quiz);
                assertFalse("missing quiz questions for " + langDir, quiz.questions.isEmpty());
                assertFalse("blank quiz prompt for " + langDir,
                        isBlank(quiz.questions.get(0).prompt));

                IntimateModesBundleDto intimate = loader.loadIntimateModes();
                assertNotNull("missing intimate modes for " + langDir, intimate);
                assertFalse("missing intimate prompts for " + langDir,
                        intimate.heartbeatPrompts.isEmpty());
                assertFalse("blank intimate prompt for " + langDir,
                        isBlank(intimate.heartbeatPrompts.get(0).text));

                ExtremeModesBundleDto extreme = loader.loadExtremeModes();
                assertNotNull("missing extreme modes for " + langDir, extreme);
                assertFalse("missing game prompts for " + langDir,
                        extreme.positions.isEmpty());
                assertFalse("blank game prompt for " + langDir,
                        isBlank(extreme.positions.get(0).setup));
            }
        } finally {
            AppCompatDelegate.setApplicationLocales(originalLocales);
        }
    }

    @Test(timeout = 120_000)
    public void languageSwitchBuildsGeneratorBundleQuicklyForEveryLocale() {
        LocaleListCompat originalLocales = AppCompatDelegate.getApplicationLocales();
        Context context = ApplicationProvider.getApplicationContext();
        AssetContentLoader loader = new AssetContentLoader(context);

        try {
            for (int i = 0; i < LANGUAGE_TAGS.length; i++) {
                LocaleManager.switchLanguage(LANGUAGE_TAGS[i]);
                assertEquals("asset locale for " + LANGUAGE_TAGS[i], ASSET_DIRS[i],
                        LocaleManager.resolveAssetLangDir());
                loader.clearCache();

                long startedNs = System.nanoTime();
                GeneratorBundleDto bundle = loader.loadGeneratorBundle();
                long elapsedMs = (System.nanoTime() - startedNs) / 1_000_000L;

                assertNotNull("missing generator bundle for " + ASSET_DIRS[i], bundle);
                assertFalse("missing templates for " + ASSET_DIRS[i], bundle.templates.isEmpty());
                for (int t = 0; t < bundle.templates.size(); t++) {
                    assertFalse("blank template for " + ASSET_DIRS[i],
                            isBlank(bundle.templates.get(t).pattern));
                }
                assertTrue("generator bundle build for " + ASSET_DIRS[i]
                                + " exceeded the time budget (" + elapsedMs + "ms)",
                        elapsedMs < 10_000L);
            }
        } finally {
            AppCompatDelegate.setApplicationLocales(originalLocales);
        }
    }

    @Test
    public void localeResolverSupportsScriptAndRegionFallbacks() {
        assertEquals("zh_tw",
                LocaleManager.resolveAssetLangDirForLocale(Locale.forLanguageTag("zh-Hant")));
        assertEquals("zh",
                LocaleManager.resolveAssetLangDirForLocale(Locale.forLanguageTag("zh-Hans")));
        assertEquals("en",
                LocaleManager.resolveAssetLangDirForLocale(Locale.forLanguageTag("pt-PT")));
    }

    @Test
    public void unsupportedAppLanguageSwitchFallsBackToEnglish() {
        LocaleListCompat originalLocales = AppCompatDelegate.getApplicationLocales();
        try {
            LocaleManager.switchLanguage("fr");
            assertEquals("en", LocaleManager.resolveAssetLangDir());
        } finally {
            AppCompatDelegate.setApplicationLocales(originalLocales);
        }
    }

    @Test
    public void unsupportedPersistedAppLanguageIsNormalizedToEnglish() {
        LocaleListCompat originalLocales = AppCompatDelegate.getApplicationLocales();
        try {
            AppCompatDelegate.setApplicationLocales(LocaleListCompat.forLanguageTags("fr"));
            LocaleManager.normalizeApplicationLocale();
            assertEquals("en", AppCompatDelegate.getApplicationLocales().toLanguageTags());
        } finally {
            AppCompatDelegate.setApplicationLocales(originalLocales);
        }
    }

    private static boolean isBlank(String value) {
        return value == null || value.trim().isEmpty();
    }
}
