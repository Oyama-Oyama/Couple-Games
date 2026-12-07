package com.velvet.couplesgame.core.backup;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import androidx.test.core.app.ApplicationProvider;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.CouplesGameApp;
import com.velvet.couplesgame.core.vault.VaultCrypto;
import com.velvet.couplesgame.core.vault.VaultKeyManager;
import com.velvet.couplesgame.core.vault.VaultRepository;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;
import javax.crypto.SecretKey;
import org.junit.Test;
import org.junit.runner.RunWith;

@RunWith(AndroidJUnit4.class)
public class AppBackupInstrumentedTest {

    private static final long TIMEOUT_SECONDS = 30;
    private static final char[] PASSPHRASE = "vault-backup-42".toCharArray();

    @Test
    public void exportIncludesPortableVaultKeyAndRejectsWrongPassphrase() throws Exception {
        Context context = ApplicationProvider.getApplicationContext();
        AppContainer container = ((CouplesGameApp) context).getContainer();
        AppBackupManager manager = new AppBackupManager(context, container);

        ByteArrayOutputStream archive = new ByteArrayOutputStream();
        AppBackupManager.Summary summary = manager.exportToStream(archive, PASSPHRASE.clone());

        assertTrue("backup should contain files", summary.files > 0);
        assertTrue("backup should contain bytes", summary.bytes > 0);
        assertTrue(summary.createdAt > 0);

        boolean hasPortableKey = false;
        boolean hasVaultDb = false;
        try (ZipInputStream zip = new ZipInputStream(
                new ByteArrayInputStream(archive.toByteArray()))) {
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                String name = entry.getName();
                assertFalse("vault media must not stay in the plain files tree",
                        name.startsWith("files/velvet_vault/"));
                assertFalse("vault database must not use the public database prefix",
                        name.startsWith("databases/velvet_vault_private.db"));
                assertFalse("vault prefs must stay out",
                        name.equals("shared_prefs/velvet_vault.xml"));
                assertFalse("device-wrapped vault key prefs must stay out",
                        name.equals("shared_prefs/velvet_vault_keys.xml"));
                assertFalse("Play entitlements must stay out",
                        name.equals("shared_prefs/velvet_entitlements.xml"));
                if (name.equals(AppBackupManager.MANIFEST_ENTRY)) continue;
                if (name.startsWith("databases/")) {
                    assertTrue("only app databases belong in the archive: " + name,
                            name.startsWith("databases/velvet_couples_offline.db")
                                    || name.startsWith("databases/velvet_intimacy_private.db"));
                }
                if (name.startsWith("vault/vault_key.portable")) hasPortableKey = true;
                if (name.startsWith("vault/databases/")) hasVaultDb = true;
            }
        }
        assertTrue("portable vault key is required for cross-device restore", hasPortableKey);
        assertTrue("vault database is archived under vault/", hasVaultDb);

