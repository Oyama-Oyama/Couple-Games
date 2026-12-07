package com.velvet.couplesgame.core.backup;

import android.content.Context;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import com.velvet.couplesgame.AppContainer;
import com.velvet.couplesgame.BuildConfig;
import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ExecutorService;
import java.util.zip.Deflater;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;
import javax.crypto.SecretKey;

/**
 * One-file backup of the on-device data: shared preferences, Room databases, the files
 * directory (private-calendar media included), and the private vault.
 *
 * <p>The vault master key is portable: it is wrapped with a user-supplied backup passphrase
 * and stored as {@code vault/vault_key.portable}. On restore the passphrase unwraps it and the
 * key is re-wrapped with the destination device's Android Keystore before the app restarts.</p>
 *
 * <p>Restore is applied on the next app launch, before {@link AppContainer} opens any
 * database or preference file. This avoids swapping SQLite files underneath live connections
 * and lets the current process exit cleanly.</p>
 */
public final class AppBackupManager {
    private static final String TAG = "AppBackupManager";

    public static final String MANIFEST_ENTRY = "velvet_backup.manifest";
    public static final int FORMAT_VERSION = 1;

    private static final String KIND = "velvet-backup";
    private static final String PREFS_DIR = "shared_prefs";
    private static final String DATABASES_DIR = "databases";
    private static final String FILES_DIR = "files";
    private static final String VAULT_DIR = "velvet_vault";
    private static final String ENTITLEMENT_PREF = "velvet_entitlements.xml";
    private static final String VAULT_PREF = "velvet_vault.xml";
    private static final String VAULT_KEYS_PREF = "velvet_vault_keys.xml";
    private static final String VAULT_KEYS_PREF_NAME = "velvet_vault_keys";
    private static final String WRAPPED_KEY_PREF = "wrapped_master_v1";

    private static final String VAULT_ENTRY_DIR = "vault";
    private static final String VAULT_KEY_ENTRY = "vault/vault_key.portable";
    private static final String VAULT_DEVICE_KEY_ENTRY = "vault_key.device";
    private static final String VAULT_DATA_PREFIX = "vault/data/";
    private static final String VAULT_THUMBS_PREFIX = "vault/thumbs/";
    private static final String VAULT_DATABASES_PREFIX = "vault/databases/";
    private static final String VAULT_DATABASE_PREFIX = "velvet_vault_private.db";

    private static final String STAGE_DIR = "velvet_backup_stage";
    private static final String RESTORE_MARKER = "velvet_restore.ready";
    private static final long MAX_ARCHIVE_BYTES = 4L * 1024 * 1024 * 1024;
    private static final int MAX_ENTRIES = 200_000;
    private static final int BUFFER_SIZE = 64 * 1024;

    public interface Callback<T> {
        void onSuccess(T value);

        void onError(Exception error);
    }

    /** What was written to the archive. */
    public static final class Summary {
        public final int files;
        public final long bytes;
        public final long createdAt;
        public final int vaultItems;

        Summary(int files, long bytes, long createdAt, int vaultItems) {
            this.files = files;
            this.bytes = bytes;
            this.createdAt = createdAt;
            this.vaultItems = vaultItems;
        }
    }

    /** A validated archive that has been extracted into an app-private staging directory. */
    public static final class Preview {
        public final File stagingDir;
        public final long createdAt;
        public final int files;
        public final long bytes;
        public final int prefs;
        public final int databases;
        public final int media;
        public final int vaultItems;
        public final boolean requiresVaultPassphrase;

        Preview(File stagingDir, long createdAt, int files, long bytes,
                int prefs, int databases, int media, int vaultItems,
                boolean requiresVaultPassphrase) {
            this.stagingDir = stagingDir;
            this.createdAt = createdAt;
            this.files = files;
            this.bytes = bytes;
            this.prefs = prefs;
            this.databases = databases;
            this.media = media;
            this.vaultItems = vaultItems;
            this.requiresVaultPassphrase = requiresVaultPassphrase;
        }
    }

