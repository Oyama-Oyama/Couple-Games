package com.velvet.couplesgame.ui.props;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Static catalog of the sensory props offered by the Prop Lab.
 *
 * <p>The engine draws challenges by {@code propKey}; the UI resolves a human label from
 * resources where possible and falls back to the English label stored here. Keeping the
 * catalog in pure Java makes it unit-testable without an Android runtime.
 */
public final class PropCatalog {

    /** One prop entry: stable key, resource label name (nullable) + English fallback. */
    public static final class Prop {
        public final String key;
        public final String labelResName; // may be null for extended props
        public final String fallbackLabel;

        Prop(String key, String labelResName, String fallbackLabel) {
            this.key = key;
            this.labelResName = labelResName;
            this.fallbackLabel = fallbackLabel;
        }
    }

    /** The seven original props, with localized string resources. */
    private static final List<Prop> CORE = Arrays.asList(
            new Prop("ice", "prop_ice", "冰块"),
            new Prop("blindfold", "prop_blindfold", "眼罩"),
            new Prop("oil", "prop_oil", "精油"),
            new Prop("tie", "prop_tie", "领带"),
            new Prop("honey", "prop_honey", "蜂蜜"),
            new Prop("mirror", "prop_mirror", "镜子"),
            new Prop("feather", "prop_feather", "羽毛")
    );

    /**
     * 25 additional preset props. Every prop ships 20 hand-written, prop-specific
     * challenges in all supported locales, plus a localized label resource so the
     * UI never falls back to Chinese in a non-Chinese locale.
     */
    private static final List<Prop> EXTENDED = Arrays.asList(
            new Prop("candle", "prop_candle", "蜡烛"),
            new Prop("silk_scarf", "prop_silk_scarf", "丝巾"),
            new Prop("rose_petals", "prop_rose_petals", "玫瑰花瓣"),
            new Prop("warm_blanket", "prop_warm_blanket", "温暖毛毯"),
            new Prop("soft_brush", "prop_soft_brush", "软毛刷"),
            new Prop("chocolate", "prop_chocolate", "巧克力"),
            new Prop("wine", "prop_wine", "一杯红酒"),
            new Prop("phone_timer", "prop_phone_timer", "手机计时器"),
            new Prop("hairbrush", "prop_hairbrush", "发梳"),
            new Prop("lip_balm", "prop_lip_balm", "润唇膏"),
            new Prop("perfume", "prop_perfume", "香水"),
            new Prop("pillow", "prop_pillow", "枕头"),
            new Prop("sheet", "prop_sheet", "丝质床单"),
            new Prop("handcream", "prop_handcream", "护手霜"),
            new Prop("ice_cube_tray", "prop_ice_cube_tray", "冰格"),
            new Prop("ribbon", "prop_ribbon", "丝带"),
            new Prop("flower", "prop_flower", "鲜花"),
            new Prop("music", "prop_music", "最爱的歌"),
            new Prop("cushion", "prop_cushion", "抱枕"),
            new Prop("satin_glove", "prop_satin_glove", "缎面手套"),
            new Prop("warm_stone", "prop_warm_stone", "暖石"),
            new Prop("paper_note", "prop_paper_note", "手写便签"),
            new Prop("fan", "prop_fan", "折扇"),
            new Prop("bell", "prop_bell", "小铃铛"),
            new Prop("bracelet", "prop_bracelet", "手链")
    );

    /** Ordered, unmodifiable catalog of all 32 built-in props. */
    public static final List<Prop> ALL_PRESETS = buildPresets();

    /** Keys of all built-in props (7 core + 25 extended). */
    public static final List<String> ALL_KEYS = keysOf(ALL_PRESETS);

    /** Keys of the 7 original props (kept for backward-compatible tests and defaults). */
    public static final List<String> CORE_KEYS = keysOf(CORE);

    private static List<Prop> buildPresets() {
        List<Prop> all = new ArrayList<>(CORE.size() + EXTENDED.size());
        all.addAll(CORE);
        all.addAll(EXTENDED);
        return Collections.unmodifiableList(all);
    }

    private static List<String> keysOf(List<Prop> props) {
        List<String> keys = new ArrayList<>(props.size());
        for (Prop p : props) keys.add(p.key);
        return Collections.unmodifiableList(keys);
    }

    /** Lookup table for UI label resolution. */
    private static final Map<String, Prop> BY_KEY = buildIndex();

    private static Map<String, Prop> buildIndex() {
        Map<String, Prop> map = new LinkedHashMap<>();
        for (Prop p : ALL_PRESETS) map.put(p.key, p);
        return Collections.unmodifiableMap(map);
    }

    public static Prop find(String key) {
        return key == null ? null : BY_KEY.get(key);
    }

    public static String fallbackLabel(String key) {
        Prop p = find(key);
        return p == null ? null : p.fallbackLabel;
    }

    public static boolean isPreset(String key) {
        return BY_KEY.containsKey(key);
    }

    private PropCatalog() {
    }
}
