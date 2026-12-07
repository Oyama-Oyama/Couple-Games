package com.velvet.couplesgame.core.vault;

/** One decrypted-on-demand private photo or video. */
public final class VaultItem {
    public static final String TYPE_IMAGE = "image";
    public static final String TYPE_VIDEO = "video";

    /** No burn policy: the item stays in the vault until deleted. */
    public static final int BURN_NONE = 0;
    /** One-time view: destroyed when the viewer closes. */
    public static final int BURN_ONCE = 1;
    /** Timed view: destroyed after the countdown (and when the viewer closes). */
    public static final int BURN_TIMED = 2;

    public final long id;
    public final long albumId;
    public final String type;
    /** Encrypted .dat container in private storage. */
    public final String path;
    /** Encrypted thumbnail container; always empty for burn-after-view items. */
    public final String thumbPath;
    public final String title;
    /** Original MIME type, preserved so export keeps the source format. */
    public final String mime;
    public final int width;
    public final int height;
    public final long durationMs;
    public final long sizeBytes;
    public final long createdAt;
    public final int burnMode;
    public final int burnSeconds;
    public final int viewCount;
    /** Original gallery URI, kept only to request system deletion after import. */
    public final String sourceUri;

    public VaultItem(long id, long albumId, String type, String path, String thumbPath,
                     String title, String mime, int width, int height, long durationMs,
                     long sizeBytes, long createdAt, int burnMode, int burnSeconds,
                     int viewCount, String sourceUri) {
        this.id = id;
        this.albumId = albumId;
        this.type = type == null ? TYPE_IMAGE : type;
        this.path = path == null ? "" : path;
        this.thumbPath = thumbPath == null ? "" : thumbPath;
        this.title = title == null ? "" : title;
        this.mime = mime == null ? "" : mime;
        this.width = width;
        this.height = height;
        this.durationMs = durationMs;
        this.sizeBytes = sizeBytes;
        this.createdAt = createdAt;
        this.burnMode = burnMode;
        this.burnSeconds = burnSeconds;
        this.viewCount = viewCount;
        this.sourceUri = sourceUri == null ? "" : sourceUri;
    }

    public boolean isVideo() {
        return TYPE_VIDEO.equals(type);
    }

    public String mimeOrDefault() {
        if (mime != null && !mime.isEmpty()) return mime;
        return isVideo() ? "video/mp4" : "image/jpeg";
    }

    public boolean isBurnAfterView() {
        return burnMode == BURN_ONCE || burnMode == BURN_TIMED;
    }

    public boolean hasThumbnail() {
        return !isBurnAfterView() && thumbPath != null && !thumbPath.isEmpty();
    }
}