    private final Context appContext;
    private final AppContainer container;
    private final ExecutorService ioExecutor;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public AppBackupManager(Context context, AppContainer container) {
        this.appContext = context.getApplicationContext();
        this.container = container;
        this.ioExecutor = container.ioExecutor;
    }

    public static String suggestedFileName() {
        String stamp = new SimpleDateFormat("yyyyMMdd_HHmm", Locale.US).format(new Date());
        return "velvet_backup_" + stamp + ".zip";
    }

    public static String formatSize(long bytes) {
        if (bytes < 1024) return bytes + " B";
        double kb = bytes / 1024d;
        if (kb < 1024) return String.format(Locale.US, "%.1f KB", kb);
        double mb = kb / 1024d;
        if (mb < 1024) return String.format(Locale.US, "%.1f MB", mb);
        return String.format(Locale.US, "%.2f GB", mb / 1024d);
    }

    // ---------------------------------------------------------------- export

    public void exportToUri(Uri uri, char[] passphrase, Callback<Summary> callback) {
        ioExecutor.execute(() -> {
            try (OutputStream out = appContext.getContentResolver().openOutputStream(uri)) {
                if (out == null) throw new IOException("cannot open backup target");
                Summary summary = exportToStream(out, passphrase);
                mainHandler.post(() -> callback.onSuccess(summary));
            } catch (Exception e) {
                Log.e(TAG, "export failed", e);
                mainHandler.post(() -> callback.onError(e));
            } finally {
                if (passphrase != null) java.util.Arrays.fill(passphrase, '\0');
            }
        });
    }

    /** Writes the zip synchronously; the caller owns the stream. */
    public Summary exportToStream(OutputStream target, char[] passphrase) throws IOException {
        if (passphrase == null || passphrase.length < 6) {
            throw new IOException("backup passphrase must be at least 6 characters");
        }
        prepareForExport();
        com.velvet.couplesgame.core.vault.VaultRepository vault =
                container == null ? null : container.vaultRepository;
        if (vault != null && vault.hasLegacyKey()) {
            throw new IOException("vault key migration is incomplete; restart and try again");
        }
        long createdAt = System.currentTimeMillis();
        int[] files = {0};
        int[] vaultItems = {0};
        long[] bytes = {0};

        ZipOutputStream zip = new ZipOutputStream(
                new BufferedOutputStream(target, BUFFER_SIZE), StandardCharsets.UTF_8);
        zip.setLevel(Deflater.BEST_SPEED);
        try {
            writeManifest(zip, createdAt, true);
            File dataDir = appContext.getDataDir();
            addPreferences(zip, new File(dataDir, PREFS_DIR), files, bytes);
            addDatabases(zip, new File(dataDir, DATABASES_DIR), files, bytes);
            addFilesTree(zip, new File(dataDir, FILES_DIR), true, files, bytes);
            if (vault != null) {
                byte[] portable = com.velvet.couplesgame.core.vault.VaultKeyManager
                        .wrapForBackup(vault.vaultKey(), passphrase);
                addBytes(zip, VAULT_KEY_ENTRY, portable, files, bytes);
                vault.checkpointForBackup();
                addVaultDatabases(zip, new File(dataDir, DATABASES_DIR), files, bytes);
                addVaultMedia(zip, new File(new File(dataDir, FILES_DIR), VAULT_DIR),
                        files, bytes, vaultItems);
            }
            zip.finish();
        } finally {
            zip.close();
        }
        return new Summary(files[0], bytes[0], createdAt, vaultItems[0]);
    }

