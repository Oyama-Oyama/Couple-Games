package com.velvet.couplesgame.core.vault;

import android.content.ContentResolver;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import androidx.media3.common.Effect;
import androidx.media3.common.MediaItem;
import androidx.media3.common.MimeTypes;
import androidx.media3.effect.Presentation;
import androidx.media3.transformer.Composition;
import androidx.media3.transformer.DefaultEncoderFactory;
import androidx.media3.transformer.EditedMediaItem;
import androidx.media3.transformer.Effects;
import androidx.media3.transformer.ExportException;
import androidx.media3.transformer.ExportResult;
import androidx.media3.transformer.Transformer;
import androidx.media3.transformer.VideoEncoderSettings;
import java.io.BufferedOutputStream;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.Executor;
import java.util.function.Supplier;
import javax.crypto.SecretKey;

/**
 * Turns a picked photo/video into an encrypted vault entry.
 *
 * <p>By default the source bytes are encrypted verbatim, so exporting restores the original
 * file and quality. The optional compress mode re-encodes photos to a 1600 px JPEG and
 * large videos to 720p H.264. Thumbnails are always small JPEGs encrypted separately; they
 * never replace the stored original.</p>
 */
public final class VaultMediaProcessor {

    public interface Callback {
        void onResult(Processed result);
    }

    public static final class Processed {
        public final String type;
        public final String path;
        public final String thumbPath;
        public final String title;
        public final String mime;
        public final int width;
        public final int height;
        public final long durationMs;
        public final long sizeBytes;

        Processed(String type, String path, String thumbPath, String title, String mime,
                  int width, int height, long durationMs, long sizeBytes) {
            this.type = type;
            this.path = path;
            this.thumbPath = thumbPath;
            this.title = title;
            this.mime = mime;
            this.width = width;
            this.height = height;
            this.durationMs = durationMs;
            this.sizeBytes = sizeBytes;
        }
    }

    private static final int MAX_IMAGE_EDGE_PX = 1600;
    private static final int JPEG_QUALITY = 85;
    private static final int THUMB_EDGE_PX = 480;
    private static final int THUMB_QUALITY = 80;
    private static final int VIDEO_MAX_HEIGHT = 720;
    private static final long COMPRESS_VIDEO_ABOVE_BYTES = 40L * 1024L * 1024L;
    private static final long HARD_VIDEO_LIMIT_BYTES = 300L * 1024L * 1024L;
    private static final int MAX_VIDEO_BITRATE = 2_500_000;
    private static final int MIN_VIDEO_BITRATE = 400_000;
    private static final long TRANSCODE_TIMEOUT_MS = 300_000L;

    private final Context appContext;
    private final Executor ioExecutor;
    private final Supplier<SecretKey> keySupplier;
    private final File dataDir;
    private final File thumbDir;
    private final File tempDir;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public VaultMediaProcessor(Context context, Executor ioExecutor, Supplier<SecretKey> keySupplier,
                               File dataDir, File thumbDir, File tempDir) {
        this.appContext = context.getApplicationContext();
        this.ioExecutor = ioExecutor;
        this.keySupplier = keySupplier;
        this.dataDir = dataDir;
        this.thumbDir = thumbDir;
        this.tempDir = tempDir;
        ensureDirs();
    }

    /** {@code compress=false} stores the untouched source bytes. */
    public void processUri(Uri uri, String title, boolean compress, Callback callback) {
        ioExecutor.execute(() -> {
            String mime = resolveMime(uri, title);
            if (isVideo(mime)) {
                processVideoUri(uri, title, mime, compress, callback);
            } else if (compress) {
                post(compressImageUri(uri, title), callback);
            } else {
                post(preserveImageUri(uri, title, mime), callback);
            }
        });
    }

    /** Camera captures land in an app-private temp file first, then get encrypted verbatim. */
    public void processTempFile(File file, boolean video, String title, Callback callback) {
        ioExecutor.execute(() -> {
            if (video) {
                processVideoFile(file, title, "video/mp4", callback);
            } else {
                post(preserveImageFile(file, title), callback);
            }
        });
    }

    private void post(Processed processed, Callback callback) {
        mainHandler.post(() -> callback.onResult(processed));
    }

