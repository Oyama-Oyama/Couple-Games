package com.velvet.couplesgame.core.vault;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Passphrase-wrapped copy of the vault master key. The wrapper is pure JCE so it can be
 * written into a backup archive and opened on any device; the vault master key itself never
 * appears in the archive in plaintext.
 */
public final class VaultPortableKey {

    private static final byte[] MAGIC = {'V', 'L', 'T', 'P'};
    private static final int VERSION = 1;
    private static final int SALT_BYTES = 16;
    private static final int NONCE_BYTES = 12;
    private static final int TAG_BITS = 128;
    private static final byte[] AAD =
            "velvet-vault-key-v1".getBytes(StandardCharsets.UTF_8);
    private static final SecureRandom RANDOM = new SecureRandom();

    private VaultPortableKey() {
    }

    public static byte[] wrap(byte[] masterKey, char[] passphrase) throws IOException {
        if (masterKey == null || masterKey.length != 32) {
            throw new IOException("invalid vault master key");
        }
        if (passphrase == null || passphrase.length < 6) {
            throw new IOException("backup passphrase must be at least 6 characters");
        }
        byte[] salt = new byte[SALT_BYTES];
        RANDOM.nextBytes(salt);
        byte[] nonce = new byte[NONCE_BYTES];
        RANDOM.nextBytes(nonce);
        byte[] derived = VaultPasswordHasher.derive(
                passphrase, salt, VaultPasswordHasher.ITERATIONS);
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(derived, "AES"),
                    new GCMParameterSpec(TAG_BITS, nonce));
            cipher.updateAAD(AAD);
            byte[] sealed = cipher.doFinal(masterKey);

            ByteArrayOutputStream bytes = new ByteArrayOutputStream();
            try (DataOutputStream out = new DataOutputStream(bytes)) {
                out.write(MAGIC);
                out.writeByte(VERSION);
                out.writeInt(VaultPasswordHasher.ITERATIONS);
                out.write(salt);
                out.write(nonce);
                out.write(sealed);
            }
            return bytes.toByteArray();
        } catch (GeneralSecurityException e) {
            throw new IOException("cannot wrap vault key", e);
        } finally {
            java.util.Arrays.fill(derived, (byte) 0);
        }
    }

    public static byte[] unwrap(byte[] blob, char[] passphrase) throws IOException {
        if (blob == null || blob.length < 4 + 1 + 4 + SALT_BYTES + NONCE_BYTES + 48) {
            throw new IOException("invalid portable key");
        }
        try (DataInputStream in = new DataInputStream(new java.io.ByteArrayInputStream(blob))) {
            byte[] magic = new byte[4];
            in.readFully(magic);
            for (int i = 0; i < MAGIC.length; i++) {
                if (magic[i] != MAGIC[i]) throw new IOException("not a portable vault key");
            }
            int version = in.readUnsignedByte();
            if (version != VERSION) throw new IOException("unsupported key version");
            int iterations = in.readInt();
            if (iterations < 10_000 || iterations > 2_000_000) {
                throw new IOException("invalid key cost");
            }
            byte[] salt = new byte[SALT_BYTES];
            in.readFully(salt);
            byte[] nonce = new byte[NONCE_BYTES];
            in.readFully(nonce);
            byte[] sealed = new byte[in.available()];
            in.readFully(sealed);

            byte[] derived = VaultPasswordHasher.derive(passphrase, salt, iterations);
            try {
                Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
                cipher.init(Cipher.DECRYPT_MODE, new SecretKeySpec(derived, "AES"),
                        new GCMParameterSpec(TAG_BITS, nonce));
                cipher.updateAAD(AAD);
                byte[] master = cipher.doFinal(sealed);
                if (master.length != 32) throw new IOException("invalid master key");
                return master;
            } catch (GeneralSecurityException e) {
                throw new IOException("wrong backup passphrase", e);
            } finally {
                java.util.Arrays.fill(derived, (byte) 0);
            }
        }
    }
}
