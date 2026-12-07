package com.velvet.couplesgame.core.vault;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Portable vault master key.
 *
 * <p>The real AES-256 master key is random and can be wrapped with a user backup passphrase
 * ({@link VaultPortableKey}) so a backup can be opened on another device. On this device the
 * master key is stored wrapped by a non-exportable Android Keystore key, which keeps it out of
 * plaintext at rest without making it device-bound for backup purposes.</p>
 *
 * <p>Installs created before this keyring existed have media encrypted with the old Keystore
 * key {@code velvet_vault_master_v2}; {@link #legacyKeyOrNull()} exposes it only while the
 * repository migrates those files.</p>
 */
public final class VaultKeyManager {

    private static final String KEYSTORE = "AndroidKeyStore";
    private static final String WRAP_ALIAS = "velvet_vault_wrap_v3";
    private static final String LEGACY_ALIAS = "velvet_vault_master_v2";

    private static final String PREF_NAME = "velvet_vault_keys";
    private static final String KEY_WRAPPED_MASTER = "wrapped_master_v1";

    private static final int WRAP_VERSION = 1;
    private static final int NONCE_BYTES = 12;
    private static final SecureRandom RANDOM = new SecureRandom();

    private VaultKeyManager() {
    }

    /** Returns the portable master key, creating and device-wrapping it on first use. */
    public static synchronized SecretKey getOrCreateMasterKey(Context context)
            throws GeneralSecurityException, IOException {
        SharedPreferences prefs = prefs(context);
        String stored = prefs.getString(KEY_WRAPPED_MASTER, "");
        if (!stored.isEmpty()) {
            return unwrapWithDeviceKey(Base64.decode(stored, Base64.NO_WRAP));
        }
        byte[] raw = new byte[32];
        RANDOM.nextBytes(raw);
        SecretKey master = new SecretKeySpec(raw, "AES");
        storeDeviceWrapped(context, master);
        java.util.Arrays.fill(raw, (byte) 0);
        return master;
    }

    /** The old device-bound key, exposed only so existing files can be migrated. */
    public static synchronized SecretKey legacyKeyOrNull() {
        try {
            KeyStore keyStore = KeyStore.getInstance(KEYSTORE);
            keyStore.load(null);
            KeyStore.Entry entry = keyStore.getEntry(LEGACY_ALIAS, null);
            if (entry instanceof KeyStore.SecretKeyEntry) {
                return ((KeyStore.SecretKeyEntry) entry).getSecretKey();
            }
        } catch (Exception ignored) {
            // No legacy key on fresh installs.
        }
        return null;
    }

    public static synchronized void deleteLegacyKey() {
        try {
            KeyStore keyStore = KeyStore.getInstance(KEYSTORE);
            keyStore.load(null);
            if (keyStore.containsAlias(LEGACY_ALIAS)) {
                keyStore.deleteEntry(LEGACY_ALIAS);
            }
        } catch (Exception ignored) {
            // Best effort: the alias is only a migration aid.
        }
    }

    /** Used by the "manage space" wipe so no decryptable key survives. */
    public static synchronized void deleteAllKeys() {
        try {
            KeyStore keyStore = KeyStore.getInstance(KEYSTORE);
            keyStore.load(null);
            for (String alias : new String[]{WRAP_ALIAS, LEGACY_ALIAS}) {
                if (keyStore.containsAlias(alias)) keyStore.deleteEntry(alias);
            }
        } catch (Exception ignored) {
            // Data files are deleted as well; a failure here is not recoverable anyway.
        }
    }

    /** Wraps an imported master key with this device's Keystore key. */
    public static synchronized void replaceMasterKey(Context context, SecretKey master)
            throws GeneralSecurityException, IOException {
        if (master == null || !"AES".equals(master.getAlgorithm())) {
            throw new IOException("invalid vault master key");
        }
        byte[] raw = master.getEncoded();
        if (raw == null || raw.length != 32) {
            throw new IOException("invalid vault master key");
        }
        storeDeviceWrapped(context, new SecretKeySpec(raw, "AES"));
        java.util.Arrays.fill(raw, (byte) 0);
    }

    public static byte[] wrapForBackup(SecretKey master, char[] passphrase) throws IOException {
        byte[] raw = master.getEncoded();
        if (raw == null) throw new IOException("vault key is not exportable");
        try {
            return VaultPortableKey.wrap(raw, passphrase);
        } finally {
            java.util.Arrays.fill(raw, (byte) 0);
        }
    }

    public static SecretKey unwrapFromBackup(byte[] blob, char[] passphrase) throws IOException {
        byte[] raw = VaultPortableKey.unwrap(blob, passphrase);
        try {
            return new SecretKeySpec(raw, "AES");
        } finally {
            java.util.Arrays.fill(raw, (byte) 0);
        }
    }

    /** Base64 device-wrapped key, written into a staged restore so startup can install it. */
    public static synchronized String wrapForDeviceStorage(Context context, SecretKey master)
            throws GeneralSecurityException, IOException {
        if (master == null) throw new IOException("invalid vault master key");
        return Base64.encodeToString(wrapWithDeviceKey(master), Base64.NO_WRAP);
    }

    // ------------------------------------------------------------ device wrapping

    private static void storeDeviceWrapped(Context context, SecretKey master)
            throws GeneralSecurityException, IOException {
        byte[] wrapped = wrapWithDeviceKey(master);
        prefs(context).edit()
                .putString(KEY_WRAPPED_MASTER, Base64.encodeToString(wrapped, Base64.NO_WRAP))
                .commit();
    }

    private static byte[] wrapWithDeviceKey(SecretKey master)
            throws GeneralSecurityException, IOException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateWrapKey());
        byte[] sealed = cipher.doFinal(master.getEncoded());
        byte[] iv = cipher.getIV();
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (DataOutputStream out = new DataOutputStream(bytes)) {
            out.writeByte(WRAP_VERSION);
            out.writeByte(iv.length);
            out.write(iv);
            out.write(sealed);
        }
        return bytes.toByteArray();
    }

    private static SecretKey unwrapWithDeviceKey(byte[] wrapped)
            throws GeneralSecurityException, IOException {
        try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(wrapped))) {
            int version = in.readUnsignedByte();
            if (version != WRAP_VERSION) throw new IOException("unsupported key wrapper");
            int ivLength = in.readUnsignedByte();
            if (ivLength != NONCE_BYTES) throw new IOException("invalid key wrapper IV");
            byte[] iv = new byte[ivLength];
            in.readFully(iv);
            byte[] sealed = new byte[in.available()];
            in.readFully(sealed);
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE, getOrCreateWrapKey(),
                    new GCMParameterSpec(128, iv));
            byte[] raw = cipher.doFinal(sealed);
            try {
                return new SecretKeySpec(raw, "AES");
            } finally {
                java.util.Arrays.fill(raw, (byte) 0);
            }
        }
    }

    private static SecretKey getOrCreateWrapKey() throws GeneralSecurityException, IOException {
        KeyStore keyStore = KeyStore.getInstance(KEYSTORE);
        keyStore.load(null);
        KeyStore.Entry entry = keyStore.getEntry(WRAP_ALIAS, null);
        if (entry instanceof KeyStore.SecretKeyEntry) {
            return ((KeyStore.SecretKeyEntry) entry).getSecretKey();
        }
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,
                KEYSTORE);
        generator.init(new KeyGenParameterSpec.Builder(
                WRAP_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .setUserAuthenticationRequired(false)
                .build());
        return generator.generateKey();
    }

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext()
                .getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
    }
}