    private String resolveMime(Uri uri, String title) {
        String mime = null;
        try {
            mime = appContext.getContentResolver().getType(uri);
        } catch (Exception ignored) {
        }
        if (mime != null && !mime.isEmpty()) return mime;
        String lower = title == null ? "" : title.toLowerCase(Locale.US);
        if (lower.matches(".*\\.(mp4|mov|m4v|3gp|webm|mkv|avi)$")) return "video/mp4";
        if (lower.endsWith(".png")) return "image/png";
        if (lower.endsWith(".webp")) return "image/webp";
        if (lower.endsWith(".gif")) return "image/gif";
        if (lower.endsWith(".heic") || lower.endsWith(".heif")) return "image/heic";
        return "image/jpeg";
    }

    private static boolean isVideo(String mime) {
        return mime != null && mime.toLowerCase(Locale.US).startsWith("video/");
    }

    // ------------------------------------------------------------------ images (original)

    private Processed preserveImageUri(Uri uri, String title, String mime) {
        ContentResolver resolver = appContext.getContentResolver();
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        try (InputStream in = resolver.openInputStream(uri)) {
            BitmapFactory.decodeStream(in, null, bounds);
        } catch (Exception e) {
            return null;
        }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        Bitmap sample;
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize(bounds.outWidth, bounds.outHeight, THUMB_EDGE_PX * 2);
        try (InputStream in = resolver.openInputStream(uri)) {
            sample = BitmapFactory.decodeStream(in, null, options);
        } catch (Exception e) {
            return null;
        }
        if (sample == null) return null;
        sample = rotate(sample, readOrientation(uri));
        int width = sample.getWidth();
        int height = sample.getHeight();
        String thumbPath = writeEncryptedThumb(scaleDown(sample, THUMB_EDGE_PX));
        sample.recycle();

        long size = contentSize(uri);
        File output = newDataFile();
        long plainSize;
        if (size > 0) {
            plainSize = size;
            try (InputStream in = resolver.openInputStream(uri);
                 OutputStream out = new BufferedOutputStream(new FileOutputStream(output))) {
                if (in == null) throw new IOException("no stream");
                VaultCrypto.encrypt(in, size, out, keySupplier.get());
            } catch (Exception e) {
                deleteQuietly(output);
                deleteQuietly(new File(thumbPath));
                return null;
            }
        } else {
            File temp = new File(tempDir, "import_" + UUID.randomUUID() + ".bin");
            try (InputStream in = resolver.openInputStream(uri);
                 OutputStream out = new BufferedOutputStream(new FileOutputStream(temp))) {
                if (in == null) throw new IOException("no stream");
                copy(in, out);
            } catch (Exception e) {
                shred(temp);
                deleteQuietly(output);
                deleteQuietly(new File(thumbPath));
                return null;
            }
            plainSize = temp.length();
            if (!encryptFile(temp, output)) {
                shred(temp);
                deleteQuietly(new File(thumbPath));
                return null;
            }
            shred(temp);
        }
        return new Processed(VaultItem.TYPE_IMAGE, output.getAbsolutePath(), thumbPath,
                title, mime, width, height, 0, plainSize);
    }

    private Processed preserveImageFile(File plain, String title) {
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(plain.getAbsolutePath(), bounds);
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize(bounds.outWidth, bounds.outHeight, THUMB_EDGE_PX * 2);
        Bitmap sample = BitmapFactory.decodeFile(plain.getAbsolutePath(), options);
        if (sample == null) return null;
        sample = rotate(sample, readOrientation(plain));
        int width = sample.getWidth();
        int height = sample.getHeight();
        String thumbPath = writeEncryptedThumb(scaleDown(sample, THUMB_EDGE_PX));
        sample.recycle();

        File output = newDataFile();
        if (!encryptFile(plain, output)) {
            deleteQuietly(new File(thumbPath));
            return null;
        }
        return new Processed(VaultItem.TYPE_IMAGE, output.getAbsolutePath(), thumbPath,
                title, "image/jpeg", width, height, 0, plain.length());
    }

    // ------------------------------------------------------------------ images (compressed)

