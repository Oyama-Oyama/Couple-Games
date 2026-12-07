package com.velvet.couplesgame.core.intimacy;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executor;

/**
 * Local-only storage for the private calendar. Every read and write stays on the device:
 * cycle logs and affinity posts live in an isolated Room database, and media files live in
 * the app's private files directory.
 */
public final class IntimacyRepository {
    public interface Callback<T> {
        void onResult(T value);
    }

    private static final String PREF_NAME = "velvet_private_calendar";
    private static final String KEY_CYCLE_LENGTH = "cycle_length";
    private static final String KEY_PERIOD_LENGTH = "period_length";

    private final Context appContext;
    private final Executor ioExecutor;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final IntimacyDatabase database;
    private final IntimacyMediaStore mediaStore;
    private final SharedPreferences prefs;

    public IntimacyRepository(Context context, Executor ioExecutor, IntimacyMediaStore mediaStore) {
        this.appContext = context.getApplicationContext();
        this.ioExecutor = ioExecutor;
        this.mediaStore = mediaStore;
        this.database = IntimacyDatabase.create(appContext);
        this.prefs = appContext.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE);
    }

    /** Flushes the WAL so a backup copy of the database files is complete. */
    public void checkpointForBackup() {
        try {
            database.getOpenHelper().getWritableDatabase()
                    .execSQL("PRAGMA wal_checkpoint(FULL)");
        } catch (Exception ignored) {
            // The database and its WAL are copied together, so this is best effort only.
        }
    }

    public int getCycleLength() {
        return clamp(prefs.getInt(KEY_CYCLE_LENGTH, CyclePredictor.DEFAULT_CYCLE),
                CyclePredictor.MIN_CYCLE, CyclePredictor.MAX_CYCLE);
    }

    public void setCycleLength(int value) {
        prefs.edit().putInt(KEY_CYCLE_LENGTH,
                clamp(value, CyclePredictor.MIN_CYCLE, CyclePredictor.MAX_CYCLE)).apply();
    }

    public int getPeriodLength() {
        return clamp(prefs.getInt(KEY_PERIOD_LENGTH, 5), 1, 10);
    }

    public void setPeriodLength(int value) {
        prefs.edit().putInt(KEY_PERIOD_LENGTH, clamp(value, 1, 10)).apply();
    }

    public void loadCycleLogs(Callback<List<CycleLog>> callback) {
        ioExecutor.execute(() -> {
            List<CycleLog> logs = new ArrayList<>();
            for (CycleLogEntity entity : database.cycleLogDao().all()) {
                logs.add(entity.toModel());
            }
            mainHandler.post(() -> callback.onResult(logs));
        });
    }

    public void saveCycleLog(CycleLog log, Runnable onDone) {
        if (log == null) return;
        ioExecutor.execute(() -> {
            database.cycleLogDao().upsert(CycleLogEntity.from(log));
            mainHandler.post(onDone);
        });
    }

    public void deleteCycleLog(String dateIso, Runnable onDone) {
        if (dateIso == null) return;
        ioExecutor.execute(() -> {
            database.cycleLogDao().delete(dateIso);
            mainHandler.post(onDone);
        });
    }

    public void loadPosts(Callback<List<AffinityPost>> callback) {
        ioExecutor.execute(() -> {
            List<AffinityPostEntity> rows = database.affinityDao().posts();
            List<AffinityMediaEntity> mediaRows = database.affinityDao().allMedia();
            Map<Long, List<AffinityMedia>> byPost = new HashMap<>();
            for (AffinityMediaEntity row : mediaRows) {
                List<AffinityMedia> bucket = byPost.get(row.postId);
                if (bucket == null) {
                    bucket = new ArrayList<>();
                    byPost.put(row.postId, bucket);
                }
                bucket.add(row.toModel());
            }
            List<AffinityPost> posts = new ArrayList<>(rows.size());
            for (AffinityPostEntity row : rows) {
                List<AffinityMedia> media = byPost.get(row.id);
                posts.add(new AffinityPost(row.id, row.createdAt, row.mood,
                        row.location, row.note, media == null ? new ArrayList<>() : media));
            }
            mainHandler.post(() -> callback.onResult(posts));
        });
    }

    public void insertPost(long createdAt, int mood, String location, String note,
                           List<AffinityMedia> media, Callback<Long> callback) {
        ioExecutor.execute(() -> {
            long postId = database.affinityDao()
                    .insertPost(new AffinityPostEntity(createdAt, mood, location, note));
            List<AffinityMediaEntity> rows = new ArrayList<>();
            if (media != null) {
                int order = 0;
                for (AffinityMedia item : media) {
                    if (item == null) continue;
                    rows.add(new AffinityMediaEntity(postId, item.type, item.path, item.thumbPath,
                            item.width, item.height, item.durationMs, order++));
                }
            }
            if (!rows.isEmpty()) database.affinityDao().insertMedia(rows);
            mainHandler.post(() -> callback.onResult(postId));
        });
    }

    public void deletePost(AffinityPost post, Runnable onDone) {
        if (post == null) return;
        ioExecutor.execute(() -> {
            database.affinityDao().deleteMedia(post.id);
            database.affinityDao().deletePost(post.id);
            mediaStore.deleteFilesSync(post.media);
            mainHandler.post(onDone);
        });
    }

    /** Updates the text fields and appends any newly picked media to an existing post. */
    public void updatePost(long postId, int existingMediaCount, int mood, String location,
                           String note, List<AffinityMedia> newMedia, Runnable onDone) {
        ioExecutor.execute(() -> {
            database.affinityDao().updatePost(postId, mood, location, note);
            List<AffinityMediaEntity> rows = new ArrayList<>();
            int order = Math.max(0, existingMediaCount);
            if (newMedia != null) {
                for (AffinityMedia item : newMedia) {
                    if (item == null) continue;
                    rows.add(new AffinityMediaEntity(postId, item.type, item.path,
                            item.thumbPath, item.width, item.height, item.durationMs, order++));
                }
            }
            if (!rows.isEmpty()) database.affinityDao().insertMedia(rows);
            mainHandler.post(onDone);
        });
    }

    /** Removes one broken media row (and its files) without touching the rest of the post. */
    public void deleteMedia(long mediaId, AffinityMedia media, Runnable onDone) {
        ioExecutor.execute(() -> {
            database.affinityDao().deleteMediaById(mediaId);
            if (media != null) {
                mediaStore.deleteFilesSync(java.util.Collections.singletonList(media));
            }
            mainHandler.post(onDone);
        });
    }

    /** Builds the predictor from the stored logs and current settings. */
    public CyclePredictor buildPredictor(List<CycleLog> logs) {
        java.util.Set<LocalDate> periodDays = new java.util.HashSet<>();
        LocalDate today = LocalDate.now();
        if (logs != null) {
            for (CycleLog log : logs) {
                if (log == null || !log.hasPeriod()) continue;
                try {
                    LocalDate day = LocalDate.parse(log.dateIso);
                    if (!day.isAfter(today)) periodDays.add(day);
                } catch (java.time.format.DateTimeParseException e) {
                    android.util.Log.w("IntimacyRepository",
                            "Ignoring cycle log with invalid date");
                }
            }
        }
        // Only the first day of a continuous period run is a cycle start.
        List<LocalDate> starts = new ArrayList<>();
        for (LocalDate day : periodDays) {
            if (!periodDays.contains(day.minusDays(1))) starts.add(day);
        }
        return new CyclePredictor(starts, periodDays, getCycleLength(), getPeriodLength());
    }

    private static int clamp(int value, int min, int max) {
        return Math.max(min, Math.min(max, value));
    }
}