    private void prepareForExport() {
        // Flush queued apply() writes so the XML snapshot is current.
        File prefsDir = new File(appContext.getDataDir(), PREFS_DIR);
        File[] prefs = prefsDir.listFiles();
        if (prefs != null) {
            for (File file : prefs) {
                String name = file.getName();
                if (!name.endsWith(".xml")) continue;
                try {
                    SharedPreferences prefsInstance = appContext.getSharedPreferences(
                            name.substring(0, name.length() - 4), Context.MODE_PRIVATE);
                    prefsInstance.edit().commit();
                } catch (Exception ignored) {
                    // A single unreadable prefs file must not fail the whole backup.
                }
            }
        }
        if (container != null) {
            try {
                container.database.getOpenHelper().getWritableDatabase()
                        .execSQL("PRAGMA wal_checkpoint(FULL)");
            } catch (Exception ignored) {
                // Media and WAL files are copied together, so a skipped checkpoint is safe.
            }
            try {
                container.intimacyRepository.checkpointForBackup();
            } catch (Exception ignored) {
                // Same as above.
            }
        }
    }

    private void writeManifest(ZipOutputStream zip, long createdAt, boolean vaultIncluded)
            throws IOException {
        String manifest = "kind=" + KIND + "\n"
                + "format=" + FORMAT_VERSION + "\n"
                + "createdAt=" + createdAt + "\n"
                + "vault=" + (vaultIncluded ? "1" : "0") + "\n"
                + "appVersion=" + BuildConfig.VERSION_NAME + "\n";
        zip.putNextEntry(new ZipEntry(MANIFEST_ENTRY));
        zip.write(manifest.getBytes(StandardCharsets.UTF_8));
        zip.closeEntry();
    }

    private void addBytes(ZipOutputStream zip, String entryName, byte[] data,
                          int[] files, long[] bytes) throws IOException {
        zip.putNextEntry(new ZipEntry(entryName));
        zip.write(data);
        zip.closeEntry();
        bytes[0] += data.length;
        files[0]++;
    }

    private void addVaultDatabases(ZipOutputStream zip, File dir, int[] files, long[] bytes)
            throws IOException {
        File[] children = dir.listFiles();
        if (children == null) return;
        for (File file : children) {
            if (!file.isFile() || !file.getName().startsWith(VAULT_DATABASE_PREFIX)) continue;
            addFile(zip, file, VAULT_DATABASES_PREFIX + file.getName(), files, bytes);
        }
    }

    private void addVaultMedia(ZipOutputStream zip, File vaultDir, int[] files, long[] bytes,
                               int[] vaultItems) throws IOException {
        File data = new File(vaultDir, "data");
        File thumbs = new File(vaultDir, "thumbs");
        File[] dataFiles = data.listFiles();
        if (dataFiles != null) {
            for (File file : dataFiles) {
                if (!file.isFile()) continue;
                addFile(zip, file, VAULT_DATA_PREFIX + file.getName(), files, bytes);
                vaultItems[0]++;
            }
        }
        File[] thumbFiles = thumbs.listFiles();
        if (thumbFiles != null) {
            for (File file : thumbFiles) {
                if (!file.isFile()) continue;
                addFile(zip, file, VAULT_THUMBS_PREFIX + file.getName(), files, bytes);
            }
        }
    }

    private void addPreferences(ZipOutputStream zip, File dir, int[] files, long[] bytes)
            throws IOException {
        File[] children = dir.listFiles();
        if (children == null) return;
        for (File file : children) {
            if (!file.isFile()) continue;
            String name = file.getName();
            if (!name.endsWith(".xml") || isExcludedPref(name)) continue;
            addFile(zip, file, PREFS_DIR + "/" + name, files, bytes);
        }
    }

    private void addDatabases(ZipOutputStream zip, File dir, int[] files, long[] bytes)
            throws IOException {
        File[] children = dir.listFiles();
        if (children == null) return;
        for (File file : children) {
            if (!file.isFile()) continue;
            if (!isManagedDatabase(file.getName())) continue;
            addFile(zip, file, DATABASES_DIR + "/" + file.getName(), files, bytes);
        }
    }

