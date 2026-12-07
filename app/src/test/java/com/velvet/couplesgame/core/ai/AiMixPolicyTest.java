package com.velvet.couplesgame.core.ai;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import org.junit.After;
import org.junit.Test;

public class AiMixPolicyTest {

    private static final class Item {
        final String id;
        final String text;

        Item(String id, String text) {
            this.id = id;
            this.text = text;
        }
    }

    @After
    public void tearDown() {
        AiMixPolicy.resetAiShare();
    }

    private static List<Item> items(String prefix, int count) {
        List<Item> list = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            list.add(new Item(prefix + i, prefix + " line " + i));
        }
        return list;
    }

    private static List<Item> mix(List<Item> curated, List<Item> generated, long seed) {
        return AiMixPolicy.mix(curated, generated,
                item -> item.id, item -> item.text, new Random(seed));
    }

    @Test
    public void curatedItemsAreAllKeptAndGeneratedShareIsCapped() {
        List<Item> curated = items("c", 20);
        List<Item> generated = items("g", 100);

        List<Item> mixed = mix(curated, generated, 7);

        int generatedCount = 0;
        for (Item item : mixed) {
            if (item.id.startsWith("g")) generatedCount++;
        }
        assertEquals(AiMixPolicy.maxGeneratedFor(curated.size()), generatedCount);
        assertEquals(curated.size() + generatedCount, mixed.size());

        List<String> curatedIds = new ArrayList<>();
        for (Item item : mixed) {
            if (item.id.startsWith("c")) curatedIds.add(item.id);
        }
        List<String> originalIds = new ArrayList<>();
        for (Item item : curated) originalIds.add(item.id);
        assertEquals(originalIds, curatedIds);
    }

    @Test
    public void generatedItemsAreSpreadInsteadOfBeingAppended() {
        List<Item> curated = items("c", 20);
        List<Item> generated = items("g", 8);

        List<Item> mixed = mix(curated, generated, 11);

        int lastGenerated = -1;
        int run = 0;
        int maxRun = 0;
        for (int i = 0; i < mixed.size(); i++) {
            if (mixed.get(i).id.startsWith("g")) {
                lastGenerated = i;
                run++;
                maxRun = Math.max(maxRun, run);
            } else {
                run = 0;
            }
        }
        assertTrue("generated item was appended at the very end", lastGenerated < mixed.size() - 1);
        assertTrue("generated items clumped together: run=" + maxRun, maxRun <= 2);
    }

    @Test
    public void zeroShareKeepsCuratedOnly() {
        AiMixPolicy.setAiShare(0f);
        List<Item> mixed = mix(items("c", 10), items("g", 10), 3);
        assertEquals(10, mixed.size());
        for (Item item : mixed) {
            assertTrue(item.id.startsWith("c"));
        }
    }

    @Test
    public void duplicateGeneratedIdsOrTextsAreDropped() {
        AiMixPolicy.setAiShare(0.5f);
        List<Item> curated = new ArrayList<>();
        curated.add(new Item("c1", "Curated one"));
        curated.add(new Item("c2", "Curated two"));

        List<Item> generated = new ArrayList<>();
        generated.add(new Item("c1", "Different text, same id"));
        generated.add(new Item("g1", "Curated two"));
        generated.add(new Item("g2", "Fresh generated line"));
        generated.add(new Item("g3", "Another fresh line"));

        List<Item> mixed = mix(curated, generated, 5);

        int generatedCount = 0;
        for (Item item : mixed) {
            if (item.id.startsWith("g")) {
                generatedCount++;
                assertFalse("duplicate text slipped through", item.text.equals("Curated two"));
            }
        }
        assertEquals(2, generatedCount);
        assertTrue(mixed.contains(curated.get(0)));
        assertTrue(mixed.contains(curated.get(1)));
    }

    @Test
    public void shareIsClampedSoCuratedAlwaysStaysMajority() {
        AiMixPolicy.setAiShare(5f);
        assertEquals(AiMixPolicy.MAX_AI_SHARE, AiMixPolicy.getAiShare(), 0.0001f);
        AiMixPolicy.setAiShare(-2f);
        assertEquals(0f, AiMixPolicy.getAiShare(), 0.0001f);
    }

    @Test
    public void emptyCuratedListFallsBackToGeneratedContent() {
        List<Item> generated = items("g", 12);
        List<Item> mixed = mix(new ArrayList<>(), generated, 9);
        assertEquals(generated.size(), mixed.size());
    }
}
