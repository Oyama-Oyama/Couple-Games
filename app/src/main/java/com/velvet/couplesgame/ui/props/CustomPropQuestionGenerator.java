package com.velvet.couplesgame.ui.props;

import com.velvet.couplesgame.core.engine.ConsentFilter;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.PropChallengeDto;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/**
 * Pure-Java generator that turns a prop key/label into a set of consent-filtered
 * challenges. Slot values come from the app's existing {@code generator_templates.json};
 * the prop label is injected verbatim.
 *
 * <p>Used internally to give every extended preset (25 props beyond the original 7)
 * a matching question set. There is no user-defined prop entry point any more;
 * the class name is kept for source and test compatibility.
 */
public final class CustomPropQuestionGenerator {

    /** Patterns deliberately kept gentle; the {prop} token is replaced with the prop label. */
    private static final String[] PATTERNS = {
            "把{prop}放在手边，用 {duration} 秒慢慢描述它让你想起的{feeling}瞬间。",
            "由对方握着{prop}，轻轻掠过{safe_zone}，持续 {duration} 秒；想停随时说停。",
            "闭上眼，只用{prop}和指尖的触感去猜对方在{date_setting}里藏的小秘密（{duration} 秒）。",
            "用{prop}在对方掌心写下一个词，让对方猜它和{whisper_topic}有什么关系（{duration} 秒）。",
            "交换角色：这次由你决定{prop}碰触{explore_start}还是{explore_end}，给对方 {duration} 秒适应。",
            "把{prop}交给对方，让对方在 {duration} 秒内用它给你一个{action_gentle}的惊喜。"
    };

    private static final String[][] TAGS = {
            {"deep_talk", "indoor"},
            {"physical_light", "indoor"},
            {"blindfold", "physical_light", "indoor"},
            {"playful", "deep_talk"},
            {"physical_light", "indoor"},
            {"physical_light", "indoor"}
    };

    private static final int[] TIERS = {1, 2, 2, 1, 3, 2};
    private static final int[] DURATIONS = {30, 40, 45, 30, 50, 35};

    /** Fallback slot values used when assets are unavailable (kept neutral/local-neutral). */
    private static final Map<String, List<String>> FALLBACK_SLOTS = buildFallbackSlots();

    private static Map<String, List<String>> buildFallbackSlots() {
        Map<String, List<String>> m = new java.util.LinkedHashMap<>();
        m.put("duration", Arrays.asList("30", "40", "50"));
        m.put("feeling", Arrays.asList("心动", "安心", "雀跃"));
        m.put("safe_zone", Arrays.asList("手背", "肩头", "发梢"));
        m.put("date_setting", Arrays.asList("客厅", "窗边", "卧室"));
        m.put("whisper_topic", Arrays.asList("第一次见面", "最爱的歌", "小小的愿望"));
        m.put("explore_start", Arrays.asList("指尖", "手腕", "耳后"));
        m.put("explore_end", Arrays.asList("肩颈", "脸颊", "掌心"));
        m.put("action_gentle", Arrays.asList("轻柔", "缓慢", "温暖"));
        return Collections.unmodifiableMap(m);
    }

    private static final List<String> RESERVED_KEYS = Arrays.asList(
            "prop", "duration", "feeling", "safe_zone", "date_setting", "whisper_topic",
            "explore_start", "explore_end", "action_gentle", "action_bold", "constraint",
            "tempo_rule", "touch_contrast", "intimate_zone", "room_spot", "timeframe",
            "zone", "intimate_pose", "tease_tool", "garment_piece"
    );

    private final Random random;

    public CustomPropQuestionGenerator() {
        this(new Random());
    }

    public CustomPropQuestionGenerator(Random random) {
        this.random = random != null ? random : new Random();
    }

    /**
     * Generate all consent-eligible challenges for one prop.
     *
     * @param propKey  stable key used by the engine for selection/shielding
     * @param propLabel human label to inject into the pattern (e.g. user typed "丝巾")
     * @param slots    localised slot bundle from generator_templates.json (may be null)
     * @param filter   consent filter; null means no filtering
     * @param maxTier  caller's tier ceiling
     * @return up to six unique challenges for this prop
     */
    public List<PropChallengeDto> generate(String propKey, String propLabel,
                                           Map<String, List<String>> slots,
                                           ConsentFilter filter, int maxTier) {
        List<PropChallengeDto> out = new ArrayList<>();
        if (propKey == null || propKey.trim().isEmpty()) return out;
        String label = propLabel == null || propLabel.trim().isEmpty() ? propKey : propLabel.trim();
        String safeKey = sanitizeKey(propKey);
        Set<String> seen = new HashSet<>();

        for (int i = 0; i < PATTERNS.length; i++) {
            int tier = Math.min(TIERS[i], Math.max(1, maxTier));
            List<String> tags = new ArrayList<>(java.util.Arrays.asList(TAGS[i]));
            tags.add("custom_prop");
            if (filter != null && !filter.isAllowed(tags)) continue;

            String text = render(PATTERNS[i], slots, DURATIONS[i], label);
            if (!seen.add(text)) continue;

            PropChallengeDto dto = new PropChallengeDto();
            dto.id = "custom_" + safeKey + "_p" + i + "_" + Integer.toHexString(text.hashCode());
            dto.propKey = propKey;
            dto.tier = tier;
            dto.durationSec = DURATIONS[i];
            dto.tags = tags;
            dto.text = text;
            out.add(dto);
        }
        return out;
    }

    private String render(String pattern, Map<String, List<String>> slots,
                          int fallbackDuration, String propLabel) {
        java.util.regex.Matcher matcher = java.util.regex.Pattern
                .compile("\\{([a-zA-Z0-9_]+)\\}").matcher(pattern);
        StringBuffer sb = new StringBuffer();
        Set<String> used = new HashSet<>();
        while (matcher.find()) {
            String key = matcher.group(1);
            String replacement;
            if ("prop".equals(key)) {
                replacement = propLabel;
            } else {
                replacement = pickSlot(key, slots, used, fallbackDuration);
            }
            matcher.appendReplacement(sb, java.util.regex.Matcher.quoteReplacement(replacement));
        }
        matcher.appendTail(sb);
        return sb.toString();
    }

    private String pickSlot(String key, Map<String, List<String>> slots,
                            Set<String> used, int fallbackDuration) {
        List<String> options = slots != null ? slots.get(key) : null;
        if (options == null || options.isEmpty()) options = FALLBACK_SLOTS.get(key);
        if (options == null || options.isEmpty()) return "{" + key + "}";

        List<String> fresh = new ArrayList<>();
        for (String option : options) {
            if (option != null && !used.contains(option)) fresh.add(option);
        }
        List<String> source = fresh.isEmpty() ? options : fresh;
        String picked = source.get(random.nextInt(source.size()));
        used.add(picked);
        return picked;
    }

    /** Stable, injection-safe key fragment. */
    public static String sanitizeKey(String raw) {
        if (raw == null) return "prop";
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < raw.length() && sb.length() < 24; i++) {
            char c = Character.toLowerCase(raw.charAt(i));
            if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) sb.append(c);
            else if (Character.isLetterOrDigit(c)) sb.append(Integer.toHexString(c));
        }
        return sb.length() == 0 ? "prop" : sb.toString();
    }

    /** Whether a key is reserved by built-in slots and must be remapped. */
    public static boolean isReservedKey(String key) {
        return key != null && RESERVED_KEYS.contains(key.toLowerCase(Locale.ROOT));
    }
}