    private void addFilesTree(ZipOutputStream zip, File dir, boolean root, int[] files, long[] bytes)
            throws IOException {
        File[] children = dir.listFiles();
        if (children == null) return;
        for (File child : children) {
            if (root && VAULT_DIR.equals(child.getName())) continue;
            if (child.isDirectory()) {
                addFilesTree(zip, child, false, files, bytes);
            } else if (child.isFile()) {
                String relative = child.getAbsolutePath()
                        .substring(new File(appContext.getDataDir(), FILES_DIR).getAbsolutePath().length() + 1)
                        .replace(File.separatorChar, '/');
                addFile(zip, child, FILES_DIR + "/" + relative, files, bytes);
            }
        }
    }

    private void addFile(ZipOutputStream zip, File file, String entryName,
                         int[] files, long[] bytes) throws IOException {
        zip.putNextEntry(new ZipEntry(entryName));
        try (InputStream in = new BufferedInputStream(new FileInputStream(file), BUFFER_SIZE)) {
            byte[] buffer = new byte[BUFFER_SIZE];
            int read;
            while ((read = in.read(buffer)) != -1) {
                zip.write(buffer, 0, read);
                bytes[0] += read;
            }
        }
        zip.closeEntry();
        files[0]++;
    }

    private static boolean isExcludedPref(String name) {
        return ENTITLEMENT_PREF.equals(name)
                || VAULT_PREF.equals(name)
                || VAULT_KEYS_PREF.equals(name);
    }

    // --------------------------------------------------------------- restore

    public void prepareRestore(Uri uri, Callback<Preview> callback) {
        ioExecutor.execute(() -> {
            try (InputStream in = appContext.getContentResolver().openInputStream(uri)) {
                if (in == null) throw new IOException("cannot open backup file");
                Preview preview = analyzeStream(in);
                mainHandler.post(() -> callback.onSuccess(preview));
            } catch (Exception e) {
                Log.e(TAG, "backup validation failed", e);
                mainHandler.post(() -> callback.onError(e));
            }
        });
    }

    /** Extracts and validates an archive synchronously; the caller owns the stream. */
    public Preview analyzeStream(InputStream source) throws IOException {
        File stage = new File(appContext.getNoBackupFilesDir(), STAGE_DIR);
        deleteRecursively(stage);
        if (!stage.mkdirs() && !stage.isDirectory()) {
            throw new IOException("cannot create restore staging directory");
        }

        int entries = 0;
        int prefs = 0;
        int databases = 0;
        int media = 0;
        int vaultItems = 0;
        long total = 0;
        byte[] buffer = new byte[BUFFER_SIZE];
        boolean hasVaultEntries = false;

        try (ZipInputStream zip = new ZipInputStream(
                new BufferedInputStream(source, BUFFER_SIZE), StandardCharsets.UTF_8)) {
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                String name = entry.getName();
                if (entry.isDirectory() || !isRestorableEntry(name)) {
                    zip.closeEntry();
                    continue;
                }
                if (++entries > MAX_ENTRIES) {
                    throw new IOException("archive has too many entries");
                }
                File target = resolveInside(stage, name);
                File parent = target.getParentFile();
                if (parent != null && !parent.isDirectory() && !parent.mkdirs()) {
                    throw new IOException("cannot create restore directory");
                }
                try (OutputStream out = new BufferedOutputStream(new FileOutputStream(target), BUFFER_SIZE)) {
                    int read;
                    while ((read = zip.read(buffer)) != -1) {
                        out.write(buffer, 0, read);
                        total += read;
                        if (total > MAX_ARCHIVE_BYTES) {
                            throw new IOException("archive is too large");
                        }
                    }
                }
                if (name.startsWith(PREFS_DIR + "/")) prefs++;
                else if (name.startsWith(DATABASES_DIR + "/")) databases++;
                else if (name.startsWith(FILES_DIR + "/")) media++;
                else if (name.startsWith(VAULT_DATA_PREFIX)) {
                    vaultItems++;
                    hasVaultEntries = true;
                } else if (name.startsWith(VAULT_THUMBS_PREFIX)
                        || name.startsWith(VAULT_DATABASES_PREFIX)) {
                    hasVaultEntries = true;
                }
            }
        } catch (IOException e) {
            deleteRecursively(stage);
            throw e;
        }

