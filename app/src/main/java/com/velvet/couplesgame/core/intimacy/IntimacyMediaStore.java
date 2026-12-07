package com.velvet.couplesgame.core.intimacy;

import android.content.ContentResolver;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.media.MediaMetadataRetriever;
import android.media.ThumbnailUtils;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.util.Size;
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
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Executor;

/**
 * Imports photos and videos into the app's private storage and shrinks them before saving.
 * Images are down-sampled and re-encoded; videos are trimmed to five minutes, scaled to
 * 720p and encoded with a duration-based bitrate budget (about 25 MB per clip, mirroring
 * the WeChat Moments reference). If the platform cannot transcode a clip, the original is
 * copied only when it already fits those limits, so an outsized video is rejected instead
 * of being stored. Everything happens locally and no library uploads anything.
 */
public final class IntimacyMediaStore {
    public interface ImportCallback {
        void onImported(List<AffinityMedia> media, int failedCount);
    }

    private interface VideoCallback {
        void onResult(AffinityMedia media);
    }

    private static final int MAX_IMAGE_EDGE_PX = 1600;
    private static final int JPEG_QUALITY = 85;
    private static final int VIDEO_MAX_HEIGHT = 720;
    /** WeChat Moments reference: one clip up to 5 minutes and roughly 25 MB. */
    private static final long MAX_VIDEO_DURATION_MS = 5 * 60 * 1000L;
    private static final long MAX_VIDEO_BYTES = 25L * 1024L * 1024L;
    private static final int MAX_VIDEO_BITRATE = 3_000_000;
    private static final int MIN_VIDEO_BITRATE = 300_000;
    private static final long TRANSCODE_TIMEOUT_MS = 240_000L;

    private final Context appContext;
    private final Executor ioExecutor;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public IntimacyMediaStore(Context context, Executor ioExecutor) {
        this.appContext = context.getApplicationContext();
        this.ioExecutor = ioExecutor;
    }

    /** Must be called on the main thread because Media3's transformer needs a Looper. */
    public void importMedia(List<Uri> uris, ImportCallback callback) {
        List<Uri> queue = uris == null ? Collections.emptyList() : new ArrayList<>(uris);
        List<AffinityMedia> imported = new ArrayList<>();
        int[] failed = new int[]{0};
        processNext(queue, 0, imported, failed, callback);
    }

    private void processNext(List<Uri> queue, int index, List<AffinityMedia> imported,
                             int[] failed, ImportCallback callback) {
        if (index >= queue.size()) {
            callback.onImported(imported, failed[0]);
            return;
        }
        Uri uri = queue.get(index);
        String mime = appContext.getContentResolver().getType(uri);
        boolean isVideo = mime != null && mime.startsWith("video/");
        if (isVideo) {
            transcodeVideo(uri, media -> {
                if (media == null) {
                    failed[0]++;
                } else {
                    imported.add(media);
                }
                processNext(queue, index + 1, imported, failed, callback);
            });
        } else {
            ioExecutor.execute(() -> {
                AffinityMedia media = compressImage(uri);
                mainHandler.post(() -> {
                    if (media == null) {
                        failed[0]++;
                    } else {
                        imported.add(media);
                    }
                    processNext(queue, index + 1, imported, failed, callback);
                });
            });
        }
    }

    private AffinityMedia compressImage(Uri uri) {
        ContentResolver resolver = appContext.getContentResolver();
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        try (InputStream in = resolver.openInputStream(uri)) {
            BitmapFactory.decodeStream(in, null, bounds);
        } catch (Exception e) {
            return null;
        }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        int sampleSize = 1;
        while (Math.max(bounds.outWidth / (sampleSize * 2), bounds.outHeight / (sampleSize * 2))
                >= MAX_IMAGE_EDGE_PX) {
            sampleSize *= 2;
        }

        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize;
        Bitmap bitmap;
        try (InputStream in = resolver.openInputStream(uri)) {
            bitmap = BitmapFactory.decodeStream(in, null, options);
        } catch (Exception e) {
            return null;
        }
        if (bitmap == null) return null;

        bitmap = applyExifRotation(uri, bitmap);
        bitmap = scaleDown(bitmap, MAX_IMAGE_EDGE_PX);

        File output = new File(mediaDir(), "img_" + UUID.randomUUID() + ".jpg");
        boolean saved;
        try (OutputStream out = new FileOutputStream(output)) {
            saved = bitmap.compress(Bitmap.CompressFormat.JPEG, JPEG_QUALITY, out);
        } catch (Exception e) {
            saved = false;
        }
        int width = bitmap.getWidth();
        int height = bitmap.getHeight();
        bitmap.recycle();
        if (!saved) {
            output.delete();
            return null;
        }
        return new AffinityMedia(0, 0, AffinityMedia.TYPE_IMAGE, output.getAbsolutePath(),
                "", width, height, 0, 0);
    }

