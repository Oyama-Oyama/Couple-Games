package com.velvet.couplesgame.core.ai;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

/**
 * Blends curated (hand-written) content with offline AI-generated content.
 *
 * <p>Curated items are always kept in full; generated items are capped by a configurable
 * share of the final list and interleaved evenly so they never pile up at the end or push
 * curated items out. Generated duplicates (same id or same normalized text) are dropped.
 */
public final class AiMixPolicy {

    /** Default target share of AI-generated items in the mixed list. */
    public static final float DEFAULT_AI_SHARE = 0.30f;
    /** AI never exceeds half of the list, so curated content always stays the majority. */
    public static final float MAX_AI_SHARE = 0.50f;

    private static volatile float aiShare = DEFAULT_AI_SHARE;

    private AiMixPolicy() {
    }

    /** Target share of generated items, clamped to {@code [0, MAX_AI_SHARE]}. */
    public static float getAiShare() {
        return aiShare;
    }

    public static void setAiShare(float share) {
        aiShare = clamp(share);
    }

    /** Restores the default ratio. */
    public static void resetAiShare() {
        aiShare = DEFAULT_AI_SHARE;
    }

    /** How many generated items may accompany {@code curatedCount} curated items. */
    public static int maxGeneratedFor(int curatedCount) {
        float share = aiShare;
        if (share <= 0f || curatedCount <= 0) return 0;
        int cap = (int) Math.floor(curatedCount * share / (1f - share));
        return Math.max(1, Math.min(curatedCount, cap));
    }

    public interface KeyFn<T> {
        String keyOf(T item);
    }

    /**
     * Returns a fresh list containing every curated item plus a capped, interleaved selection
     * of generated items. When {@code curated} is empty the generated list is returned as-is
     * (used by on-device generation tests and modes without curated seeds).
     */
    public static <T> List<T> mix(List<T> curated, List<T> generated,
                                  KeyFn<T> idKey, KeyFn<T> textKey, Random random) {
        List<T> base = curated != null ? curated : Collections.emptyList();
        if (generated == null || generated.isEmpty()) return new ArrayList<>(base);
        if (base.isEmpty()) return new ArrayList<>(generated);
        if (aiShare <= 0f) return new ArrayList<>(base);

        int cap = maxGeneratedFor(base.size());
        if (cap <= 0) return new ArrayList<>(base);

        Set<String> ids = new HashSet<>();
        Set<String> texts = new HashSet<>();
        for (T item : base) {
            remember(ids, idKey, item);
            remember(texts, textKey, item);
        }

        List<T> picked = new ArrayList<>();
        for (T item : generated) {
            if (picked.size() >= cap) break;
            if (!remember(ids, idKey, item)) continue;
            if (!remember(texts, textKey, item)) continue;
            picked.add(item);
        }
        if (picked.isEmpty()) return new ArrayList<>(base);

        Collections.shuffle(picked, random != null ? random : new Random());
        return interleave(base, picked);
    }

    /** Adds a normalized key; returns false when it was already present. */
    private static <T> boolean remember(Set<String> keys, KeyFn<T> keyFn, T item) {
        if (item == null || keyFn == null) return true;
        String raw = keyFn.keyOf(item);
        if (raw == null || raw.trim().isEmpty()) return true;
        String key = LocalTextModel.normalizeKey(raw);
        if (key.isEmpty()) return true;
        return keys.add(key);
    }

    /** Spreads generated items evenly across the curated list instead of appending them. */
    private static <T> List<T> interleave(List<T> curated, List<T> generated) {
        int curatedSize = curated.size();
        int generatedSize = generated.size();
        List<T> out = new ArrayList<>(curatedSize + generatedSize);
        int cursor = 0;
        for (int i = 0; i < generatedSize; i++) {
            int bucketsLeft = generatedSize + 1 - i;
            int remaining = curatedSize - cursor;
            int take = remaining <= 0 ? 0
                    : (int) Math.ceil((double) remaining / bucketsLeft);
            int end = Math.min(curatedSize, cursor + take);
            out.addAll(curated.subList(cursor, end));
            cursor = end;
            out.add(generated.get(i));
        }
        if (cursor < curatedSize) {
            out.addAll(curated.subList(cursor, curatedSize));
        }
        return out;
    }

    private static float clamp(float share) {
        if (Float.isNaN(share)) return DEFAULT_AI_SHARE;
        return Math.max(0f, Math.min(MAX_AI_SHARE, share));
    }
}
