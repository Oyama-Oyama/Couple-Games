package com.velvet.couplesgame.core.ai;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Tiny, fully offline statistical language model used to sanity-check AI-generated prompts.
 *
 * <p>It is trained at runtime from the app's own curated multilingual corpus (a few thousand
 * short sentences), so it ships no model file, needs no network and no native runtime. It
 * provides three services:
 * <ul>
 *   <li>character/word tokenisation that works for all eight shipped languages;</li>
 *   <li>a smoothed bigram score used as a "does this read like our copy?" filter;</li>
 *   <li>a multilingual developer-jargon blocklist so generated copy never sounds like a spec.</li>
 * </ul>
 */
public final class LocalTextModel {
    private static final char BIGRAM_SEP = '\u0001';
    private static final double ADD_ONE = 1.0;
    /** Precompiled: isPlausible runs for every generated candidate, so avoid recompiling. */
    private static final java.util.regex.Pattern SLOT_SPLIT =
            java.util.regex.Pattern.compile("\\{[a-zA-Z0-9_]+\\}");
    /** Allowed drop below the corpus' own average log-probability before a line is rejected. */
    private static final double PLAUSIBILITY_MARGIN = 1.15;

    private final String lang;
    private final boolean cjk;
    private final Map<String, Integer> unigram = new HashMap<>();
    private final Map<String, Integer> bigram = new HashMap<>();
    private final List<String> bannedTerms;
    private int vocab;
    private double baselineAvgLogProb = -6.0;

    private LocalTextModel(String lang) {
        this.lang = lang;
        this.cjk = isCjkLang(lang);
        this.bannedTerms = bannedTermsFor(lang);
    }

    public static LocalTextModel build(String lang, List<String> corpus) {
        LocalTextModel model = new LocalTextModel(lang);
        List<List<String>> trainingSentences = new ArrayList<>();
        for (String raw : corpus) {
            if (raw == null) continue;
            List<String> tokens = tokenize(raw, lang);
            if (tokens.size() < 2) continue;
            trainingSentences.add(tokens);
            for (int i = 0; i < tokens.size(); i++) {
                model.unigram.merge(tokens.get(i), 1, Integer::sum);
                if (i > 0) {
                    model.bigram.merge(tokens.get(i - 1) + BIGRAM_SEP + tokens.get(i), 1, Integer::sum);
                }
            }
        }
        model.vocab = Math.max(1, model.unigram.size());
        if (!trainingSentences.isEmpty()) {
            double total = 0.0;
            for (List<String> tokens : trainingSentences) {
                total += model.averageLogProb(tokens);
            }
            model.baselineAvgLogProb = total / trainingSentences.size();
        }
        return model;
    }

    public boolean isPlausible(String text) {
        if (text == null || text.isEmpty()) return false;
        // Score literal fragments only: slot placeholders are not natural-language tokens.
        String[] fragments = SLOT_SPLIT.split(text);
        double sum = 0.0;
        int pairs = 0;
        for (String fragment : fragments) {
            List<String> tokens = tokenize(fragment, lang);
            if (tokens.size() < 2) continue;
            sum += averageLogProb(tokens) * (tokens.size() - 1);
            pairs += tokens.size() - 1;
        }
        if (pairs < 3) return true; // Too short to judge reliably; structural guards handle it.
        double avg = sum / pairs;
        return avg >= baselineAvgLogProb - PLAUSIBILITY_MARGIN;
    }

    private double averageLogProb(List<String> tokens) {
        double logP = 0.0;
        int pairs = 0;
        for (int i = 1; i < tokens.size(); i++) {
            String prev = tokens.get(i - 1);
            String key = prev + BIGRAM_SEP + tokens.get(i);
            int pairCount = bigram.getOrDefault(key, 0);
            int prevCount = unigram.getOrDefault(prev, 0);
            double prob = (pairCount + ADD_ONE) / (prevCount + ADD_ONE * vocab);
            logP += Math.log(prob);
            pairs++;
        }
        return pairs == 0 ? 0.0 : logP / pairs;
    }

    /** True when the copy contains software/technical jargon that would read like a spec. */
    public boolean hasDeveloperTone(String text) {
        if (text == null || text.isEmpty()) return false;
        String lower = text.toLowerCase(Locale.ROOT);
        if (cjk || "ko".equals(lang)) {
            for (String term : bannedTerms) {
                if (lower.contains(term)) return true;
            }
            return false;
        }
        String padded = " " + String.join(" ", tokenize(lower, lang)) + " ";
        for (String term : bannedTerms) {
            if (padded.contains(" " + term + " ")) return true;
        }
        return false;
    }

    public String getLang() {
        return lang;
    }

    public boolean isCjk() {
        return cjk;
    }

    // ---- Text utilities shared with the generator ----

