package com.velvet.couplesgame.core.vault;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import androidx.test.core.app.ApplicationProvider;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.velvet.couplesgame.CouplesGameApp;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.util.Collections;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * End-to-end check of the private vault import pipeline on a device/emulator:
 * a picked JPEG becomes an encrypted .dat container, its thumbnail becomes an encrypted
 * .tmb container, decryption works in memory, and deletion removes every trace.
 */
@RunWith(AndroidJUnit4.class)
public class VaultRepositoryInstrumentedTest {

    private static final long TIMEOUT_SECONDS = 30;

    @Test
    public void keystoreKeySealsAndOpens() throws Exception {
        Context context = ApplicationProvider.getApplicationContext();
        javax.crypto.SecretKey key = VaultKeyManager.getOrCreateMasterKey(context);
        byte[] plain = new byte[]{1, 2, 3, 4, 5, 6, 7, 8};
        byte[] container = VaultCrypto.encryptToBytes(plain, key);
        org.junit.Assert.assertArrayEquals(plain, VaultCrypto.decryptAll(container, key));
    }

    @Test
    public void importEncryptsMediaAndThumbnailThenDeletes() throws Exception {
        Context context = ApplicationProvider.getApplicationContext();
        VaultRepository repository = ((CouplesGameApp) context).getContainer().vaultRepository;

        long albumId = firstAlbumId(repository);
        assertTrue(albumId > 0);

        File source = new File(context.getCacheDir(), "vault_import_source.jpg");
        Bitmap bitmap = Bitmap.createBitmap(320, 240, Bitmap.Config.ARGB_8888);
        bitmap.eraseColor(Color.rgb(90, 20, 110));
        try (FileOutputStream out = new FileOutputStream(source)) {
            bitmap.compress(Bitmap.CompressFormat.JPEG, 92, out);
        }
        bitmap.recycle();
        assertTrue(source.length() > 0);

        final VaultItem[] imported = new VaultItem[1];
        final AtomicInteger failed = new AtomicInteger(-1);
        CountDownLatch importLatch = new CountDownLatch(1);
        runOnMain(() -> repository.importTempFile(albumId, source, false,
                (items, failedCount) -> {
                    if (items != null && !items.isEmpty()) imported[0] = items.get(0);
                    failed.set(failedCount);
                    importLatch.countDown();
                }));
        assertTrue("import timed out", importLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        assertEquals(0, failed.get());
        assertNotNull(imported[0]);

        VaultItem item = imported[0];
        File dataFile = new File(item.path);
        assertTrue(dataFile.exists());
        assertTrue(dataFile.getName().endsWith(".dat"));
        assertTrue(VaultItem.TYPE_IMAGE.equals(item.type));

        // The stored container must not start with a JPEG SOI marker and must carry the
        // vault magic instead: the gallery can never index it as a photo.
        byte[] head = new byte[4];
        try (DataInputStream in = new DataInputStream(new FileInputStream(dataFile))) {
            in.readFully(head);
        }
        assertEquals('V', head[0]);
        assertEquals('L', head[1]);
        assertEquals('T', head[2]);
        assertEquals('1', head[3]);

        assertFalse(item.thumbPath.isEmpty());
        File thumbFile = new File(item.thumbPath);
        assertTrue(thumbFile.exists());
        assertTrue(thumbFile.getName().endsWith(".tmb"));
        try (DataInputStream in = new DataInputStream(new FileInputStream(thumbFile))) {
            in.readFully(head);
        }
        assertEquals('V', head[0]);

        // Thumbnails are decrypted into memory, never into a cache file.
        final AtomicReference<Bitmap> thumb = new AtomicReference<>();
        CountDownLatch thumbLatch = new CountDownLatch(1);
        runOnMain(() -> repository.loadThumb(item, value -> {
            thumb.set(value);
            thumbLatch.countDown();
        }));
        assertTrue(thumbLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        assertNotNull(thumb.get());
        assertTrue(thumb.get().getWidth() > 0);

        // Full media decrypts correctly on demand.
        final ByteArrayOutputStream decrypted = new ByteArrayOutputStream();
        CountDownLatch decryptLatch = new CountDownLatch(1);
        runOnMain(() -> repository.decryptToStream(item, decrypted, ok -> decryptLatch.countDown()));
        assertTrue(decryptLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        byte[] jpeg = decrypted.toByteArray();
        assertTrue(jpeg.length > 100);
        assertEquals((byte) 0xFF, jpeg[0]);
        assertEquals((byte) 0xD8, jpeg[1]);

        // No plaintext media ever lands in the encrypted data/thumbnail directories.
        assertNoPlaintextMedia(new File(context.getFilesDir(), "velvet_vault/data"));
        assertNoPlaintextMedia(new File(context.getFilesDir(), "velvet_vault/thumbs"));

        CountDownLatch deleteLatch = new CountDownLatch(1);
        runOnMain(() -> repository.deleteItems(Collections.singletonList(item),
                deleteLatch::countDown));
        assertTrue(deleteLatch.await(TIMEOUT_SECONDS, TimeUnit.SECONDS));
        assertFalse(dataFile.exists());
        assertFalse(thumbFile.exists());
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

    private void assertNoPlaintextMedia(File root) {
        File[] files = root.listFiles();
        if (files == null) return;
        for (File file : files) {
            if (file.isDirectory()) {
                assertNoPlaintextMedia(file);
                continue;
            }
            String name = file.getName().toLowerCase(java.util.Locale.US);
            assertFalse("plaintext media leaked: " + file, name.endsWith(".jpg")
                    || name.endsWith(".jpeg") || name.endsWith(".png")
                    || name.endsWith(".mp4") || name.endsWith(".webp"));
        }
    }

    private static void runOnMain(Runnable action) {
        InstrumentationRegistry.getInstrumentation().runOnMainSync(action);
    }
}
