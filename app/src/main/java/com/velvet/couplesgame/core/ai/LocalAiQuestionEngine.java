package com.velvet.couplesgame.core.ai;

import com.google.gson.Gson;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.CardDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.DeckDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.DecksRootDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.GeneratorBundleDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.ModeTemplateDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizQuestionDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.QuizRootDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.TemplateDto;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Fully offline, on-device "AI" question generator.
 *
 * <p>The app ships a large hand-curated multilingual corpus. This engine builds a tiny
 * statistical model from that corpus at runtime and uses it to <b>generate new prompts</b>
 * without any network, native library or bundled LLM weights:
 * <ol>
 *   <li><b>Slot lifting</b> – natural corpus sentences are turned into reusable templates by
 *       replacing known slot values (body parts, actions, settings …) with placeholders, so the
 *       existing synthesizer can emit fresh, grammar-correct variants;</li>
 *   <li><b>Clause recombination</b> – mode-specific templates are renewed by swapping whole
 *       human-written clauses between seeds of the same game mode;</li>
 *   <li><b>Quiz re-framing</b> – new four-option questions are produced by grafting a natural
 *       scene-setter onto an existing interrogative core while keeping that core's own answer
 *       options, so every generated question stays semantically coherent.</li>
 * </ol>
 * Every candidate passes the {@link LocalTextModel} plausibility check, a developer-jargon
 * blocklist, slot-integrity validation and corpus de-duplication before it is accepted.
 */
public final class LocalAiQuestionEngine {

    /** Reads a UTF-8 asset by path; returns null when absent. Keeps this class Android-free. */
    public interface CorpusSource {
        String read(String assetPath);
    }

    private static final int GENERIC_TARGET = 160;
    private static final int MODE_TARGET = 6;
    private static final int QUIZ_TARGET = 40;
    private static final int MAX_CASTS_PER_TEXT = 4;
    private static final int MAX_CACHED_LANGS = 2;

    private static final Pattern SLOT_PATTERN = Pattern.compile("\\{([a-zA-Z0-9_]+)\\}");

    // Constant clean-up patterns precompiled once: cleanText runs for every generated
    // candidate, and compiling these per call is very expensive on Android's ICU regex.
    private static final Pattern MULTI_SPACE = Pattern.compile("\\s{2,}");
    private static final Pattern SPACE_BEFORE_PUNCT =
            Pattern.compile("\\s+([，,。.！!？?；;、])");
    private static final Pattern REPEATED_COMMA = Pattern.compile("([，,、]){2,}");
    private static final Pattern REPEATED_PERIOD = Pattern.compile("([。.]){2,}");
    private static final Pattern REPEATED_EXCLAMATION = Pattern.compile("([！!？?]){2,}");
    private static final Pattern LEADING_PUNCT = Pattern.compile("^[，,、。.！!？?；;\\s]+");
    private static final Pattern COMMA_WITHOUT_SPACE = Pattern.compile("([,;:])(?=[^\\s])");
    private static final Pattern SENTENCE_WITHOUT_SPACE =
            Pattern.compile("([.!?])(?=[\\p{L}])");

    /**
     * Only concrete noun / simple-verb slots are safe to lift from raw corpus sentences.
     * Clause-shaped slots (constraint, tempo_rule, touch_contrast …) would break syntax when
     * spliced into an arbitrary sentence position, so they are never lifted.
     */
    private static final Set<String> CASTABLE_SLOTS = new HashSet<>(Arrays.asList(
            "safe_zone", "intimate_zone", "explore_start", "explore_end", "room_spot",
            "date_setting", "garment_piece", "intimate_pose", "sensory_item", "action_bold"
    ));

    /** Catches the most common English grammar break produced by splicing ("want me to resting …"). */
    private static final Pattern EN_GERUND_BREAK =
            Pattern.compile("(?i)\\bto\\s+(?:\\w+\\s+)?\\w+ing\\b");

    /** Catches clauses spliced after a preposition in Romance languages ("con Mantén …"). */
    private static final Pattern SPLICED_PREPOSITION = Pattern.compile(
            "(?i)\\b(con|avec|com|with)\\s+[A-ZÁÉÍÓÚÀÂÇÉÊËÎÏÔÛÜÑ]");

    private static final char[] CLAUSE_SEPARATORS = {
            '，', '、', ',', '。', '.', '！', '!', '？', '?', '；', ';', '—', '…'
    };

    private final CorpusSource source;
    private final Gson gson = new Gson();
    private final Map<String, LangData> cache = Collections.synchronizedMap(
            new LinkedHashMap<String, LangData>(4, 0.75f, true) {
                @Override
                protected boolean removeEldestEntry(Map.Entry<String, LangData> eldest) {
                    return size() > MAX_CACHED_LANGS;
                }
            });

    public LocalAiQuestionEngine(CorpusSource source) {
        this.source = source;
    }

