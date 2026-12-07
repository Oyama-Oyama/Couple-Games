package com.velvet.couplesgame.ui.props;

import com.velvet.couplesgame.core.engine.ConsentFilter;
import com.velvet.couplesgame.core.engine.PromptHistoryStore;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.PropChallengeDto;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

/**
 * Pure-Java Prop & Sensory Lab engine.
 * Filters bold sensory dares strictly to props the couple actually has on hand tonight.
 */
public class PropLabEngine {
    /** @deprecated kept for the legacy corpus test; use {@link PropCatalog#ALL_KEYS} for all 32 presets. */
    @Deprecated
    public static final List<String> ALL_PROP_KEYS = PropCatalog.CORE_KEYS;

    private final List<PropChallengeDto> allEligible = new ArrayList<>();
    private final Set<String> selectedProps = new HashSet<>(Arrays.asList("ice", "blindfold", "oil", "mirror"));
    private static final String HISTORY_BUCKET = "prop_lab";
    private final Set<String> usedIds = new HashSet<>();
    private PromptHistoryStore historyStore;
    private final Random random;
    private PropChallengeDto currentChallenge;
    private int completedCount = 0;

    public PropLabEngine() {
        this(new Random());
    }

    public PropLabEngine(Random random) {
        this.random = random != null ? random : new Random();
    }

    public void attachHistoryStore(PromptHistoryStore store) {
        this.historyStore = store;
        if (store != null) {
            usedIds.addAll(store.getRecentSet(HISTORY_BUCKET));
        }
    }

    public void loadChallenges(List<PropChallengeDto> source, ConsentFilter filter) {
        loadChallenges(source, filter, 4);
    }

    public void loadChallenges(List<PropChallengeDto> source, ConsentFilter filter, int maxTier) {
        allEligible.clear();
        if (source != null) {
            for (PropChallengeDto c : source) {
                if (filter == null || filter.isAllowed(c.tags)) {
                    if (c.tier <= maxTier) {
                        allEligible.add(c);
                    }
                }
            }
        }
    }

    public boolean toggleProp(String propKey) {
        if (propKey == null || propKey.isEmpty()) return false;
        if (selectedProps.contains(propKey)) {
            if (selectedProps.size() <= 1) return true; // Keep at least 1 prop selected
            selectedProps.remove(propKey);
            return false;
        }
        selectedProps.add(propKey);
        return true;
    }

    public boolean isPropSelected(String propKey) {
        return selectedProps.contains(propKey);
    }

    /** Select a prop explicitly (used when a custom prop is added). */
    public void selectProp(String propKey) {
        if (propKey != null && !propKey.isEmpty()) selectedProps.add(propKey);
    }

    /** Deselect a prop and drop its challenges (used when a custom prop is removed). */
    public void deselectProp(String propKey) {
        if (propKey == null) return;
        if (selectedProps.size() <= 1) return;
        selectedProps.remove(propKey);
        allEligible.removeIf(challenge -> propKey.equals(challenge.propKey));
        if (currentChallenge != null && propKey.equals(currentChallenge.propKey)) {
            currentChallenge = null;
        }
    }

    /** Merge freshly generated challenges (custom props / extended presets) into the pool. */
    public void addChallenges(List<PropChallengeDto> extra) {
        if (extra == null) return;
        for (PropChallengeDto challenge : extra) {
            if (challenge == null || challenge.propKey == null) continue;
            if (selectedProps.contains(challenge.propKey)) allEligible.add(challenge);
        }
    }

    public int availableChallengeCount() {
        return allEligible.size();
    }

    public void removePropSelection(String propKey) {
        selectedProps.remove(propKey);
    }

    public PropChallengeDto drawNextChallenge() {
        List<PropChallengeDto> matching = collectMatching(false);
        if (matching.isEmpty()) {
            String prevId = currentChallenge != null ? currentChallenge.id : null;
            usedIds.clear();
            matching = collectMatching(true);
            if (prevId != null && matching.size() > 1) {
                matching.removeIf(item -> prevId.equals(item.id));
            }
        }
        if (matching.isEmpty()) {
            currentChallenge = null;
            return null;
        }
        currentChallenge = matching.get(random.nextInt(matching.size()));
        usedIds.add(currentChallenge.id);
        if (historyStore != null) historyStore.recordShown(HISTORY_BUCKET, currentChallenge.id, Math.max(120, Math.min(220, allEligible.size() - 4)));
        return currentChallenge;
    }

    private List<PropChallengeDto> collectMatching(boolean ignoreUsed) {
        List<PropChallengeDto> res = new ArrayList<>();
        for (PropChallengeDto c : allEligible) {
            if (!selectedProps.contains(c.propKey)) continue;
            if (!ignoreUsed && usedIds.contains(c.id)) continue;
            res.add(c);
        }
        return res;
    }

    public PropChallengeDto getCurrentChallenge() { return currentChallenge; }
    public void markCompleted() { completedCount++; }
    public int getCompletedCount() { return completedCount; }
}
