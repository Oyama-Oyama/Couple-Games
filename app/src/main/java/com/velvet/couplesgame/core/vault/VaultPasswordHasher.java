package com.velvet.couplesgame.core.vault;

import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/**
 * Local-only password hashing for album secondary passwords.
 *
 * <p>Passwords are never stored: the album keeps a random salt, the PBKDF2 iteration count
 * and the derived hash. Verification compares the derived bytes in constant time.
 */
public final class VaultPasswordHasher {

    public static final int ITERATIONS = 120_000;
    public static final int KEY_BITS = 256;
    private static final SecureRandom RANDOM = new SecureRandom();

    private VaultPasswordHasher() {
    }

    public static byte[] newSalt() {
        byte[] salt = new byte[16];
        RANDOM.nextBytes(salt);
        return salt;
    }

    public static byte[] derive(char[] password, byte[] salt, int iterations) {
        PBEKeySpec spec = new PBEKeySpec(password, salt, iterations, KEY_BITS);
        try {
            SecretKeyFactory factory = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256");
            return factory.generateSecret(spec).getEncoded();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("PBKDF2 unavailable", e);
        } finally {
            spec.clearPassword();
        }
    }

    public static boolean verify(char[] password, byte[] salt, byte[] expected, int iterations) {
        // PBKDF2 providers on Android throw on an empty password, so reject blank input early.
        if (isBlank(password) || salt == null || salt.length == 0
                || expected == null || expected.length == 0 || iterations <= 0) {
            return false;
        }
        return MessageDigest.isEqual(derive(password, salt, iterations), expected);
    }

    /** True when the password is null, empty, or made up of whitespace only. */
    public static boolean isBlank(char[] password) {
        if (password == null || password.length == 0) return true;
        for (char c : password) {
            if (!Character.isWhitespace(c)) return false;
        }
        return true;
    }

    public static String toHex(byte[] bytes) {
        if (bytes == null) return "";
        StringBuilder builder = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) {
            builder.append(Character.forDigit((b >> 4) & 0xF, 16));
            builder.append(Character.forDigit(b & 0xF, 16));
        }
        return builder.toString();
    }

    public static byte[] fromHex(String hex) {
        if (hex == null || hex.isEmpty() || (hex.length() & 1) != 0) return new byte[0];
        byte[] out = new byte[hex.length() / 2];
        for (int i = 0; i < out.length; i++) {
            int hi = Character.digit(hex.charAt(i * 2), 16);
            int lo = Character.digit(hex.charAt(i * 2 + 1), 16);
            if (hi < 0 || lo < 0) return new byte[0];
            out[i] = (byte) ((hi << 4) | lo);
        }
        return out;
    }
}