    /**
     * Appends AI-generated templates to a generator bundle in place. Safe to call more than once.
     * Any failure is swallowed: content loading must never break because of generation.
     */
    public void enrich(GeneratorBundleDto bundle, String langDir) {
        if (bundle == null) return;
        if (bundle.aiEnriched) return;
        try {
            LangData data = data(langDir);
            Random mixRandom = new Random(seedFor(data.lang, "mix"));

            // Curated templates stay first-class; AI templates are folded in with a capped,
            // interleaved share instead of being appended as a trailing block.
            List<TemplateDto> curatedTemplates = bundle.templates != null
                    ? new ArrayList<>(bundle.templates) : new ArrayList<>();
            bundle.templates = AiMixPolicy.mix(curatedTemplates, data.aiGeneric,
                    t -> t != null ? t.id : null,
                    t -> t != null ? t.pattern : null,
                    mixRandom);

            Map<String, List<ModeTemplateDto>> curatedModes = bundle.modeTemplates;
            Set<String> keys = new LinkedHashSet<>();
            if (curatedModes != null) keys.addAll(curatedModes.keySet());
            keys.addAll(data.aiModes.keySet());

            Map<String, List<ModeTemplateDto>> modes = new LinkedHashMap<>();
            for (String key : keys) {
                List<ModeTemplateDto> curatedGroup =
                        curatedModes != null && curatedModes.get(key) != null
                                ? curatedModes.get(key) : Collections.emptyList();
                List<ModeTemplateDto> aiGroup = data.aiModes.containsKey(key)
                        ? data.aiModes.get(key) : Collections.emptyList();
                List<ModeTemplateDto> mixed = AiMixPolicy.mix(curatedGroup, aiGroup,
                        m -> m != null ? m.id : null,
                        m -> m != null ? m.pattern : null,
                        new Random(seedFor(data.lang, "mix-mode-" + key)));
                if (!mixed.isEmpty()) modes.put(key, mixed);
            }
            bundle.modeTemplates = modes;
            bundle.aiEnriched = true;
        } catch (Throwable ignored) {
            // Offline generation is an enhancement only; keep curated content working.
        }
    }

    /** Returns cached AI quiz questions for the language (never null). */
    public List<QuizQuestionDto> generateQuizQuestions(String langDir, int max) {
        try {
            LangData data = data(langDir);
            if (max <= 0 || data.aiQuiz.size() <= max) {
                return new ArrayList<>(data.aiQuiz);
            }
            return new ArrayList<>(data.aiQuiz.subList(0, max));
        } catch (Throwable ignored) {
            return Collections.emptyList();
        }
    }

    // ---- Per-language data ----

    /** Drops every built language model so the next call rebuilds from the assets on disk. */
    public synchronized void clearCache() {
        cache.clear();
    }

    /**
     * Synchronised so a burst of parallel loads builds each language model only once.
     * The heavy work happens under this monitor rather than a map bin lock, so other
     * content loads are never blocked on a partially built entry.
     */
    private synchronized LangData data(String lang) {
        LangData cached = cache.get(lang);
        if (cached != null) return cached;
        GeneratorBundleDto gen = readJson(lang, "generator_templates.json",
                GeneratorBundleDto.class);
        DecksRootDto decks = readJson(lang, "decks.json", DecksRootDto.class);
        QuizRootDto quiz = readJson(lang, "couple_quiz.json", QuizRootDto.class);
        LangData built = buildData(lang, gen, decks, quiz);
        cache.put(lang, built);
        return built;
    }

    private <T> T readJson(String lang, String file, Class<T> clazz) {
        String text = source.read("content/" + lang + "/" + file);
        if (text == null && !"en".equals(lang)) {
            text = source.read("content/en/" + file);
        }
        if (text == null) return null;
        try {
            return gson.fromJson(text, clazz);
        } catch (RuntimeException ex) {
            return null;
        }
    }

    private static final class LangData {
        final String lang;
        final boolean cjk;
        final boolean korean;
        final Map<String, List<String>> slots;
        final Set<String> slotKeys;
        final List<SlotEntry> castable;
        final Map<String, List<ModeTemplateDto>> seeds;
        final List<TemplateDto> baseTemplates;
        final List<QuizEntry> quizEntries;
        final LocalTextModel lm;
        final Set<String> known;
        final Set<String> knownPrompts;
        final List<TemplateDto> aiGeneric = new ArrayList<>();
        final Map<String, List<ModeTemplateDto>> aiModes = new LinkedHashMap<>();
        final List<QuizQuestionDto> aiQuiz = new ArrayList<>();