        AppBackupManager.Preview preview = manager.analyzeStream(
                new ByteArrayInputStream(archive.toByteArray()));
        try {
            assertTrue(preview.files > 0);
            assertTrue(preview.prefs > 0);
            assertTrue(preview.createdAt > 0);
            assertTrue(preview.requiresVaultPassphrase);
            assertTrue(preview.stagingDir.isDirectory());
            assertTrue(new File(preview.stagingDir, "vault/vault_key.portable").isFile());

            byte[] portable = java.nio.file.Files.readAllBytes(
                    new File(preview.stagingDir, "vault/vault_key.portable").toPath());
            SecretKey master = VaultKeyManager.unwrapFromBackup(portable, PASSPHRASE.clone());
            assertNotNull(master);
            assertTrue(master.getEncoded().length == 32);

            assertTrue("wrong passphrase must fail", !canUnlock(manager, preview,
                    "not-the-passphrase".toCharArray()));
            assertTrue("correct passphrase must unlock the vault", canUnlock(manager, preview,
                    PASSPHRASE.clone()));
            assertTrue(new File(preview.stagingDir, "vault_key.device").isFile());
        } finally {
            manager.discard(preview);
        }
    }

    @Test
    public void restoredBackupDecryptsVaultOnFreshKeyring() throws Exception {
        Context context = ApplicationProvider.getApplicationContext();
        AppContainer container = ((CouplesGameApp) context).getContainer();
        VaultRepository repository = container.vaultRepository;

        // Make sure the vault actually holds an encrypted item.
        long albumId = firstAlbumId(repository);
        assertTrue(albumId > 0);
        File source = new File(context.getCacheDir(), "backup_source.jpg");
        Bitmap bitmap = Bitmap.createBitmap(160, 120, Bitmap.Config.ARGB_8888);
        bitmap.eraseColor(Color.rgb(20, 90, 160));
        try (FileOutputStream out = new FileOutputStream(source)) {
            bitmap.compress(Bitmap.CompressFormat.JPEG, 90, out);
        }
        bitmap.recycle();
        assertEquals(0, importFile(repository, albumId, source));

        AppBackupManager manager = new AppBackupManager(context, container);
        ByteArrayOutputStream archive = new ByteArrayOutputStream();
        AppBackupManager.Summary summary = manager.exportToStream(archive, PASSPHRASE.clone());
        assertTrue("vault media must be archived", summary.vaultItems >= 1);

        // Simulate a different device: nothing is left of this device's keyring.
        context.getSharedPreferences("velvet_vault_keys", Context.MODE_PRIVATE)
                .edit().clear().commit();

        AppBackupManager.Preview preview = manager.analyzeStream(
                new ByteArrayInputStream(archive.toByteArray()));
        assertTrue(preview.requiresVaultPassphrase);
        assertTrue(canUnlock(manager, preview, PASSPHRASE.clone()));

        AtomicBoolean staged = new AtomicBoolean(false);
        CountDownLatch restoreLatch = new CountDownLatch(1);
        manager.restore(preview, new AppBackupManager.Callback<Void>() {
            @Override
            public void onSuccess(Void value) {
                staged.set(true);
                restoreLatch.countDown();
            }

            @Override
            public void onError(Exception error) {
                staged.set(false);
                restoreLatch.countDown();
            }
        });
        assertTrue(restoreLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        assertTrue("restore must be staged", staged.get());

        // This is what the next app launch does before any database is opened.
        AppBackupManager.applyPendingRestore(context);

        SecretKey restored = VaultKeyManager.getOrCreateMasterKey(context);
        assertNotNull(restored);
        assertTrue(new File(context.getDataDir(), "databases/velvet_vault_private.db").isFile());

        File dataDir = new File(context.getFilesDir(), "velvet_vault/data");
        File[] files = dataDir.listFiles();
        assertNotNull(files);
        boolean decrypted = false;
        for (File file : files) {
            if (!file.getName().endsWith(".dat")) continue;
            try (RandomAccessFile raf = new RandomAccessFile(file, "r")) {
                VaultCrypto.Header header = VaultCrypto.readHeader(raf);
                byte[] first = VaultCrypto.readChunk(raf, header, restored, 0);
                assertTrue(first.length > 0);
                assertEquals((byte) 0xFF, first[0]);
                assertEquals((byte) 0xD8, first[1]);
                decrypted = true;
                break;
            }
        }
        assertTrue("restored vault media must decrypt with the restored key", decrypted);
    }

    private long firstAlbumId(VaultRepository repository) throws Exception {
        long[] albumId = new long[]{-1L};
        CountDownLatch seedLatch = new CountDownLatch(1);
        runOnMain(() -> repository.ensureSeeded(seedLatch::countDown));
        assertTrue(seedLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));

        CountDownLatch albumLatch = new CountDownLatch(1);
        runOnMain(() -> repository.firstAlbumId(id -> {
            albumId[0] = id;
            albumLatch.countDown();
        }));
        assertTrue(albumLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        return albumId[0];
    }

    private int importFile(VaultRepository repository, long albumId, File source)
            throws Exception {
        AtomicInteger failed = new AtomicInteger(-1);
        CountDownLatch latch = new CountDownLatch(1);
        runOnMain(() -> repository.importTempFile(albumId, source, false,
                (items, failedCount) -> {
                    failed.set(failedCount);
                    latch.countDown();
                }));
        assertTrue(latch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        return failed.get();
    }

    private static void runOnMain(Runnable action) {
        androidx.test.platform.app.InstrumentationRegistry.getInstrumentation()
                .runOnMainSync(action);
    }

    private boolean canUnlock(AppBackupManager manager, AppBackupManager.Preview preview,
                              char[] passphrase) throws Exception {
        AtomicBoolean success = new AtomicBoolean(false);
        CountDownLatch latch = new CountDownLatch(1);
        manager.unlockVault(preview, passphrase, new AppBackupManager.Callback<Void>() {
            @Override
            public void onSuccess(Void value) {
                success.set(true);
                latch.countDown();
            }

            @Override
            public void onError(Exception error) {
                success.set(false);
                latch.countDown();
            }
        });
        assertTrue(latch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        return success.get();
    }

    @Test
    public void rejectsForeignZip() throws Exception {
        Context context = ApplicationProvider.getApplicationContext();
        AppContainer container = ((CouplesGameApp) context).getContainer();
        AppBackupManager manager = new AppBackupManager(context, container);

        ByteArrayOutputStream archive = new ByteArrayOutputStream();
        try (ZipOutputStream zip = new ZipOutputStream(archive)) {
            zip.putNextEntry(new ZipEntry("notes.txt"));
            zip.write("definitely not a backup".getBytes(StandardCharsets.UTF_8));
            zip.closeEntry();
        }

        boolean rejected = false;
        try {
            manager.analyzeStream(new ByteArrayInputStream(archive.toByteArray()));
        } catch (IOException expected) {
            rejected = true;
        }
        assertTrue("a foreign zip must be rejected", rejected);
    }
}
