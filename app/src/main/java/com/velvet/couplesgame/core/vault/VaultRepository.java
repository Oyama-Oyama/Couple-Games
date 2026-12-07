package com.velvet.couplesgame.core.vault;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import com.velvet.couplesgame.R;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executor;
import javax.crypto.SecretKey;

/**
 * Coordinates the private vault: sub-albums, encrypted items, import compression,
 * in-memory thumbnail decryption, export and destruction.
 *
 * <p>All file bytes stored by this repository are AES-256-GCM containers with {@code .dat}
 * or {@code .tmb} suffixes. The master key is random and stored wrapped by the Android
 * Keystore; a passphrase-wrapped copy can be exported in backups. Thumbnails are decrypted
 * only into memory ({@link VaultImageCache}); no plaintext image is ever written to a cache
 * directory.</p>
 */
public final class VaultRepository {

    public interface Callback<T> {
        void onResult(T value);
    }

    public interface ImportCallback {
        void onFinished(List<VaultItem> imported, int failedCount);
    }

    private static final long MAX_IMAGE_CONTAINER_BYTES = 96L * 1024 * 1024;
    private static final int VIEWER_MAX_EDGE_PX = 2048;
    private static final String PREF_NAME = "velvet_vault";
    private static final String KEY_SEEDED = "seeded_v1";

    private final Context appContext;
    private final Executor ioExecutor;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final VaultDatabase database;
    private final VaultSession session;
    private final File dataDir;
    private final File thumbDir;
    private final File tempDir;
    private final VaultMediaProcessor processor;

    private SecretKey cachedKey;
    private SecretKey legacyKey;
    private final java.util.concurrent.CountDownLatch keyReady =
            new java.util.concurrent.CountDownLatch(1);

    public VaultRepository(Context context, Executor ioExecutor, VaultSession session) {
        this.appContext = context.getApplicationContext();
        this.ioExecutor = ioExecutor;
        this.session = session;
        File root = new File(appContext.getFilesDir(), "velvet_vault");
        this.dataDir = new File(root, "data");
        this.thumbDir = new File(root, "thumbs");
        this.tempDir = new File(root, "tmp");
        dataDir.mkdirs();
        thumbDir.mkdirs();
        tempDir.mkdirs();
        this.database = VaultDatabase.create(appContext);
        this.processor = new VaultMediaProcessor(appContext, ioExecutor, this::vaultKey,
                dataDir, thumbDir, tempDir);
        ioExecutor.execute(this::bootstrapKeys);
    }

    /**
     * Loads the portable master key and migrates any files still encrypted with the old
     * device-bound key. Every read waits for this to finish.
     */
    private void bootstrapKeys() {
        try {
            // A crash during capture can leave a plaintext temp file behind; never keep it.
            File[] leftovers = tempDir.listFiles();
            if (leftovers != null) {
                for (File file : leftovers) VaultMediaProcessor.shred(file);
            }
            SecretKey master = VaultKeyManager.getOrCreateMasterKey(appContext);
            SecretKey legacy = VaultKeyManager.legacyKeyOrNull();
            if (legacy != null) {
                boolean migrated = migrateLegacyFiles(legacy, master);
                if (migrated) {
                    VaultKeyManager.deleteLegacyKey();
                    legacy = null;
                }
            }
            cachedKey = master;
            legacyKey = legacy;
        } catch (Exception e) {
            android.util.Log.e("VaultRepository", "vault key bootstrap failed", e);
        } finally {
            keyReady.countDown();
        }
    }

    private boolean migrateLegacyFiles(SecretKey legacy, SecretKey master) {
        boolean allOk = true;
        for (VaultItemEntity entity : database.itemDao().all()) {
            if (!migrateFile(entity.path, legacy, master)) allOk = false;
            if (entity.thumbPath != null && !entity.thumbPath.isEmpty()
                    && !migrateFile(entity.thumbPath, legacy, master)) {
                allOk = false;
            }
        }
        return allOk;
    }