    public static boolean isCjkLang(String lang) {
        return "zh".equals(lang) || "zh_tw".equals(lang) || "ja".equals(lang);
    }

    public static List<String> tokenize(String text, String lang) {
        List<String> out = new ArrayList<>();
        if (text == null || text.isEmpty()) return out;
        String lower = text.toLowerCase(Locale.ROOT);
        if (isCjkLang(lang)) {
            for (int i = 0; i < lower.length(); ) {
                int cp = lower.codePointAt(i);
                i += Character.charCount(cp);
                if (isCjkChar(cp)) {
                    out.add(new String(Character.toChars(cp)));
                }
            }
            return out;
        }
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < lower.length(); ) {
            int cp = lower.codePointAt(i);
            i += Character.charCount(cp);
            if (Character.isLetterOrDigit(cp) || cp == '\'') {
                sb.appendCodePoint(cp);
            } else if (sb.length() > 0) {
                out.add(sb.toString());
                sb.setLength(0);
            }
        }
        if (sb.length() > 0) out.add(sb.toString());
        return out;
    }

    private static boolean isCjkChar(int cp) {
        return (cp >= 0x4E00 && cp <= 0x9FFF)
                || (cp >= 0x3400 && cp <= 0x4DBF)
                || (cp >= 0xF900 && cp <= 0xFAFF)
                || (cp >= 0x3040 && cp <= 0x309F)   // Hiragana
                || (cp >= 0x30A0 && cp <= 0x30FF)   // Katakana
                || cp == 0x3005 || cp == 0x30FC;
    }

    /** Aggressive normalisation used only for de-duplication. */
    public static String normalizeKey(String text) {
        if (text == null) return "";
        String lower = text.toLowerCase(Locale.ROOT);
        StringBuilder sb = new StringBuilder(lower.length());
        for (int i = 0; i < lower.length(); ) {
            int cp = lower.codePointAt(i);
            i += Character.charCount(cp);
            if (Character.isLetterOrDigit(cp)) sb.appendCodePoint(cp);
        }
        return sb.toString();
    }

    public static int clampTier(int tier) {
        return Math.max(1, Math.min(4, tier));
    }

    // ---- Developer-tone blocklist (kept conservative and multilingual) ----

    private static List<String> bannedTermsFor(String lang) {
        if ("zh".equals(lang) || "zh_tw".equals(lang)) {
            return Arrays.asList(
                    "系统", "系統", "模型", "参数", "參數", "配置", "设置", "設定", "提示词", "提示詞",
                    "生成", "算法", "演算法", "接口", "介面", "字段", "變數", "变量", "加载", "載入",
                    "数据", "資料", "模板", "範本", "文案", "功能", "点击", "點擊", "按钮", "按鈕",
                    "界面", "頁面", "页面", "自动", "自動", "识别", "識別", "输出", "輸出"
            );
        }
        if ("ja".equals(lang)) {
            return Arrays.asList(
                    "システム", "モデル", "パラメータ", "設定", "生成", "アルゴリズム", "機能",
                    "インターフェース", "ボタン", "クリック", "テンプレート", "データ", "プロンプト",
                    "自動", "出力", "認識"
            );
        }
        if ("ko".equals(lang)) {
            return Arrays.asList(
                    "시스템", "모델", "매개변수", "설정", "생성", "알고리즘", "기능", "인터페이스",
                    "버튼", "클릭", "템플릿", "데이터", "프롬프트", "자동", "출력"
            );
        }
        if ("es".equals(lang)) {
            return Arrays.asList(
                    "sistema", "modelo", "parámetro", "parametro", "configuración", "configuracion",
                    "ajuste", "generar", "generado", "algoritmo", "función", "funcion", "interfaz",
                    "clic", "plantilla", "datos", "prompt", "automático", "automatico"
            );
        }
        if ("fr".equals(lang)) {
            return Arrays.asList(
                    "système", "systeme", "modèle", "modele", "paramètre", "parametre", "configuration",
                    "réglage", "reglage", "générer", "generer", "algorithme", "fonction", "interface",
                    "clic", "données", "donnees", "prompt", "automatique"
            );
        }
        if ("pt".equals(lang)) {
            return Arrays.asList(
                    "sistema", "modelo", "parâmetro", "parametro", "configuração", "configuracao",
                    "ajuste", "gerar", "gerado", "algoritmo", "função", "funcao", "interface",
                    "clique", "dados", "prompt", "automático", "automatico"
            );
        }
        return Collections.unmodifiableList(Arrays.asList(
                "system", "model", "parameter", "config", "configuration", "settings",
                "prompt", "output", "generate", "generated", "algorithm", "function", "feature",
                "interface", "click", "json", "api", "url", "template", "dataset",
                "token", "automatic", "automatically", "recognition", "detection"
        ));
    }
}