        LangData(String lang, GeneratorBundleDto gen, DecksRootDto decks, QuizRootDto quiz,
                 LocalTextModel lm) {
            this.lang = lang;
            this.cjk = LocalTextModel.isCjkLang(lang);
            this.korean = "ko".equals(lang);
            this.lm = lm;
            this.slots = gen != null && gen.slots != null
                    ? new LinkedHashMap<>(gen.slots) : new LinkedHashMap<>();
            this.slotKeys = new HashSet<>(this.slots.keySet());
            this.castable = buildCastable(this.slots, this.cjk);
            this.seeds = gen != null && gen.modeTemplates != null
                    ? gen.modeTemplates : Collections.emptyMap();
            this.baseTemplates = gen != null && gen.templates != null
                    ? gen.templates : Collections.emptyList();
            this.known = new HashSet<>();
            this.knownPrompts = new HashSet<>();
            this.quizEntries = new ArrayList<>();

            if (gen != null) {
                if (gen.templates != null) {
                    for (TemplateDto t : gen.templates) {
                        if (t != null) remember(t.pattern);
                    }
                }
                if (gen.modeTemplates != null) {
                    for (List<ModeTemplateDto> group : gen.modeTemplates.values()) {
                        if (group == null) continue;
                        for (ModeTemplateDto m : group) {
                            if (m == null) continue;
                            remember(m.pattern);
                            remember(m.title);
                            remember(m.secondaryPattern);
                        }
                    }
                }
            }
            if (decks != null && decks.decks != null) {
                for (DeckDto deck : decks.decks) {
                    if (deck == null || deck.cards == null) continue;
                    for (CardDto card : deck.cards) {
                        if (card != null) remember(card.text);
                    }
                }
            }
            if (quiz != null && quiz.questions != null) {
                for (QuizQuestionDto q : quiz.questions) {
                    if (q == null || q.prompt == null || q.options == null) continue;
                    remember(q.prompt);
                    String promptKey = LocalTextModel.normalizeKey(q.prompt);
                    knownPrompts.add(promptKey);
                    for (String opt : q.options) remember(opt);
                    Set<String> optionTokens = new HashSet<>();
                    List<String> optionNorms = new ArrayList<>();
                    for (String opt : q.options) {
                        if (opt == null) continue;
                        optionNorms.add(LocalTextModel.normalizeKey(opt));
                        optionTokens.addAll(contentTokens(opt, lang));
                    }
                    Split split = splitPrefixCore(q.prompt, lang, cjk);
                    quizEntries.add(new QuizEntry(q, optionTokens, optionNorms, split));
                }
            }
        }

        private void remember(String text) {
            if (text == null || text.trim().isEmpty()) return;
            known.add(LocalTextModel.normalizeKey(text));
        }

        private static List<SlotEntry> buildCastable(Map<String, List<String>> slots, boolean cjk) {
            int minLen = cjk ? 2 : 4;
            List<SlotEntry> list = new ArrayList<>();
            Set<String> seenValues = new HashSet<>();
            for (Map.Entry<String, List<String>> entry : slots.entrySet()) {
                String key = entry.getKey();
                if (key == null || !CASTABLE_SLOTS.contains(key)) continue;
                List<String> values = entry.getValue();
                if (values == null) continue;
                for (String value : values) {
                    if (value == null) continue;
                    String v = value.trim();
                    if (v.length() < minLen) continue;
                    String norm = LocalTextModel.normalizeKey(v);
                    if (norm.isEmpty() || !seenValues.add(norm)) continue;
                    list.add(new SlotEntry(v, key, cjk));
                }
            }
            // Longest values first so "collarbone hollow" is lifted before "collarbone".
            list.sort((a, b) -> Integer.compare(b.value.length(), a.value.length()));
            return list;
        }
    }

    private static final class SlotEntry {
        final String value;
        final String key;
        final String lowerValue;
        /** Whole-word matcher for this slot value; null for CJK (plain indexOf is used). */
        final Pattern boundary;

        SlotEntry(String value, String key, boolean cjk) {
            this.value = value;
            this.key = key;
            this.lowerValue = cjk ? null : value.toLowerCase(Locale.ROOT);
            this.boundary = cjk ? null : Pattern.compile(
                    "(?<![\\p{L}\\p{N}])" + Pattern.quote(value) + "(?![\\p{L}\\p{N}])",
                    Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
        }
    }

    private static final class Seg {
        String core;
        String sep;

        Seg(String core, String sep) {
            this.core = core;
            this.sep = sep;
        }
    }

    private static final class Split {
        final String prefix;
        final String core;

        Split(String prefix, String core) {
            this.prefix = prefix;
            this.core = core;
        }
    }

    private static final class QuizEntry {
        final QuizQuestionDto question;
        final Set<String> optionTokens;
        final List<String> optionNorms;
        final Split split;

        QuizEntry(QuizQuestionDto question, Set<String> optionTokens, List<String> optionNorms,
                  Split split) {
            this.question = question;
            this.optionTokens = optionTokens;
            this.optionNorms = optionNorms;
            this.split = split;
        }