    private boolean migrateFile(String path, SecretKey legacy, SecretKey master) {
        File file = new File(path);
        if (!file.isFile()) return true;
        try (RandomAccessFile raf = new RandomAccessFile(file, "r")) {
            VaultCrypto.Header header = VaultCrypto.readHeader(raf);
            try {
                VaultCrypto.readChunk(raf, header, master, 0);
                return true; // already encrypted with the portable key
            } catch (IOException ignored) {
                // Still sealed with the legacy device key: fall through to migration.
            }
        } catch (Exception e) {
            android.util.Log.e("VaultRepository", "legacy key check failed for " + path, e);
            return false;
        }

        File temp = new File(file.getParentFile(), file.getName() + ".mig");
        try (InputStream in = new BufferedInputStream(new FileInputStream(file));
             OutputStream out = new BufferedOutputStream(new FileOutputStream(temp))) {
            VaultCrypto.transcode(in, legacy, out, master);
        } catch (Exception e) {
            android.util.Log.e("VaultRepository", "legacy key migration failed for " + path, e);
            //noinspection ResultOfMethodCallIgnored
            temp.delete();
            return false;
        }
        //noinspection ResultOfMethodCallIgnored
        file.delete();
        return temp.renameTo(file);
    }

    private void awaitKeys() {
        if (keyReady.getCount() == 0) return;
        try {
            keyReady.await();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    public SecretKey vaultKey() {
        awaitKeys();
        SecretKey key = cachedKey;
        if (key == null) {
            throw new IllegalStateException("vault key unavailable");
        }
        return key;
    }

    /** Master key first, legacy device key only while a failed migration is retried. */
    public SecretKey[] readKeys() {
        awaitKeys();
        SecretKey master = cachedKey;
        SecretKey legacy = legacyKey;
        if (master == null) throw new IllegalStateException("vault key unavailable");
        return legacy == null ? new SecretKey[]{master} : new SecretKey[]{master, legacy};
    }

    public VaultSession session() {
        return session;
    }

    /** Flushes the vault WAL before the backup copies the database files. */
    public void checkpointForBackup() {
        try {
            database.getOpenHelper().getWritableDatabase()
                    .execSQL("PRAGMA wal_checkpoint(FULL)");
        } catch (Exception ignored) {
            // Database and WAL are archived together.
        }
    }

    /** True while some files still use the old device-bound key and cannot be exported. */
    public boolean hasLegacyKey() {
        awaitKeys();
        return legacyKey != null;
    }


    // ------------------------------------------------------------------ albums

    /** Seeds three example sub-albums the first time the vault is opened. */
    public void ensureSeeded(Runnable done) {
        ioExecutor.execute(() -> {
            android.content.SharedPreferences prefs = appContext.getSharedPreferences(
                    PREF_NAME, Context.MODE_PRIVATE);
            if (!prefs.getBoolean(KEY_SEEDED, false)) {
                long now = System.currentTimeMillis();
                database.albumDao().insert(new VaultAlbumEntity(
                        appContext.getString(R.string.vault_default_album_daily), now, false));
                database.albumDao().insert(new VaultAlbumEntity(
                        appContext.getString(R.string.vault_default_album_travel), now, false));
                database.albumDao().insert(new VaultAlbumEntity(
                        appContext.getString(R.string.vault_default_album_secret), now, true));
                prefs.edit().putBoolean(KEY_SEEDED, true).apply();
            }
            if (done != null) mainHandler.post(done);
        });
    }

    public void loadAlbums(Callback<List<VaultAlbum>> callback) {
        ioExecutor.execute(() -> {
            List<VaultAlbum> albums = new ArrayList<>();
            for (VaultAlbumEntity entity : database.albumDao().all()) {
                albums.add(new VaultAlbum(entity.id, entity.name, entity.createdAt, entity.secret,
                        entity.hasPassword(),
                        database.itemDao().countInAlbum(entity.id)));
            }
            mainHandler.post(() -> callback.onResult(albums));
        });
    }

    public void loadAlbum(long albumId, Callback<VaultAlbum> callback) {
        ioExecutor.execute(() -> {
            VaultAlbumEntity entity = database.albumDao().byId(albumId);
            VaultAlbum album = entity == null ? null
                    : new VaultAlbum(entity.id, entity.name, entity.createdAt, entity.secret,
                    entity.hasPassword(), database.itemDao().countInAlbum(entity.id));
            mainHandler.post(() -> callback.onResult(album));
        });
    }

    public void firstAlbumId(Callback<Long> callback) {
        ioExecutor.execute(() -> {
            List<VaultAlbumEntity> albums = database.albumDao().all();
            long id = albums.isEmpty() ? -1L : albums.get(0).id;
            mainHandler.post(() -> callback.onResult(id));
        });
    }

    public void createAlbum(String name, String password, Callback<Long> callback) {
        ioExecutor.execute(() -> {
            VaultAlbumEntity entity = new VaultAlbumEntity(name, System.currentTimeMillis(),
                    password != null && !password.isEmpty());
            applyPassword(entity, password);
            long id = database.albumDao().insert(entity);
            mainHandler.post(() -> callback.onResult(id));
        });
    }

    public void updateAlbumPassword(long albumId, String password, Callback<Boolean> callback) {
        ioExecutor.execute(() -> {
            VaultAlbumEntity entity = database.albumDao().byId(albumId);
            if (entity == null || (entity.hasPassword() && !session.isUnlocked(albumId))) {
                mainHandler.post(() -> callback.onResult(false));
                return;
            }
            applyPassword(entity, password);
            database.albumDao().update(entity);
            session.unlock(albumId);
            mainHandler.post(() -> callback.onResult(true));
        });
    }

    public void verifyAlbumPassword(long albumId, String password, Callback<Boolean> callback) {
        ioExecutor.execute(() -> {
            VaultAlbumEntity entity = database.albumDao().byId(albumId);
            boolean ok = entity == null || !entity.hasPassword()
                    || VaultPasswordHasher.verify(password == null ? new char[0]
                                    : password.toCharArray(),
                            VaultPasswordHasher.fromHex(entity.passwordSalt),
                            VaultPasswordHasher.fromHex(entity.passwordHash),
                            entity.passwordIterations);
            if (ok) session.unlock(albumId);
            mainHandler.post(() -> callback.onResult(ok));
        });
    }

    private static void applyPassword(VaultAlbumEntity entity, String password) {
        if (password == null || VaultPasswordHasher.isBlank(password.toCharArray())) {
            entity.passwordHash = "";
            entity.passwordSalt = "";
            entity.passwordIterations = VaultPasswordHasher.ITERATIONS;
            return;
        }
        byte[] salt = VaultPasswordHasher.newSalt();
        byte[] hash = VaultPasswordHasher.derive(password.toCharArray(), salt,
                VaultPasswordHasher.ITERATIONS);
        entity.passwordHash = VaultPasswordHasher.toHex(hash);
        entity.passwordSalt = VaultPasswordHasher.toHex(salt);
        entity.passwordIterations = VaultPasswordHasher.ITERATIONS;
    }

    public void deleteAlbum(long albumId, Callback<Boolean> callback) {
        ioExecutor.execute(() -> {
            VaultAlbumEntity album = database.albumDao().byId(albumId);
            if (album == null || (album.hasPassword() && !session.isUnlocked(albumId))) {
                mainHandler.post(() -> callback.onResult(false));
                return;
            }
            for (VaultItemEntity entity : database.itemDao().byAlbum(albumId)) {
                VaultMediaProcessor.shred(new File(entity.path));
                if (entity.thumbPath != null && !entity.thumbPath.isEmpty()) {
                    VaultMediaProcessor.shred(new File(entity.thumbPath));
                }
            }
            database.itemDao().deleteByAlbum(albumId);
            database.albumDao().delete(albumId);
            session.lock(albumId);
            mainHandler.post(() -> callback.onResult(true));
        });
    }

    // ------------------------------------------------------------------ items

    public void loadItems(long albumId, Callback<List<VaultItem>> callback) {
        ioExecutor.execute(() -> {
            List<VaultItem> items = new ArrayList<>();
            for (VaultItemEntity entity : database.itemDao().byAlbum(albumId)) {
                items.add(entity.toModel());
            }
            mainHandler.post(() -> callback.onResult(items));
        });
    }

    public void getItem(long itemId, Callback<VaultItem> callback) {
        ioExecutor.execute(() -> {
            VaultItemEntity entity = database.itemDao().byId(itemId);
            VaultItem item = entity == null ? null : entity.toModel();
            mainHandler.post(() -> callback.onResult(item));
        });
    }

    public void importUris(long albumId, List<Uri> uris, ImportCallback callback) {
        importUris(albumId, uris, false, callback);
    }

    public void importUris(long albumId, List<Uri> uris, boolean compress,
                           ImportCallback callback) {
        List<Uri> queue = uris == null ? new ArrayList<>() : new ArrayList<>(uris);
        List<VaultItem> imported = new ArrayList<>();
        int[] failed = new int[]{0};
        processNext(albumId, queue, 0, compress, imported, failed, callback);
    }

    private void processNext(long albumId, List<Uri> queue, int index, boolean compress,
                             List<VaultItem> imported, int[] failed, ImportCallback callback) {
        if (index >= queue.size()) {
            callback.onFinished(imported, failed[0]);
            return;
        }
        Uri uri = queue.get(index);
        processor.processUri(uri, titleOf(uri), compress, processed -> {
            if (processed == null) {
                failed[0]++;
                processNext(albumId, queue, index + 1, compress, imported, failed, callback);
                return;
            }
            ioExecutor.execute(() -> {
                VaultItem item = insertProcessed(albumId, processed, uri.toString());
                mainHandler.post(() -> {
                    if (item == null) failed[0]++;
                    else imported.add(item);
                    processNext(albumId, queue, index + 1, compress, imported, failed, callback);
                });
            });
        });
    }

    public void importTempFile(long albumId, File tempFile, boolean video, ImportCallback callback) {
        List<VaultItem> imported = new ArrayList<>();
        int[] failed = new int[]{0};
        processor.processTempFile(tempFile, video, titleOf(tempFile), processed -> {
            if (processed == null) {
                failed[0]++;
                VaultMediaProcessor.shred(tempFile);
                callback.onFinished(imported, failed[0]);
                return;
            }
            ioExecutor.execute(() -> {
                VaultItem item = insertProcessed(albumId, processed, "");
                VaultMediaProcessor.shred(tempFile);
                mainHandler.post(() -> {
                    if (item == null) failed[0]++;
                    else imported.add(item);
                    callback.onFinished(imported, failed[0]);
                });
            });
        });
    }

    private VaultItem insertProcessed(long albumId, VaultMediaProcessor.Processed processed,
                                      String sourceUri) {
        VaultItemEntity entity = new VaultItemEntity();
        entity.albumId = albumId;
        entity.type = processed.type;
        entity.path = processed.path;
        entity.thumbPath = processed.thumbPath;
        entity.title = processed.title;
        entity.mime = processed.mime;
        entity.width = processed.width;
        entity.height = processed.height;
        entity.durationMs = processed.durationMs;
        entity.sizeBytes = processed.sizeBytes;
        entity.createdAt = System.currentTimeMillis();
        entity.sourceUri = sourceUri == null ? "" : sourceUri;
        long id = database.itemDao().insert(entity);
        return database.itemDao().byId(id).toModel();
    }

    public void deleteItems(List<VaultItem> items, Runnable done) {
        if (items == null || items.isEmpty()) {
            if (done != null) done.run();
            return;
        }
        ioExecutor.execute(() -> {
            for (VaultItem item : items) {
                if (item == null) continue;
                database.itemDao().delete(item.id);
                VaultMediaProcessor.shred(new File(item.path));
                if (!item.thumbPath.isEmpty()) {
                    VaultMediaProcessor.shred(new File(item.thumbPath));
                }
                VaultImageCache.clear();
            }
            mainHandler.post(done);
        });
    }

    public void markViewed(long itemId) {
        ioExecutor.execute(() -> database.itemDao().incrementViewCount(itemId));
    }

    // ------------------------------------------------------------------ reading

    public void loadThumb(VaultItem item, Callback<Bitmap> callback) {
        if (item == null || !item.hasThumbnail()) {
            callback.onResult(null);
            return;
        }
        Bitmap cached = VaultImageCache.get(item.thumbPath);
        if (cached != null) {
            callback.onResult(cached);
            return;
        }
        ioExecutor.execute(() -> {
            Bitmap bitmap = null;
            try {
                byte[] container = readFile(item.thumbPath);
                byte[] jpeg = decryptBytes(container, MAX_IMAGE_CONTAINER_BYTES);
                bitmap = decode(jpeg, 640);
            } catch (Exception ignored) {
            }
            if (bitmap != null) VaultImageCache.put(item.thumbPath, bitmap);
            Bitmap result = bitmap;
            mainHandler.post(() -> callback.onResult(result));
        });
    }

    public void loadFullImage(VaultItem item, Callback<Bitmap> callback) {
        if (item == null || item.isVideo()) {
            callback.onResult(null);
            return;
        }
        ioExecutor.execute(() -> {
            Bitmap bitmap = null;
            try {
                File file = new File(item.path);
                if (file.length() > 0 && file.length() <= MAX_IMAGE_CONTAINER_BYTES) {
                    // Stream-decrypt: only one chunk plus the decoded bitmap live in memory.
                    bitmap = decodeOrientedStream(item.path, VIEWER_MAX_EDGE_PX);
                }
            } catch (Exception ignored) {
            }
            Bitmap result = bitmap;
            mainHandler.post(() -> callback.onResult(result));
        });
    }

    /** Opens an item with whichever key still authenticates it (legacy files included). */
    public SecretKey keyFor(VaultItem item) throws IOException {
        if (item == null) throw new IOException("missing vault item");
        SecretKey key = keyForPath(item.path);
        if (key == null) throw new IOException("no vault key for item");
        return key;
    }

    private SecretKey keyForPath(String path) {
        try (RandomAccessFile raf = new RandomAccessFile(path, "r")) {
            VaultCrypto.Header header = VaultCrypto.readHeader(raf);
            for (SecretKey key : readKeys()) {
                try {
                    VaultCrypto.readChunk(raf, header, key, 0);
                    return key;
                } catch (Exception ignored) {
                    // Wrong key for this file; try the next one.
                }
            }
        } catch (Exception ignored) {
        }
        return null;
    }

    private byte[] decryptBytes(byte[] container, long maxBytes) {
        for (SecretKey key : readKeys()) {
            try {
                return VaultCrypto.decryptAll(new ByteArrayInputStream(container), key, maxBytes);
            } catch (Exception ignored) {
                // Try the next key (legacy files during an interrupted migration).
            }
        }
        return null;
    }

    public void decryptToStream(VaultItem item, OutputStream out, Callback<Boolean> callback) {
        ioExecutor.execute(() -> {
            boolean ok = false;
            try (InputStream in = new BufferedInputStream(new FileInputStream(item.path))) {
                SecretKey key = keyForPath(item.path);
                if (key == null) throw new IOException("no key");
                VaultCrypto.decrypt(in, out, key);
                ok = true;
            } catch (Exception ignored) {
            }
            boolean result = ok;
            mainHandler.post(() -> callback.onResult(result));
        });
    }

    public void exportToUri(VaultItem item, Uri target, Callback<Boolean> callback) {
        ioExecutor.execute(() -> {
            boolean ok = false;
            try (InputStream in = new BufferedInputStream(new FileInputStream(item.path));
                 OutputStream out = appContext.getContentResolver()
                         .openOutputStream(target, "wt")) {
                if (out == null) throw new IllegalStateException("no output stream");
                SecretKey key = keyForPath(item.path);
                if (key == null) throw new IOException("no key");
                VaultCrypto.decrypt(in, out, key);
                ok = true;
            } catch (Exception ignored) {
            }
            boolean result = ok;
            mainHandler.post(() -> callback.onResult(result));
        });
    }

    public String mimeOf(VaultItem item) {
        return item == null ? "application/octet-stream" : item.mimeOrDefault();
    }

    public String exportFileName(VaultItem item) {
        String base = item.title == null || item.title.isEmpty() ? "velvet_" + item.id : item.title;
        int dot = base.lastIndexOf('.');
        if (dot > 0) base = base.substring(0, dot);
        String safe = base.replaceAll("[^\\p{L}\\p{N}_-]", "_");
        if (safe.isEmpty()) safe = "velvet_" + item.id;
        return safe + "." + extensionFor(item.mimeOrDefault(), item.isVideo());
    }

    private static String extensionFor(String mime, boolean video) {
        String normalized = mime == null ? "" : mime.toLowerCase(java.util.Locale.US);
        switch (normalized) {
            case "image/png":
                return "png";
            case "image/webp":
                return "webp";
            case "image/heic":
            case "image/heif":
                return "heic";
            case "image/gif":
                return "gif";
            case "video/webm":
                return "webm";
            case "video/quicktime":
                return "mov";
            case "video/3gpp":
                return "3gp";
            case "video/mp4":
                return "mp4";
            default:
                return video ? "mp4" : "jpg";
        }
    }

    private static byte[] readFile(String path) throws Exception {
        try (InputStream in = new BufferedInputStream(new FileInputStream(path))) {
            byte[] buffer = new byte[Math.max(1024, in.available())];
            java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
            int read;
            while ((read = in.read(buffer)) != -1) {
                out.write(buffer, 0, read);
            }
            return out.toByteArray();
        }
    }

    private static Bitmap decode(byte[] bytes, int maxEdge) {
        if (bytes == null || bytes.length == 0) return null;
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeByteArray(bytes, 0, bytes.length, bounds);
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        int sample = 1;
        while (Math.max(bounds.outWidth / (sample * 2), bounds.outHeight / (sample * 2))
                >= maxEdge) {
            sample *= 2;
        }
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sample;
        try {
            return BitmapFactory.decodeByteArray(bytes, 0, bytes.length, options);
        } catch (OutOfMemoryError e) {
            return null;
        }
    }

    /** Decodes a large original by streaming decryption, so no full-size byte arrays are kept. */
    private Bitmap decodeOrientedStream(String path, int maxEdge) {
        for (SecretKey key : readKeys()) {
            try {
                Bitmap decoded = decodeStream(path, key, maxEdge);
                if (decoded == null) continue;
                return applyOrientation(decoded, readOrientation(path, key));
            } catch (Exception ignored) {
                // Try the next key (legacy alias during migration).
            }
        }
        return null;
    }

    private static InputStream decryptStream(String path, SecretKey key) throws Exception {
        return VaultCrypto.openDecryptingStream(
                new BufferedInputStream(new FileInputStream(path)), key);
    }

    private static Bitmap decodeStream(String path, SecretKey key, int maxEdge) throws Exception {
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        try (InputStream in = decryptStream(path, key)) {
            BitmapFactory.decodeStream(in, null, bounds);
        }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        int sample = 1;
        while (Math.max(bounds.outWidth / (sample * 2), bounds.outHeight / (sample * 2))
                >= maxEdge) {
            sample *= 2;
        }
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sample;
        try (InputStream in = decryptStream(path, key)) {
            return BitmapFactory.decodeStream(in, null, options);
        }
    }

    private static int readOrientation(String path, SecretKey key) {
        try (InputStream in = decryptStream(path, key)) {
            return new ExifInterface(in).getAttributeInt(
                    ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
        } catch (Exception ignored) {
            return ExifInterface.ORIENTATION_NORMAL;
        }
    }

    /** BitmapFactory ignores EXIF rotation, so apply it when originals are shown. */
    private static Bitmap decodeOriented(byte[] bytes, int maxEdge) {
        Bitmap decoded = decode(bytes, maxEdge);
        if (decoded == null) return null;
        int orientation = ExifInterface.ORIENTATION_NORMAL;
        try (ByteArrayInputStream in = new ByteArrayInputStream(bytes)) {
            orientation = new ExifInterface(in).getAttributeInt(
                    ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
        } catch (Exception ignored) {
            return decoded;
        }
        return applyOrientation(decoded, orientation);
    }

    private static Bitmap applyOrientation(Bitmap decoded, int orientation) {
        Matrix matrix = new Matrix();
        switch (orientation) {
            case ExifInterface.ORIENTATION_FLIP_HORIZONTAL:
                matrix.setScale(-1, 1);
                break;
            case ExifInterface.ORIENTATION_ROTATE_180:
                matrix.setRotate(180);
                break;
            case ExifInterface.ORIENTATION_FLIP_VERTICAL:
                matrix.setScale(1, -1);
                break;
            case ExifInterface.ORIENTATION_TRANSPOSE:
                matrix.setRotate(90);
                matrix.postScale(-1, 1);
                break;
            case ExifInterface.ORIENTATION_ROTATE_90:
                matrix.setRotate(90);
                break;
            case ExifInterface.ORIENTATION_TRANSVERSE:
                matrix.setRotate(-90);
                matrix.postScale(-1, 1);
                break;
            case ExifInterface.ORIENTATION_ROTATE_270:
                matrix.setRotate(-90);
                break;
            default:
                return decoded;
        }
        try {
            Bitmap oriented = Bitmap.createBitmap(decoded, 0, 0,
                    decoded.getWidth(), decoded.getHeight(), matrix, true);
            if (oriented != decoded) decoded.recycle();
            return oriented;
        } catch (OutOfMemoryError | IllegalArgumentException e) {
            return decoded;
        }
    }

    private String titleOf(Uri uri) {
        String name = null;
        try (android.database.Cursor cursor = appContext.getContentResolver().query(uri,
                new String[]{android.provider.OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                name = cursor.getString(0);
            }
        } catch (Exception ignored) {
        }
        if (name == null) name = uri.getLastPathSegment();
        return name == null ? "" : name;
    }

    private static String titleOf(File file) {
        String name = file.getName();
        int dot = name.lastIndexOf('.');
        return dot > 0 ? name.substring(0, dot) : name;
    }
}