    private Processed compressImageUri(Uri uri, String title) {
        ContentResolver resolver = appContext.getContentResolver();
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        try (InputStream in = resolver.openInputStream(uri)) {
            BitmapFactory.decodeStream(in, null, bounds);
        } catch (Exception e) {
            return null;
        }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize(bounds.outWidth, bounds.outHeight, MAX_IMAGE_EDGE_PX);
        Bitmap bitmap;
        try (InputStream in = resolver.openInputStream(uri)) {
            bitmap = BitmapFactory.decodeStream(in, null, options);
        } catch (Exception e) {
            return null;
        }
        if (bitmap == null) return null;
        bitmap = rotate(bitmap, readOrientation(uri));
        return encodeBitmap(bitmap, title);
    }

    private Processed encodeBitmap(Bitmap bitmap, String title) {
        Bitmap scaled = scaleDown(bitmap, MAX_IMAGE_EDGE_PX);
        Bitmap thumb = scaleDown(scaled, THUMB_EDGE_PX);
        int width = scaled.getWidth();
        int height = scaled.getHeight();

        ByteArrayOutputStream imageBytes = new ByteArrayOutputStream();
        boolean compressed = scaled.compress(Bitmap.CompressFormat.JPEG, JPEG_QUALITY, imageBytes);
        String thumbPath = writeEncryptedThumb(thumb);

        if (thumb != scaled) thumb.recycle();
        if (scaled != bitmap) bitmap.recycle();
        scaled.recycle();

        if (!compressed) return null;
        byte[] bytes = imageBytes.toByteArray();
        File output = newDataFile();
        if (!writeEncrypted(bytes, output)) {
            deleteQuietly(new File(thumbPath));
            return null;
        }
        return new Processed(VaultItem.TYPE_IMAGE, output.getAbsolutePath(), thumbPath,
                title, "image/jpeg", width, height, 0, bytes.length);
    }

