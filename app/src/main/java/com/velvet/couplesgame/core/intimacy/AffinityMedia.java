package com.velvet.couplesgame.core.intimacy;

/** One locally stored photo or video attached to an affinity post. */
public final class AffinityMedia {
    public static final String TYPE_IMAGE = "image";
    public static final String TYPE_VIDEO = "video";

    public final long id;
    public final long postId;
    public final String type;
    /** Absolute path inside the app's private storage. */
    public final String path;
    /** Preview image for videos; empty for photos. */
    public final String thumbPath;
    public final int width;
    public final int height;
    public final long durationMs;
    public final int sortOrder;

    public AffinityMedia(long id, long postId, String type, String path, String thumbPath,
                         int width, int height, long durationMs, int sortOrder) {
        this.id = id;
        this.postId = postId;
        this.type = type == null ? TYPE_IMAGE : type;
        this.path = path == null ? "" : path;
        this.thumbPath = thumbPath == null ? "" : thumbPath;
        this.width = width;
        this.height = height;
        this.durationMs = durationMs;
        this.sortOrder = sortOrder;
    }

    public boolean isVideo() {
        return TYPE_VIDEO.equals(type);
    }
}