        int tier() {
            return LocalTextModel.clampTier(question.tier);
        }

        List<String> tags() {
            return question.tags;
        }
    }

    // ---- Generation pipeline ----

    private LangData buildData(String lang, GeneratorBundleDto gen, DecksRootDto decks,
                               QuizRootDto quiz) {
        List<String> corpus = new ArrayList<>();
        if (gen != null) {
            if (gen.templates != null) {
                for (TemplateDto t : gen.templates) if (t != null) corpus.add(t.pattern);
            }
            if (gen.modeTemplates != null) {
                for (List<ModeTemplateDto> group : gen.modeTemplates.values()) {
                    if (group == null) continue;
                    for (ModeTemplateDto m : group) {
                        if (m == null) continue;
                        corpus.add(m.pattern);
                        corpus.add(m.title);
                        corpus.add(m.secondaryPattern);
                    }
                }
            }
        }
        if (decks != null && decks.decks != null) {
            for (DeckDto deck : decks.decks) {
                if (deck == null || deck.cards == null) continue;
                for (CardDto card : deck.cards) if (card != null) corpus.add(card.text);
            }
        }
        if (quiz != null && quiz.questions != null) {
            for (QuizQuestionDto q : quiz.questions) {
                if (q == null) continue;
                corpus.add(q.prompt);
                if (q.options != null) corpus.addAll(q.options);
            }
        }
        LocalTextModel lm = LocalTextModel.build(lang, corpus);
        LangData data = new LangData(lang, gen, decks, quiz, lm);
        generateGeneric(data, decks);
        generateModeVariants(data);
        generateQuiz(data);
        return data;
    }

    private void generateGeneric(LangData data, DecksRootDto decks) {
        List<SourceCard> sources = new ArrayList<>();
        if (decks != null && decks.decks != null) {
            for (DeckDto deck : decks.decks) {
                if (deck == null || deck.cards == null) continue;
                for (CardDto card : deck.cards) {
                    if (card == null || card.text == null) continue;
                    if ("DESIRE_MATCH".equals(card.type)) continue;
                    sources.add(new SourceCard(card.text, card.tier, card.type, card.tags,
                            card.durationSec));
                }
            }
        }
        for (TemplateDto t : data.baseTemplates) {
            if (t == null || t.pattern == null) continue;
            sources.add(new SourceCard(t.pattern, t.tier, t.type, t.tags, t.durationSec));
        }
        Collections.shuffle(sources, new Random(seedFor(data.lang, "generic")));

        int index = 0;
        for (SourceCard source : sources) {
            if (data.aiGeneric.size() >= GENERIC_TARGET) break;
            String lifted = liftSlots(source.text, data);
            if (lifted == null) continue;
            if (!validPattern(lifted, data, null, true)) continue;
            String norm = LocalTextModel.normalizeKey(lifted);
            if (!data.known.add(norm)) continue;

            TemplateDto dto = new TemplateDto();
            dto.id = "gen_tpl_" + data.lang + "_" + (index++);
            dto.tier = LocalTextModel.clampTier(source.tier);
            dto.type = source.type != null ? source.type : "TRUTH";
            dto.tags = source.tags;
            dto.durationSec = Math.max(0, source.durationSec);
            dto.pattern = lifted;
            data.aiGeneric.add(dto);
        }
    }

    private void generateModeVariants(LangData data) {
        Random random = new Random(seedFor(data.lang, "modes"));
        for (Map.Entry<String, List<ModeTemplateDto>> entry : data.seeds.entrySet()) {
            String modeKey = entry.getKey();
            List<ModeTemplateDto> seeds = entry.getValue();
            if (seeds == null || seeds.size() < 2) continue;
            String requiredSlot = requiredSlotFor(modeKey);

            List<ModeTemplateDto> out = new ArrayList<>();
            int attempts = MODE_TARGET * 32;
            while (out.size() < MODE_TARGET && attempts-- > 0) {
                ModeTemplateDto a = seeds.get(random.nextInt(seeds.size()));
                ModeTemplateDto b = seeds.get(random.nextInt(seeds.size()));
                if (a == b || a.pattern == null || b.pattern == null) continue;

                String variant = crossover(a.pattern, b.pattern, data, requiredSlot);
                if (variant == null) continue;
                if (variant.equals(a.pattern)) continue;
                if (!validPattern(variant, data, requiredSlot, true)) continue;

                String norm = LocalTextModel.normalizeKey(variant);
                if (!data.known.add(norm)) continue;

                ModeTemplateDto dto = copy(a, "gen_" + modeKey + "_" + data.lang + "_" + out.size(),
                        variant);
                out.add(dto);
            }
            if (!out.isEmpty()) {
                data.aiModes.put(modeKey, out);
            }
        }
    }

