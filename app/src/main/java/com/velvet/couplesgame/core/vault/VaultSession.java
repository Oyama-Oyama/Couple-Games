package com.velvet.couplesgame.core.vault;

import java.util.Collections;
import java.util.HashSet;
import java.util.Set;

/** In-memory unlock state; cleared whenever the app leaves the foreground. */
public final class VaultSession {

    private final Set<Long> unlockedAlbums = Collections.synchronizedSet(new HashSet<>());
    private int systemFlowDepth;

    /** Keeps the vault unlocked while a system picker/confirmation covers the app. */
    public synchronized void beginSystemFlow() {
        systemFlowDepth++;
    }

    public synchronized void endSystemFlow() {
        if (systemFlowDepth > 0) systemFlowDepth--;
    }

    public synchronized void endAllSystemFlows() {
        systemFlowDepth = 0;
    }

    public synchronized boolean isSystemFlowActive() {
        return systemFlowDepth > 0;
    }

    public boolean isUnlocked(long albumId) {
        return unlockedAlbums.contains(albumId);
    }

    public void unlock(long albumId) {
        unlockedAlbums.add(albumId);
    }

    public void lock(long albumId) {
        unlockedAlbums.remove(albumId);
    }

    public void lockAll() {
        unlockedAlbums.clear();
        VaultImageCache.clear();
    }
}