        try {
            File manifest = new File(stage, MANIFEST_ENTRY);
            if (!manifest.isFile()) throw new IOException("backup manifest missing");
            long createdAt = parseManifest(manifest);
            boolean requiresVaultPassphrase = new File(stage, VAULT_KEY_ENTRY).isFile();
            if (hasVaultEntries && !requiresVaultPassphrase) {
                throw new IOException("backup contains vault data without a vault key");
            }
            return new Preview(stage, createdAt, Math.max(0, entries - 1), total,
                    prefs, databases, media, vaultItems, requiresVaultPassphrase);
        } catch (IOException e) {
            deleteRecursively(stage);
            throw e;
        }
    }

    /** Unwraps the portable key and stages a copy wrapped for this device's Keystore. */
    public void unlockVault(Preview preview, char[] passphrase, Callback<Void> callback) {
        ioExecutor.execute(() -> {
            try {
                if (preview == null) throw new IOException("no backup selected");
                if (passphrase == null || passphrase.length < 6) {
                    throw new IOException("backup passphrase required");
                }
                File keyFile = new File(preview.stagingDir, VAULT_KEY_ENTRY);
                if (!keyFile.isFile()) throw new IOException("backup has no vault key");
                byte[] blob = readAll(keyFile);
                SecretKey master = com.velvet.couplesgame.core.vault.VaultKeyManager
                        .unwrapFromBackup(blob, passphrase);
                String deviceWrapped = com.velvet.couplesgame.core.vault.VaultKeyManager
                        .wrapForDeviceStorage(appContext, master);
                File target = new File(preview.stagingDir, VAULT_DEVICE_KEY_ENTRY);
                try (FileOutputStream out = new FileOutputStream(target)) {
                    out.write(deviceWrapped.getBytes(StandardCharsets.UTF_8));
                }
                mainHandler.post(() -> callback.onSuccess(null));
            } catch (Exception e) {
                Log.e(TAG, "vault key unlock failed", e);
                mainHandler.post(() -> callback.onError(e));
            } finally {
                if (passphrase != null) java.util.Arrays.fill(passphrase, '\0');
            }
        });
    }

    /** Marks the extracted data for restore; it is applied by the next app launch. */
    public void restore(Preview preview, Callback<Void> callback) {
        ioExecutor.execute(() -> {
            try {
                if (preview == null || !preview.stagingDir.isDirectory()) {
                    throw new IOException("restore staging is missing");
                }
                File manifest = new File(preview.stagingDir, MANIFEST_ENTRY);
                if (!manifest.isFile()) throw new IOException("backup manifest missing");
                parseManifest(manifest);
                if (new File(preview.stagingDir, VAULT_KEY_ENTRY).isFile()
                        && !new File(preview.stagingDir, VAULT_DEVICE_KEY_ENTRY).isFile()) {
                    throw new IOException("vault key has not been unlocked");
                }
                File marker = new File(appContext.getNoBackupFilesDir(), RESTORE_MARKER);
                try (FileOutputStream out = new FileOutputStream(marker)) {
                    out.write(Long.toString(System.currentTimeMillis())
                            .getBytes(StandardCharsets.UTF_8));
                }
                mainHandler.post(() -> callback.onSuccess(null));
            } catch (Exception e) {
                Log.e(TAG, "restore preparation failed", e);
                mainHandler.post(() -> callback.onError(e));
            }
        });
    }

    public void discard(Preview preview) {
        if (preview == null) return;
        ioExecutor.execute(() -> deleteRecursively(preview.stagingDir));
    }

    /**
     * Applies a pending restore. Called from {@code Application.onCreate()} before any
     * manager, database or preference file is opened.
     */
    public static void applyPendingRestore(Context context) {
        File noBackup = context.getNoBackupFilesDir();
        File stage = new File(noBackup, STAGE_DIR);
        File marker = new File(noBackup, RESTORE_MARKER);
        if (!marker.isFile() || !stage.isDirectory()) {
            if (marker.exists()) marker.delete();
            if (stage.exists()) deleteRecursively(stage);
            return;
        }
        try {
            File manifest = new File(stage, MANIFEST_ENTRY);
            if (!manifest.isFile()) throw new IOException("backup manifest missing");
            parseManifest(manifest);

            // Validate the staged vault key before touching any live file.
            File vaultStage = new File(stage, VAULT_ENTRY_DIR);
            String wrappedVaultKey = null;
            if (vaultStage.isDirectory()) {
                File deviceKey = new File(stage, VAULT_DEVICE_KEY_ENTRY);
                if (!deviceKey.isFile()) throw new IOException("vault key missing");
                wrappedVaultKey = new String(readAll(deviceKey), StandardCharsets.UTF_8).trim();
                if (wrappedVaultKey.isEmpty()) throw new IOException("vault key missing");
            }

            File dataDir = context.getDataDir();
            File targetPrefs = ensureDir(new File(dataDir, PREFS_DIR));
            File targetDatabases = ensureDir(new File(dataDir, DATABASES_DIR));
            File targetFiles = ensureDir(new File(dataDir, FILES_DIR));

            File[] existingPrefs = targetPrefs.listFiles();
            if (existingPrefs != null) {
                for (File file : existingPrefs) {
                    String name = file.getName();
                    if (name.endsWith(".xml") && !isExcludedPref(name)) deleteRecursively(file);
                }
            }
            moveChildren(new File(stage, PREFS_DIR), targetPrefs);

            File[] existingDatabases = targetDatabases.listFiles();
            if (existingDatabases != null) {
                for (File file : existingDatabases) {
                    if (isManagedDatabase(file.getName())) deleteRecursively(file);
                }
            }
            moveChildren(new File(stage, DATABASES_DIR), targetDatabases);

            File[] existingFiles = targetFiles.listFiles();
            if (existingFiles != null) {
                for (File file : existingFiles) {
                    if (!VAULT_DIR.equals(file.getName())) deleteRecursively(file);
                }
            }
            moveChildren(new File(stage, FILES_DIR), targetFiles);

            if (vaultStage.isDirectory()) {
                context.getSharedPreferences(VAULT_KEYS_PREF_NAME, Context.MODE_PRIVATE)
                        .edit()
                        .putString(WRAPPED_KEY_PREF, wrappedVaultKey)
                        .commit();

                File vaultFiles = new File(targetFiles, VAULT_DIR);
                deleteRecursively(new File(vaultFiles, "data"));
                deleteRecursively(new File(vaultFiles, "thumbs"));
                deleteRecursively(new File(vaultFiles, "tmp"));
                File vaultData = ensureDir(new File(vaultFiles, "data"));
                File vaultThumbs = ensureDir(new File(vaultFiles, "thumbs"));
                File[] vaultDatabases = targetDatabases.listFiles();
                if (vaultDatabases != null) {
                    for (File file : vaultDatabases) {
                        if (file.getName().startsWith(VAULT_DATABASE_PREFIX)) {
                            deleteRecursively(file);
                        }
                    }
                }
                moveChildren(new File(vaultStage, "data"), vaultData);
                moveChildren(new File(vaultStage, "thumbs"), vaultThumbs);
                moveChildren(new File(vaultStage, "databases"), targetDatabases);
            }

            Log.i(TAG, "pending backup restore applied");
        } catch (Exception e) {
            Log.e(TAG, "pending backup restore failed", e);
        } finally {
            deleteRecursively(stage);
            marker.delete();
        }
    }

    private static long parseManifest(File manifest) throws IOException {
        if (manifest.length() > 64 * 1024) throw new IOException("invalid backup manifest");
        Map<String, String> values = new TreeMap<>();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                new FileInputStream(manifest), StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                int split = line.indexOf('=');
                if (split > 0) {
                    values.put(line.substring(0, split).trim(), line.substring(split + 1).trim());
                }
            }
        }
        if (!KIND.equals(values.get("kind"))) throw new IOException("not a velvet backup");
        int format;
        try {
            format = Integer.parseInt(values.getOrDefault("format", "0"));
        } catch (NumberFormatException e) {
            throw new IOException("invalid backup format", e);
        }
        if (format <= 0 || format > FORMAT_VERSION) {
            throw new IOException("unsupported backup format: " + format);
        }
        long createdAt;
        try {
            createdAt = Long.parseLong(values.getOrDefault("createdAt", "0"));
        } catch (NumberFormatException e) {
            createdAt = 0;
        }
        if (createdAt <= 0) {
            createdAt = manifest.lastModified();
        }
        return createdAt;
    }

    private static boolean isRestorableEntry(String name) {
        return MANIFEST_ENTRY.equals(name)
                || name.startsWith(PREFS_DIR + "/")
                || name.startsWith(DATABASES_DIR + "/")
                || name.startsWith(FILES_DIR + "/")
                || VAULT_KEY_ENTRY.equals(name)
                || name.startsWith(VAULT_DATA_PREFIX)
                || name.startsWith(VAULT_THUMBS_PREFIX)
                || name.startsWith(VAULT_DATABASES_PREFIX);
    }

    private static boolean isManagedDatabase(String name) {
        return name.startsWith("velvet_couples_offline.db")
                || name.startsWith("velvet_intimacy_private.db");
    }

    private static File resolveInside(File root, String entryName) throws IOException {
        File target = new File(root, entryName);
        String rootPath = root.getCanonicalPath() + File.separator;
        if (!target.getCanonicalPath().startsWith(rootPath)) {
            throw new IOException("invalid archive entry: " + entryName);
        }
        return target;
    }

    private static File ensureDir(File dir) throws IOException {
        if (!dir.isDirectory() && !dir.mkdirs()) {
            throw new IOException("cannot create " + dir.getName());
        }
        return dir;
    }

    private static byte[] readAll(File file) throws IOException {
        if (file.length() > 8L * 1024 * 1024) throw new IOException("file too large");
        try (InputStream in = new BufferedInputStream(new FileInputStream(file))) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buffer = new byte[BUFFER_SIZE];
            int read;
            while ((read = in.read(buffer)) != -1) {
                out.write(buffer, 0, read);
            }
            return out.toByteArray();
        }
    }

    private static void moveChildren(File sourceDir, File targetDir) throws IOException {
        File[] children = sourceDir.listFiles();
        if (children == null) return;
        for (File child : children) {
            File target = new File(targetDir, child.getName());
            deleteRecursively(target);
            if (!child.renameTo(target)) {
                copyRecursively(child, target);
                deleteRecursively(child);
            }
        }
    }

    private static void copyRecursively(File source, File target) throws IOException {
        if (source.isDirectory()) {
            ensureDir(target);
            File[] children = source.listFiles();
            if (children == null) return;
            for (File child : children) {
                copyRecursively(child, new File(target, child.getName()));
            }
            return;
        }
        File parent = target.getParentFile();
        if (parent != null) ensureDir(parent);
        try (InputStream in = new BufferedInputStream(new FileInputStream(source), BUFFER_SIZE);
             OutputStream out = new BufferedOutputStream(new FileOutputStream(target), BUFFER_SIZE)) {
            byte[] buffer = new byte[BUFFER_SIZE];
            int read;
            while ((read = in.read(buffer)) != -1) {
                out.write(buffer, 0, read);
            }
        }
    }

    private static void deleteRecursively(File file) {
        if (file == null || !file.exists()) return;
        if (file.isDirectory()) {
            File[] children = file.listFiles();
            if (children != null) {
                for (File child : children) deleteRecursively(child);
            }
        }
        if (!file.delete()) file.deleteOnExit();
    }
}
