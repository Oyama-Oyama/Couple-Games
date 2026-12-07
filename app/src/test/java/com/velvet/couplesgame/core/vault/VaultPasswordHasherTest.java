package com.velvet.couplesgame.core.vault;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class VaultPasswordHasherTest {

    @Test
    public void verifyAcceptsTheSamePassword() {
        byte[] salt = VaultPasswordHasher.newSalt();
        byte[] hash = VaultPasswordHasher.derive(
                "velvet-secret".toCharArray(), salt, VaultPasswordHasher.ITERATIONS);
        assertTrue(VaultPasswordHasher.verify(
                "velvet-secret".toCharArray(), salt, hash, VaultPasswordHasher.ITERATIONS));
    }

    @Test
    public void verifyRejectsAnotherPassword() {
        byte[] salt = VaultPasswordHasher.newSalt();
        byte[] hash = VaultPasswordHasher.derive(
                "velvet-secret".toCharArray(), salt, VaultPasswordHasher.ITERATIONS);
        assertFalse(VaultPasswordHasher.verify(
                "wrong".toCharArray(), salt, hash, VaultPasswordHasher.ITERATIONS));
    }

    @Test
    public void saltsMakeHashesUnique() {
        byte[] saltA = VaultPasswordHasher.newSalt();
        byte[] saltB = VaultPasswordHasher.newSalt();
        byte[] hashA = VaultPasswordHasher.derive("same".toCharArray(), saltA, 10_000);
        byte[] hashB = VaultPasswordHasher.derive("same".toCharArray(), saltB, 10_000);
        assertFalse(java.util.Arrays.equals(hashA, hashB));
    }

    @Test
    public void hexEncodingRoundTrips() {
        byte[] salt = VaultPasswordHasher.newSalt();
        String hex = VaultPasswordHasher.toHex(salt);
        assertEquals(salt.length * 2, hex.length());
        assertTrue(java.util.Arrays.equals(salt, VaultPasswordHasher.fromHex(hex)));
    }

    @Test
    public void verifyRejectsBlankPasswordsWithoutThrowing() {
        byte[] salt = VaultPasswordHasher.newSalt();
        byte[] hash = VaultPasswordHasher.derive(
                "velvet-secret".toCharArray(), salt, 10_000);
        assertFalse(VaultPasswordHasher.verify(new char[0], salt, hash, 10_000));
        assertFalse(VaultPasswordHasher.verify(null, salt, hash, 10_000));
        assertFalse(VaultPasswordHasher.verify("   \t".toCharArray(), salt, hash, 10_000));
    }

    @Test
    public void verifyRejectsMissingCredentials() {
        byte[] salt = VaultPasswordHasher.newSalt();
        assertFalse(VaultPasswordHasher.verify(
                "velvet-secret".toCharArray(), null, new byte[]{1}, 10_000));
        assertFalse(VaultPasswordHasher.verify(
                "velvet-secret".toCharArray(), salt, null, 10_000));
        assertFalse(VaultPasswordHasher.verify(
                "velvet-secret".toCharArray(), new byte[0], new byte[0], 10_000));
    }

    @Test
    public void blankDetectionCoversEmptyWhitespaceAndText() {
        assertTrue(VaultPasswordHasher.isBlank(null));
        assertTrue(VaultPasswordHasher.isBlank(new char[0]));
        assertTrue(VaultPasswordHasher.isBlank("  \t\n".toCharArray()));
        assertFalse(VaultPasswordHasher.isBlank("p".toCharArray()));
        assertFalse(VaultPasswordHasher.isBlank(" p ".toCharArray()));
    }
}