    private Bitmap applyExifRotation(Uri uri, Bitmap bitmap) {
        int orientation = ExifInterface.ORIENTATION_NORMAL;
        try (InputStream in = appContext.getContentResolver().openInputStream(uri)) {
            if (in != null) {
                ExifInterface exif = new ExifInterface(in);
                orientation = exif.getAttributeInt(
                        ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
            }
        } catch (Exception ignored) {
            // Broken EXIF should not block the import.
        }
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
            Bitmap rotated = Bitmap.createBitmap(
                    bitmap, 0, 0, bitmap.getWidth(), bitmap.getHeight(), matrix, true);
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
        Bitmap scaled = Bitmap.createScaledBitmap(
                bitmap, Math.max(1, Math.round(width * scale)),
                Math.max(1, Math.round(height * scale)), true);
        if (scaled != bitmap) bitmap.recycle();
        return scaled;
    }

    private void transcodeVideo(Uri uri, VideoCallback callback) {
        ioExecutor.execute(() -> {
            int sourceHeight = 0;
            long durationMs = 0;
            MediaMetadataRetriever retriever = new MediaMetadataRetriever();
            try {
                retriever.setDataSource(appContext, uri);
                sourceHeight = parseInt(retriever.extractMetadata(
                        MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
                durationMs = parseLong(retriever.extractMetadata(
                        MediaMetadataRetriever.METADATA_KEY_DURATION));
            } catch (Exception ignored) {
                // Metadata is best effort; the transformer can still try.
            } finally {
                try {
                    retriever.release();
                } catch (Exception ignored) {
                }
            }
            final int height = sourceHeight;
            final long duration = durationMs;
            mainHandler.post(() -> startTransform(uri, height, duration, callback));
        });
    }

    private void startTransform(Uri uri, int sourceHeight, long durationMs, VideoCallback callback) {
        File output = new File(mediaDir(), "vid_" + UUID.randomUUID() + ".mp4");
        final long boundedDurationMs = durationMs > 0
                ? Math.min(durationMs, MAX_VIDEO_DURATION_MS) : MAX_VIDEO_DURATION_MS;

        MediaItem.Builder mediaBuilder = new MediaItem.Builder().setUri(uri);
        if (durationMs > MAX_VIDEO_DURATION_MS) {
            // Long clips are trimmed to the reference maximum before re-encoding.
            mediaBuilder.setClippingConfiguration(new MediaItem.ClippingConfiguration.Builder()
                    .setEndPositionMs(MAX_VIDEO_DURATION_MS)
                    .build());
        }

        EditedMediaItem.Builder itemBuilder = new EditedMediaItem.Builder(mediaBuilder.build());
        if (sourceHeight > VIDEO_MAX_HEIGHT) {
            List<Effect> effects = new ArrayList<>();
            effects.add(Presentation.createForHeight(VIDEO_MAX_HEIGHT));
            itemBuilder.setEffects(new Effects(Collections.emptyList(), effects));
        }

        // Size follows duration: shorter clips get a higher bitrate within the byte budget.
        DefaultEncoderFactory encoderFactory = new DefaultEncoderFactory.Builder(appContext)
                .setRequestedVideoEncoderSettings(new VideoEncoderSettings.Builder()
                        .setBitrate(targetVideoBitrate(boundedDurationMs))
                        .build())
                .build();

        final boolean[] finished = new boolean[]{false};
        Transformer transformer = new Transformer.Builder(appContext)
                .setVideoMimeType(MimeTypes.VIDEO_H264)
                .setEncoderFactory(encoderFactory)
                .addListener(new Transformer.Listener() {
                    @Override
                    public void onCompleted(Composition composition, ExportResult exportResult) {
                        if (finished[0]) return;
                        finished[0] = true;
                        ioExecutor.execute(() -> {
                            AffinityMedia media = buildVideoMedia(output, boundedDurationMs);
                            if (media == null) output.delete();
                            mainHandler.post(() -> callback.onResult(media));
                        });
                    }

                    @Override
                    public void onError(Composition composition, ExportResult exportResult,
                                        ExportException exportException) {
                        if (finished[0]) return;
                        finished[0] = true;
                        output.delete();
                        fallbackToOriginal(uri, durationMs, callback);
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
            output.delete();
            fallbackToOriginal(uri, durationMs, callback);
        }, TRANSCODE_TIMEOUT_MS);

        try {
            transformer.start(itemBuilder.build(), output.getAbsolutePath());
        } catch (Exception e) {
            if (!finished[0]) {
                finished[0] = true;
                output.delete();
                fallbackToOriginal(uri, durationMs, callback);
            }
        }
    }

    private void fallbackToOriginal(Uri uri, long durationMs, VideoCallback callback) {
        ioExecutor.execute(() -> {
            AffinityMedia media = copyOriginalVideo(uri, durationMs);
            mainHandler.post(() -> callback.onResult(media));
        });
    }

    private AffinityMedia copyOriginalVideo(Uri uri, long durationMs) {
        if (durationMs > MAX_VIDEO_DURATION_MS) return null;
        long declaredSize = declaredSize(uri);
        if (declaredSize > MAX_VIDEO_BYTES) return null;
        String mime = appContext.getContentResolver().getType(uri);
        File output = new File(mediaDir(), "vid_" + UUID.randomUUID() + extensionForMime(mime));
        long total = 0;
        try (InputStream in = appContext.getContentResolver().openInputStream(uri);
             OutputStream out = new FileOutputStream(output)) {
            if (in == null) throw new IOException("no stream");
            byte[] buffer = new byte[64 * 1024];
            int read;
            while ((read = in.read(buffer)) != -1) {
                total += read;
                if (total > MAX_VIDEO_BYTES) throw new IOException("video too large");
                out.write(buffer, 0, read);
            }
        } catch (Exception e) {
            output.delete();
            return null;
        }
        return buildVideoMedia(output, durationMs);
    }

    /** Fast pre-flight size check so oversized picks are rejected before copying. */
    private long declaredSize(Uri uri) {
        try (android.database.Cursor cursor = appContext.getContentResolver().query(uri,
                new String[]{android.provider.OpenableColumns.SIZE}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst() && !cursor.isNull(0)) {
                return cursor.getLong(0);
            }
        } catch (Exception ignored) {
            // Unknown size: the streaming byte cap below still protects us.
        }
        return -1L;
    }

    private AffinityMedia buildVideoMedia(File videoFile, long durationMs) {
        if (videoFile == null || !videoFile.exists() || videoFile.length() == 0) return null;
        // Hard cap as a safety net in case an encoder ignores the requested bitrate.
        if (videoFile.length() > MAX_VIDEO_BYTES) return null;
        long boundedDurationMs = durationMs > 0
                ? Math.min(durationMs, MAX_VIDEO_DURATION_MS) : durationMs;
        String thumbPath = "";
        int width = 0;
        int height = 0;
        Bitmap frame = videoFrame(videoFile);
        if (frame != null) {
            width = frame.getWidth();
            height = frame.getHeight();
            thumbPath = saveBitmap(frame, "thumb_");
            frame.recycle();
        }
        return new AffinityMedia(0, 0, AffinityMedia.TYPE_VIDEO, videoFile.getAbsolutePath(),
                thumbPath, width, height, boundedDurationMs, 0);
    }

    /** Video bitrate budget derived from the clip length, reserving room for audio. */
    private static int targetVideoBitrate(long durationMs) {
        long seconds = Math.max(1L, (durationMs + 999L) / 1000L);
        long videoBudgetBits = (long) (MAX_VIDEO_BYTES * 8 * 0.8);
        int computed = (int) (videoBudgetBits / seconds);
        return Math.max(MIN_VIDEO_BITRATE, Math.min(MAX_VIDEO_BITRATE, computed));
    }

    @SuppressWarnings("deprecation")
    private Bitmap videoFrame(File file) {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                return ThumbnailUtils.createVideoThumbnail(file, new Size(480, 480), null);
            }
            return ThumbnailUtils.createVideoThumbnail(
                    file.getAbsolutePath(), MediaStore.Video.Thumbnails.MINI_KIND);
        } catch (Exception e) {
            return null;
        }
    }

    private String saveBitmap(Bitmap bitmap, String prefix) {
        File output = new File(mediaDir(), prefix + UUID.randomUUID() + ".jpg");
        try (OutputStream out = new FileOutputStream(output)) {
            if (bitmap.compress(Bitmap.CompressFormat.JPEG, JPEG_QUALITY, out)) {
                return output.getAbsolutePath();
            }
        } catch (Exception ignored) {
        }
        output.delete();
        return "";
    }

    public void deleteFilesSync(List<AffinityMedia> media) {
        if (media == null) return;
        for (AffinityMedia item : media) {
            if (item == null) continue;
            deleteQuietly(item.path);
            deleteQuietly(item.thumbPath);
        }
    }

    private static void deleteQuietly(String path) {
        if (path == null || path.isEmpty()) return;
        File file = new File(path);
        if (file.exists()) file.delete();
    }

    /** Down-sampled decode used by the feed and the full-screen viewer. */
    public static Bitmap decodeSampled(String path, int maxPx) {
        if (path == null || path.isEmpty()) return null;
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(path, bounds);
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;

        int sampleSize = 1;
        while (Math.max(bounds.outWidth / (sampleSize * 2), bounds.outHeight / (sampleSize * 2))
                >= maxPx) {
            sampleSize *= 2;
        }
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize;
        try {
            return BitmapFactory.decodeFile(path, options);
        } catch (OutOfMemoryError e) {
            return null;
        }
    }

    private File mediaDir() {
        File dir = new File(appContext.getFilesDir(), "intimacy_media");
        if (!dir.exists()) dir.mkdirs();
        return dir;
    }

    private static String extensionForMime(String mime) {
        if (mime == null) return ".mp4";
        if (mime.contains("webm")) return ".webm";
        if (mime.contains("3gpp")) return ".3gp";
        if (mime.contains("matroska")) return ".mkv";
        return ".mp4";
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