    private int readOrientation(Uri uri) {
        try (InputStream in = appContext.getContentResolver().openInputStream(uri)) {
            if (in != null) {
                return new ExifInterface(in).getAttributeInt(
                        ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
            }
        } catch (Exception ignored) {
        }
        return ExifInterface.ORIENTATION_NORMAL;
    }

    private static int readOrientation(File file) {
        try {
            return new ExifInterface(file.getAbsolutePath()).getAttributeInt(
                    ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
        } catch (Exception e) {
            return ExifInterface.ORIENTATION_NORMAL;
        }
    }

    private static Bitmap rotate(Bitmap bitmap, int orientation) {
        Matrix matrix = new Matrix();
        switch (orientation) {
            case ExifInterface.ORIENTATION_ROTATE_90:
                matrix.postRotate(90);
                break;
            case ExifInterface.ORIENTATION_ROTATE_180:
                matrix.postRotate(180);
                break;
            case ExifInterface.ORIENTATION_ROTATE_270:
                matrix.postRotate(270);
                break;
            case ExifInterface.ORIENTATION_FLIP_HORIZONTAL:
                matrix.postScale(-1f, 1f);
                break;
            case ExifInterface.ORIENTATION_FLIP_VERTICAL:
                matrix.postScale(1f, -1f);
                break;
            default:
                return bitmap;
        }
        try {
            Bitmap rotated = Bitmap.createBitmap(bitmap, 0, 0,
                    bitmap.getWidth(), bitmap.getHeight(), matrix, true);
            if (rotated != bitmap) bitmap.recycle();
            return rotated;
        } catch (OutOfMemoryError e) {
            return bitmap;
        }
    }

    private static Bitmap scaleDown(Bitmap bitmap, int maxEdge) {
        int width = bitmap.getWidth();
        int height = bitmap.getHeight();
        int longest = Math.max(width, height);
        if (longest <= maxEdge) return bitmap;
        float scale = maxEdge / (float) longest;
        return Bitmap.createScaledBitmap(bitmap,
                Math.max(1, Math.round(width * scale)),
                Math.max(1, Math.round(height * scale)), true);
    }

    private static int sampleSize(int width, int height, int maxEdge) {
        int sample = 1;
        while (Math.max(width / (sample * 2), height / (sample * 2)) >= maxEdge) {
            sample *= 2;
        }
        return sample;
    }

    // ------------------------------------------------------------------ videos

    private void processVideoUri(Uri uri, String title, String mime, boolean compress,
                                 Callback callback) {
        long size = contentSize(uri);
        long duration = 0;
        int width = 0;
        int height = 0;
        Bitmap frame = null;
        MediaMetadataRetriever retriever = new MediaMetadataRetriever();
        try {
            retriever.setDataSource(appContext, uri);
            duration = parseLong(retriever.extractMetadata(
                    MediaMetadataRetriever.METADATA_KEY_DURATION));
            width = parseInt(retriever.extractMetadata(
                    MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));
            height = parseInt(retriever.extractMetadata(
                    MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
            frame = retriever.getFrameAtTime(0,
                    MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
        } catch (Exception ignored) {
        } finally {
            try {
                retriever.release();
            } catch (Exception ignored) {
            }
        }

        if (compress && (size <= 0 || size > COMPRESS_VIDEO_ABOVE_BYTES)) {
            if (size > HARD_VIDEO_LIMIT_BYTES) {
                if (frame != null) frame.recycle();
                post(null, callback);
            } else {
                startTransform(uri, title, frame, duration, width, height, callback);
            }
            return;
        }

        if (size <= 0) {
            if (frame != null) frame.recycle();
            File temp = new File(tempDir, "import_" + UUID.randomUUID() + ".mp4");
            try (InputStream in = appContext.getContentResolver().openInputStream(uri);
                 OutputStream out = new BufferedOutputStream(new FileOutputStream(temp))) {
                if (in == null) throw new IOException("no stream");
                copy(in, out);
            } catch (Exception e) {
                shred(temp);
                post(null, callback);
                return;
            }
            Processed processed = encryptVideoFile(temp, title, mime, null,
                    width, height, duration);
            shred(temp);
            post(processed, callback);
            return;
        }

        File output = newDataFile();
        try (InputStream in = appContext.getContentResolver().openInputStream(uri);
             OutputStream out = new BufferedOutputStream(new FileOutputStream(output))) {
            if (in == null) throw new IOException("no stream");
            VaultCrypto.encrypt(in, size, out, keySupplier.get());
        } catch (Exception e) {
            deleteQuietly(output);
            if (frame != null) frame.recycle();
            post(null, callback);
            return;
        }
        String thumbPath = writeEncryptedThumb(frame);
        if (frame != null) frame.recycle();
        post(new Processed(VaultItem.TYPE_VIDEO, output.getAbsolutePath(), thumbPath, title,
                mime, width, height, duration, size), callback);
    }

    private void processVideoFile(File plain, String title, String mime, Callback callback) {
        long size = plain.length();
        if (size <= 0) {
            post(null, callback);
            return;
        }
        Processed processed = encryptVideoFile(plain, title, mime, null, 0, 0, 0);
        post(processed, callback);
    }

    private void startTransform(Uri source, String title, Bitmap frame, long duration,
                                int sourceWidth, int sourceHeight, Callback callback) {
        if (frame != null) frame.recycle();
        mainHandler.post(() -> {
            File output = new File(tempDir, "transcode_" + UUID.randomUUID() + ".mp4");
            EditedMediaItem.Builder itemBuilder = new EditedMediaItem.Builder(
                    new MediaItem.Builder().setUri(source).build());
            if (sourceHeight > VIDEO_MAX_HEIGHT) {
                List<Effect> effects = new ArrayList<>();
                effects.add(Presentation.createForHeight(VIDEO_MAX_HEIGHT));
                itemBuilder.setEffects(new Effects(Collections.emptyList(), effects));
            }

            DefaultEncoderFactory encoderFactory = new DefaultEncoderFactory.Builder(appContext)
                    .setRequestedVideoEncoderSettings(new VideoEncoderSettings.Builder()
                            .setBitrate(targetBitrate(duration))
                            .build())
                    .build();

            final boolean[] finished = new boolean[]{false};
            Transformer transformer = new Transformer.Builder(appContext)
                    .setVideoMimeType(MimeTypes.VIDEO_H264)
                    .setEncoderFactory(encoderFactory)
                    .addListener(new Transformer.Listener() {
                        @Override
                        public void onCompleted(Composition composition, ExportResult result) {
                            if (finished[0]) return;
                            finished[0] = true;
                            ioExecutor.execute(() -> {
                                Processed processed = encryptVideoFile(output, title,
                                        "video/mp4", null, 0, 0, duration);
                                shred(output);
                                post(processed, callback);
                            });
                        }

                        @Override
                        public void onError(Composition composition, ExportResult result,
                                            ExportException exception) {
                            if (finished[0]) return;
                            finished[0] = true;
                            shred(output);
                            fallbackCopy(source, title, callback);
                        }
                    })
                    .build();

            mainHandler.postDelayed(() -> {
                if (finished[0]) return;
                finished[0] = true;
                try {
                    transformer.cancel();
                } catch (Exception ignored) {
                }
                shred(output);
                fallbackCopy(source, title, callback);
            }, TRANSCODE_TIMEOUT_MS);

            try {
                transformer.start(itemBuilder.build(), output.getAbsolutePath());
            } catch (Exception e) {
                if (!finished[0]) {
                    finished[0] = true;
                    shred(output);
                    fallbackCopy(source, title, callback);
                }
            }
        });
    }

    private void fallbackCopy(Uri source, String title, Callback callback) {
        ioExecutor.execute(() -> {
            long size = contentSize(source);
            if (size <= 0 || size > HARD_VIDEO_LIMIT_BYTES) {
                post(null, callback);
                return;
            }
            long duration = 0;
            int width = 0;
            int height = 0;
            MediaMetadataRetriever retriever = new MediaMetadataRetriever();
            try {
                retriever.setDataSource(appContext, source);
                duration = parseLong(retriever.extractMetadata(
                        MediaMetadataRetriever.METADATA_KEY_DURATION));
                width = parseInt(retriever.extractMetadata(
                        MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));
                height = parseInt(retriever.extractMetadata(
                        MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
            } catch (Exception ignored) {
            } finally {
                try {
                    retriever.release();
                } catch (Exception ignored) {
                }
            }
            File output = newDataFile();
            try (InputStream in = appContext.getContentResolver().openInputStream(source);
                 OutputStream out = new BufferedOutputStream(new FileOutputStream(output))) {
                if (in == null) throw new IOException("no stream");
                VaultCrypto.encrypt(in, size, out, keySupplier.get());
            } catch (Exception e) {
                deleteQuietly(output);
                post(null, callback);
                return;
            }
            post(new Processed(VaultItem.TYPE_VIDEO, output.getAbsolutePath(), "",
                    title, "video/mp4", width, height, duration, size), callback);
        });
    }

    private Processed encryptVideoFile(File plain, String title, String mime, Bitmap frame,
                                       int width, int height, long duration) {
        long size = plain.length();
        if (size <= 0) return null;
        File output = newDataFile();
        if (!encryptFile(plain, output)) return null;

        if (frame == null) {
            MediaMetadataRetriever retriever = new MediaMetadataRetriever();
            try {
                retriever.setDataSource(plain.getAbsolutePath());
                frame = retriever.getFrameAtTime(0, MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
                if (width <= 0) {
                    width = parseInt(retriever.extractMetadata(
                            MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));
                }
                if (height <= 0) {
                    height = parseInt(retriever.extractMetadata(
                            MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
                }
                if (duration <= 0) {
                    duration = parseLong(retriever.extractMetadata(
                            MediaMetadataRetriever.METADATA_KEY_DURATION));
                }
            } catch (Exception ignored) {
            } finally {
                try {
                    retriever.release();
                } catch (Exception ignored) {
                }
            }
        }
        String thumbPath = writeEncryptedThumb(frame);
        if (frame != null) frame.recycle();
        return new Processed(VaultItem.TYPE_VIDEO, output.getAbsolutePath(), thumbPath, title,
                mime, width, height, duration, size);
    }

    private static int targetBitrate(long durationMs) {
        long seconds = Math.max(1L, (durationMs + 999L) / 1000L);
        long budgetBits = (long) (COMPRESS_VIDEO_ABOVE_BYTES * 8 * 0.8);
        int computed = (int) (budgetBits / seconds);
        return Math.max(MIN_VIDEO_BITRATE, Math.min(MAX_VIDEO_BITRATE, computed));
    }

    // ------------------------------------------------------------------ files

    private String writeEncryptedThumb(Bitmap frame) {
        if (frame == null) return "";
        Bitmap thumb = scaleDown(frame, THUMB_EDGE_PX);
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        boolean ok = thumb.compress(Bitmap.CompressFormat.JPEG, THUMB_QUALITY, bytes);
        if (thumb != frame) thumb.recycle();
        if (!ok) return "";
        File output = new File(thumbDir, "vault_" + UUID.randomUUID() + ".tmb");
        if (!writeEncrypted(bytes.toByteArray(), output)) return "";
        return output.getAbsolutePath();
    }

    private boolean encryptFile(File plain, File output) {
        long size = plain.length();
        if (size <= 0) return false;
        try (InputStream in = new FileInputStream(plain);
             OutputStream out = new BufferedOutputStream(new FileOutputStream(output))) {
            VaultCrypto.encrypt(in, size, out, keySupplier.get());
            return true;
        } catch (Exception e) {
            deleteQuietly(output);
            return false;
        }
    }

    private boolean writeEncrypted(byte[] plain, File output) {
        try (OutputStream out = new BufferedOutputStream(new FileOutputStream(output))) {
            VaultCrypto.encrypt(new ByteArrayInputStream(plain), plain.length, out,
                    keySupplier.get());
            return true;
        } catch (Exception e) {
            android.util.Log.e("VaultMediaProcessor", "encrypt failed for " + output, e);
            deleteQuietly(output);
            return false;
        }
    }

    private static void copy(InputStream in, OutputStream out) throws IOException {
        byte[] buffer = new byte[64 * 1024];
        int read;
        while ((read = in.read(buffer)) != -1) {
            out.write(buffer, 0, read);
        }
    }

    private File newDataFile() {
        ensureDirs();
        return new File(dataDir, "vault_" + UUID.randomUUID() + ".dat");
    }

    private long contentSize(Uri uri) {
        ContentResolver resolver = appContext.getContentResolver();
        long size = -1;
        try (android.database.Cursor cursor = resolver.query(uri,
                new String[]{OpenableColumns.SIZE}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int index = cursor.getColumnIndex(OpenableColumns.SIZE);
                if (index >= 0 && !cursor.isNull(index)) size = cursor.getLong(index);
            }
        } catch (Exception ignored) {
        }
        if (size > 0) return size;
        try (android.content.res.AssetFileDescriptor descriptor =
                     resolver.openAssetFileDescriptor(uri, "r")) {
            if (descriptor != null) size = descriptor.getLength();
        } catch (Exception ignored) {
        }
        return size;
    }

    private void ensureDirs() {
        if (!dataDir.exists()) dataDir.mkdirs();
        if (!thumbDir.exists()) thumbDir.mkdirs();
        if (!tempDir.exists()) tempDir.mkdirs();
    }

    private static void deleteQuietly(File file) {
        if (file != null && file.exists()) {
            //noinspection ResultOfMethodCallIgnored
            file.delete();
        }
    }

    /** Best-effort overwrite before deleting a temporary plaintext file. */
    public static void shred(File file) {
        if (file == null || !file.exists()) return;
        try (RandomAccessFile raf = new RandomAccessFile(file, "rw")) {
            byte[] zeros = new byte[8192];
            long length = raf.length();
            long written = 0;
            while (written < length) {
                int chunk = (int) Math.min(zeros.length, length - written);
                raf.write(zeros, 0, chunk);
                written += chunk;
            }
        } catch (Exception ignored) {
        }
        //noinspection ResultOfMethodCallIgnored
        file.delete();
    }

    private static int parseInt(String value) {
        try {
            return Integer.parseInt(value);
        } catch (Exception e) {
            return 0;
        }
    }

    private static long parseLong(String value) {
        try {
            return Long.parseLong(value);
        } catch (Exception e) {
            return 0;
        }
    }
}
