package com.velvet.couplesgame.core.billing;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import com.velvet.couplesgame.testing.FakeContext;
import com.velvet.couplesgame.testing.FakeSharedPreferences;

import org.junit.Before;
import org.junit.Test;

/**
 * Offline entitlement cache contract: a purchased state must be readable after a cold restart
 * with no billing connection available.
 */
public class EntitlementOfflineCacheTest {

    private FakeSharedPreferences prefs;

    @Before
    public void setUp() {
        prefs = new FakeSharedPreferences();
    }

    private EntitlementManager newManager() {
        return new EntitlementManager(new FakeContext(prefs));
    }

    @Test
    public void freshInstallWithoutCacheIsFree() {
        EntitlementManager manager = newManager();

        assertFalse(manager.isLifetimeUnlocked());
        assertFalse(manager.isSubscriptionActive());
        assertFalse(EntitlementManager.resolveEffectivePremium(
                manager.isLifetimeUnlocked(), manager.isSubscriptionActive(), false));
    }

    @Test
    public void lifetimeUnlockSurvivesColdRestartOffline() {
        newManager().setLifetimeUnlocked(true);

        // Simulate process restart: rebuild from the same persisted preferences, no billing sync.
        EntitlementManager restarted = newManager();

        assertTrue(restarted.isLifetimeUnlocked());
        assertTrue(EntitlementManager.resolveEffectivePremium(
                restarted.isLifetimeUnlocked(), restarted.isSubscriptionActive(), false));
    }

    @Test
    public void subscriptionSurvivesColdRestartOffline() {
        newManager().setSubscriptionActive(true);

        EntitlementManager restarted = newManager();

        assertTrue(restarted.isSubscriptionActive());
        assertTrue(EntitlementManager.resolveEffectivePremium(
                restarted.isLifetimeUnlocked(), restarted.isSubscriptionActive(), false));
    }

    @Test
    public void clearedEntitlementsAreDropped() {
        EntitlementManager manager = newManager();
        manager.setLifetimeUnlocked(true);
        manager.setSubscriptionActive(true);

        manager.setLifetimeUnlocked(false);
        manager.setSubscriptionActive(false);

        EntitlementManager restarted = newManager();
        assertFalse(restarted.isLifetimeUnlocked());
        assertFalse(restarted.isSubscriptionActive());
        assertFalse(EntitlementManager.resolveEffectivePremium(
                restarted.isLifetimeUnlocked(), restarted.isSubscriptionActive(), false));
    }

    @Test
    public void lateObserverReceivesCachedEntitlement() {
        newManager().setLifetimeUnlocked(true);

        EntitlementManager restarted = newManager();

        assertEquals(Boolean.TRUE, restarted.observePremiumStatus().getValue());
    }
}