    private void generateQuiz(LangData data) {
        if (data.quizEntries.size() < 4) return;
        List<QuizEntry> prefixable = new ArrayList<>();
        for (QuizEntry entry : data.quizEntries) {
            if (entry.split != null) prefixable.add(entry);
        }
        if (prefixable.isEmpty()) return;

        Random random = new Random(seedFor(data.lang, "quiz"));
        Set<String> promptSeen = new HashSet<>(data.knownPrompts);
        Set<String> cardSeen = new HashSet<>();
        int attempts = QUIZ_TARGET * 60;
        int index = 0;

        while (data.aiQuiz.size() < QUIZ_TARGET && attempts-- > 0) {
            QuizEntry prefixSource = prefixable.get(random.nextInt(prefixable.size()));
            QuizEntry base = data.quizEntries.get(random.nextInt(data.quizEntries.size()));
            if (prefixSource == base || base.split == null) continue;

            String prompt = prefixSource.split.prefix + base.split.core;
            if (!validQuizPrompt(prompt, data)) continue;

            String promptKey = LocalTextModel.normalizeKey(prompt);
            if (!promptSeen.add(promptKey)) continue;

            List<String> options = buildQuizOptions(base, data, random);
            if (options == null) continue;

            StringBuilder cardKey = new StringBuilder(promptKey);
            for (String opt : options) cardKey.append('|').append(LocalTextModel.normalizeKey(opt));
            if (!cardSeen.add(cardKey.toString())) continue;

            QuizQuestionDto dto = new QuizQuestionDto();
            dto.id = "gen_qz_" + data.lang + "_" + (index++);
            dto.tier = base.tier();
            dto.tags = base.tags();
            dto.prompt = prompt;
            dto.options = options;
            data.aiQuiz.add(dto);
        }
    }

    // ---- Candidate builders ----

    private static String liftSlots(String text, LangData data) {
        if (text == null) return null;
        String trimmed = text.trim();
        if (trimmed.isEmpty() || trimmed.indexOf('{') >= 0) return null;

        String work = trimmed;
        // Lower-cased mirror used as a cheap pre-filter so the boundary regex only runs for
        // values that actually occur in this sentence.
        String lowerWork = data.cjk ? null : work.toLowerCase(Locale.ROOT);
        int applied = 0;
        for (SlotEntry entry : data.castable) {
            if (applied >= MAX_CASTS_PER_TEXT) break;
            if (!data.cjk && (lowerWork == null || !lowerWork.contains(entry.lowerValue))) continue;
            String marked = "\u0002" + entry.key + "\u0003";
            String next = replaceAll(work, entry, marked, data.cjk);
            if (!next.equals(work)) {
                work = next;
                if (!data.cjk) lowerWork = work.toLowerCase(Locale.ROOT);
                applied++;
            }
        }
        if (applied == 0) return null;
        String out = work.replace('\u0002', '{').replace('\u0003', '}');
        return cleanText(out, data.cjk);
    }

    private static String replaceAll(String text, SlotEntry entry, String replacement, boolean cjk) {
        if (cjk) {
            String value = entry.value;
            StringBuilder sb = new StringBuilder(text.length());
            int from = 0;
            int idx;
            while ((idx = text.indexOf(value, from)) >= 0) {
                sb.append(text, from, idx).append(replacement);
                from = idx + value.length();
            }
            sb.append(text, from, text.length());
            return sb.toString();
        }
        Pattern pattern = entry.boundary;
        if (pattern == null) return text;
        return pattern.matcher(text).replaceAll(Matcher.quoteReplacement(replacement));
    }

    private static String crossover(String patternA, String patternB, LangData data,
                                    String requiredSlot) {
        List<Seg> aSegs = parseSegments(patternA);
        List<Seg> bSegs = parseSegments(patternB);
        if (aSegs.size() < 2 || bSegs.isEmpty()) return null;

        int minClause = data.cjk ? 5 : 10;
        int replaceable = aSegs.size() - 1; // never replace the opening clause
        int start = Math.abs((patternA + patternB).hashCode()) % replaceable;
        for (int step = 0; step < replaceable; step++) {
            int j = 1 + (start + step) % replaceable;
            int k = Math.abs((patternB + step).hashCode()) % bSegs.size();
            Seg candidate = bSegs.get(k);
            if (candidate.core == null || candidate.core.trim().length() < minClause) continue;
            String candidateNorm = LocalTextModel.normalizeKey(candidate.core);
            boolean duplicates = false;
            for (int i = 0; i < aSegs.size(); i++) {
                if (i == j) continue;
                if (LocalTextModel.normalizeKey(aSegs.get(i).core).equals(candidateNorm)) {
                    duplicates = true;
                    break;
                }
            }
            if (duplicates) continue;

            StringBuilder sb = new StringBuilder();
            for (int i = 0; i < aSegs.size(); i++) {
                String core = aSegs.get(i).core;
                if (i == j) {
                    core = candidate.core.trim();
                    if (!data.cjk && j > 0 && !core.isEmpty()
                            && Character.isUpperCase(core.charAt(0))) {
                        core = Character.toLowerCase(core.charAt(0)) + core.substring(1);
                    }
                }
                sb.append(core).append(aSegs.get(i).sep);
            }
            String result = cleanText(sb.toString(), data.cjk);
            if (result.isEmpty()) continue;
            if (requiredSlot != null && !slotKeys(result).contains(requiredSlot)) continue;
            return result;
        }
        return null;
    }

    private static List<Seg> parseSegments(String pattern) {
        List<Seg> out = new ArrayList<>();
        if (pattern == null) return out;
        StringBuilder core = new StringBuilder();
        StringBuilder sep = new StringBuilder();
        for (int i = 0; i < pattern.length(); i++) {
            char c = pattern.charAt(i);
            if (isClauseSeparator(c)) {
                sep.append(c);
            } else {
                if (sep.length() > 0 && core.length() > 0) {
                    out.add(new Seg(core.toString().trim(), sep.toString()));
                    core.setLength(0);
                    sep.setLength(0);
                }
                core.append(c);
            }
        }
        if (core.length() > 0 || sep.length() > 0) {
            out.add(new Seg(core.toString().trim(), sep.toString()));
        }
        return out;
    }

    private static boolean isClauseSeparator(char c) {
        for (char candidate : CLAUSE_SEPARATORS) {
            if (c == candidate) return true;
        }
        return false;
    }

    private static String cleanText(String text, boolean cjk) {
        if (text == null) return "";
        String out = MULTI_SPACE.matcher(text).replaceAll(" ").trim();
        out = SPACE_BEFORE_PUNCT.matcher(out).replaceAll("$1");
        out = REPEATED_COMMA.matcher(out).replaceAll("$1");
        out = REPEATED_PERIOD.matcher(out).replaceAll("$1");
        out = REPEATED_EXCLAMATION.matcher(out).replaceAll("$1");
        out = LEADING_PUNCT.matcher(out).replaceAll("");
        if (!cjk) {
            out = COMMA_WITHOUT_SPACE.matcher(out).replaceAll("$1 ");
            out = SENTENCE_WITHOUT_SPACE.matcher(out).replaceAll("$1 ");
        }
        return out.trim();
    }

    /** Rejects orphan quotes/brackets and other structural damage caused by clause splicing. */
    private static boolean structurallySound(String text) {
        if (text == null || text.isEmpty()) return false;
        char first = text.charAt(0);
        for (char bad : new char[]{'，', ',', '。', '.', '！', '!', '？', '?', '；', ';', '、',
                '）', ')', '」', '』', '】', '》', '»', '›', '”', '’'}) {
            if (first == bad) return false;
        }
        return balanced(text, '「', '」') && balanced(text, '『', '』')
                && balanced(text, '（', '）') && balanced(text, '(', ')')
                && balanced(text, '«', '»') && balanced(text, '“', '”')
                && countChar(text, '"') % 2 == 0;
    }

    private static boolean balanced(String text, char open, char close) {
        int depth = 0;
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (c == open) depth++;
            else if (c == close) {
                depth--;
                if (depth < 0) return false;
            }
        }
        return depth == 0;
    }

    private static int countChar(String text, char c) {
        int count = 0;
        for (int i = 0; i < text.length(); i++) {
            if (text.charAt(i) == c) count++;
        }
        return count;
    }

    private static boolean validPattern(String pattern, LangData data, String requiredSlot,
                                        boolean requirePlausible) {
        if (pattern == null) return false;
        String trimmed = pattern.trim();
        int len = trimmed.length();
        if (data.cjk) {
            if (len < 8 || len > 90) return false;
        } else {
            if (len < 16 || len > 240) return false;
        }
        if (data.lm.hasDeveloperTone(trimmed)) return false;
        if (!structurallySound(trimmed)) return false;
        if ("en".equals(data.lang) && EN_GERUND_BREAK.matcher(trimmed).find()) return false;
        if (hasSplicedClause(trimmed)) return false;
        if (hasRepeatedToken(trimmed, data)) return false;

        Set<String> keys = slotKeys(trimmed);
        if (keys.isEmpty()) return false;
        for (String key : keys) {
            if (!data.slotKeys.contains(key)) return false;
        }
        if (requiredSlot != null && !keys.contains(requiredSlot)) return false;
        if (countSlot(trimmed, "duration") > 1) return false;
        if (requirePlausible && !data.lm.isPlausible(trimmed)) return false;
        return true;
    }

    private static int countSlot(String text, String key) {
        String token = "{" + key + "}";
        int count = 0;
        int from = 0;
        int idx;
        while ((idx = text.indexOf(token, from)) >= 0) {
            count++;
            from = idx + token.length();
        }
        return count;
    }

    private static boolean hasRepeatedToken(String text, LangData data) {
        if (data.cjk) return false;
        List<String> tokens = LocalTextModel.tokenize(text, data.lang);
        for (int i = 1; i < tokens.size(); i++) {
            if (tokens.get(i).equals(tokens.get(i - 1))) return true;
        }
        return false;
    }

    private static boolean hasSplicedClause(String text) {
        Matcher matcher = SPLICED_PREPOSITION.matcher(text);
        while (matcher.find()) {
            int cursor = matcher.start() - 1;
            while (cursor >= 0 && Character.isWhitespace(text.charAt(cursor))) {
                cursor--;
            }
            if (cursor < 0) continue;
            char before = text.charAt(cursor);
            if (before == '.' || before == '!' || before == '?'
                    || before == '。' || before == '！' || before == '？') {
                continue;
            }
            return true;
        }
        return false;
    }

    private static boolean validQuizPrompt(String prompt, LangData data) {        if (prompt == null) return false;
        String trimmed = prompt.trim();
        if (!trimmed.contains("{p1}")) return false;
        int len = trimmed.length();
        if (data.cjk) {
            if (len < 8 || len > 90) return false;
        } else {
            if (len < 16 || len > 220) return false;
        }
        if (data.lm.hasDeveloperTone(trimmed)) return false;
        if (slotKeys(trimmed).size() != 1) return false; // only {p1} is expected
        return trimmed.endsWith("?") || trimmed.endsWith("？");
    }

    private static List<String> buildQuizOptions(QuizEntry base, LangData data, Random random) {
        List<String> options = new ArrayList<>();
        Set<String> norms = new HashSet<>();
        for (String opt : base.question.options) {
            if (!validOption(opt, data)) continue;
            String norm = LocalTextModel.normalizeKey(opt);
            if (norms.add(norm)) options.add(opt.trim());
        }
        if (options.size() < 4) return null;

        // Occasionally refresh one option with a thematically-related one from another question.
        if (random.nextInt(100) < 55) {
            String replacement = relatedOption(base, data, random);
            if (replacement != null && !containsFuzzy(options, replacement)) {
                List<String> candidate = new ArrayList<>(options);
                candidate.set(random.nextInt(candidate.size()), replacement);
                Set<String> check = new HashSet<>();
                boolean unique = true;
                for (String opt : candidate) {
                    if (!check.add(LocalTextModel.normalizeKey(opt))) {
                        unique = false;
                        break;
                    }
                }
                if (unique) options = candidate;
            }
        }
        List<String> shuffled = new ArrayList<>(options);
        Collections.shuffle(shuffled, random);
        return new ArrayList<>(shuffled.subList(0, 4));
    }

    private static String relatedOption(QuizEntry base, LangData data, Random random) {
        List<String> candidates = new ArrayList<>();
        for (QuizEntry other : data.quizEntries) {
            if (other == base) continue;
            if (Math.abs(other.tier() - base.tier()) > 1) continue;
            if (!sharesTag(base.tags(), other.tags())) continue;
            for (String opt : other.question.options) {
                if (!validOption(opt, data)) continue;
                if (base.optionNorms.contains(LocalTextModel.normalizeKey(opt))) continue;
                Set<String> tokens = contentTokens(opt, data.lang);
                if (tokens.isEmpty()) continue;
                boolean related = false;
                for (String token : tokens) {
                    if (base.optionTokens.contains(token)) {
                        related = true;
                        break;
                    }
                }
                if (related) candidates.add(opt.trim());
            }
        }
        if (candidates.isEmpty()) return null;
        return candidates.get(random.nextInt(candidates.size()));
    }

    private static boolean containsFuzzy(List<String> options, String candidate) {
        String candidateNorm = LocalTextModel.normalizeKey(candidate);
        for (String opt : options) {
            String norm = LocalTextModel.normalizeKey(opt);
            if (norm.equals(candidateNorm) || norm.contains(candidateNorm)
                    || candidateNorm.contains(norm)) {
                return true;
            }
        }
        return false;
    }

    private static boolean validOption(String option, LangData data) {
        if (option == null) return false;
        String trimmed = option.trim();
        if (trimmed.isEmpty()) return false;
        int len = trimmed.length();
        if (data.cjk) {
            if (len < 2 || len > 40) return false;
        } else {
            if (len < 2 || len > 90) return false;
        }
        return !data.lm.hasDeveloperTone(trimmed);
    }

    private static boolean sharesTag(List<String> a, List<String> b) {
        if (a == null || b == null || a.isEmpty() || b.isEmpty()) return false;
        for (String tag : a) {
            if (b.contains(tag)) return true;
        }
        return false;
    }

    private static Split splitPrefixCore(String prompt, String lang, boolean cjk) {
        if (prompt == null) return null;
        int p1 = prompt.indexOf("{p1}");
        if (p1 < 0) return null;
        int maxPrefix = cjk ? 24 : 56;
        for (char sep : new char[]{'，', '、', ','}) {
            int idx = prompt.indexOf(sep);
            if (idx > 0 && idx < p1) {
                int end = idx + 1;
                while (end < prompt.length() && Character.isWhitespace(prompt.charAt(end))) {
                    end++;
                }
                String prefix = prompt.substring(0, end);
                String core = prompt.substring(end).trim();
                if (!prefix.contains("{p1}") && prefix.length() <= maxPrefix
                        && core.contains("{p1}")) {
                    return new Split(prefix, core);
                }
                break;
            }
        }
        if ("ko".equals(lang)) {
            String prefix = prompt.substring(0, p1);
            String core = prompt.substring(p1).trim();
            if (!prefix.trim().isEmpty() && prefix.length() <= 14
                    && !prefix.contains("{p1}") && core.startsWith("{p1}")) {
                return new Split(prefix, core);
            }
        }
        return null;
    }

    private static Set<String> contentTokens(String text, String lang) {
        Set<String> out = new LinkedHashSet<>();
        List<String> tokens = LocalTextModel.tokenize(text, lang);
        Set<String> stop = stopwords(lang);
        for (String token : tokens) {
            if (token.length() <= 0) continue;
            if (stop.contains(token)) continue;
            out.add(token);
        }
        return out;
    }

    private static Set<String> stopwords(String lang) {
        if ("zh".equals(lang) || "zh_tw".equals(lang) || "ja".equals(lang)) {
            return new HashSet<>(Arrays.asList(
                    "的", "了", "你", "我", "他", "她", "它", "是", "在", "就", "也", "和", "与",
                    "这", "那", "有", "不", "会", "都", "很", "最", "吗", "呢", "吧", "啊", "个",
                    "一", "着", "过", "把", "被", "让", "给", "对", "从", "到", "里", "上", "下",
                    "の", "に", "を", "が", "は", "で", "と", "も", "へ", "や", "か", "ね", "よ",
                    "こと", "もの", "する", "した", "して", "です", "ます", "から", "まで", "より"
            ));
        }
        if ("ko".equals(lang)) {
            return new HashSet<>(Arrays.asList(
                    "이", "그", "저", "것", "수", "있", "없", "하다", "되다", "그리고", "하지만",
                    "너", "나", "우리", "당신", "의", "에", "를", "을", "가", "이", "은", "는",
                    "도", "만", "와", "과", "로", "으로", "에서", "에게", "한", "할", "하는"
            ));
        }
        return new HashSet<>(Arrays.asList(
                "the", "a", "an", "and", "or", "but", "if", "to", "of", "in", "on", "at", "for",
                "with", "your", "you", "my", "me", "our", "their", "his", "her", "it", "this",
                "that", "these", "those", "is", "are", "was", "were", "be", "been", "being",
                "do", "does", "did", "have", "has", "had", "will", "would", "can", "could",
                "should", "may", "might", "not", "no", "so", "as", "than", "then", "there",
                "here", "what", "which", "who", "how", "when", "where", "while", "into", "by",
                "le", "la", "les", "un", "une", "des", "du", "de", "et", "ou", "que", "qui",
                "el", "los", "las", "una", "uno", "y", "o", "que", "por", "para", "con", "en",
                "um", "uma", "os", "as", "e", "ou", "que", "para", "com", "em", "por"
        ));
    }

    private static Set<String> slotKeys(String text) {
        Set<String> keys = new LinkedHashSet<>();
        if (text == null) return keys;
        Matcher matcher = SLOT_PATTERN.matcher(text);
        while (matcher.find()) {
            keys.add(matcher.group(1));
        }
        return keys;
    }

    private static ModeTemplateDto copy(ModeTemplateDto src, String newId, String pattern) {
        ModeTemplateDto dto = new ModeTemplateDto();
        dto.id = newId;
        dto.category = src.category;
        dto.tier = src.tier;
        dto.durationSec = src.durationSec;
        dto.tags = src.tags;
        dto.title = src.title;
        dto.pattern = pattern;
        dto.secondaryPattern = src.secondaryPattern;
        return dto;
    }

    private static String requiredSlotFor(String modeKey) {
        if ("bodymap_normal".equals(modeKey) || "bodymap_hot".equals(modeKey)) {
            return "zone";
        }
        return null;
    }

    private static long seedFor(String lang, String channel) {
        return ((long) lang.hashCode() * 0x9E3779B1L) ^ channel.hashCode();
    }

    private static final class SourceCard {
        final String text;
        final int tier;
        final String type;
        final List<String> tags;
        final int durationSec;

        SourceCard(String text, int tier, String type, List<String> tags, int durationSec) {
            this.text = text;
            this.tier = tier;
            this.type = type;
            this.tags = tags;
            this.durationSec = durationSec;
        }
    }

}
