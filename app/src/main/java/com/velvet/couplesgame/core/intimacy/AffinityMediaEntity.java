package com.velvet.couplesgame.core.intimacy;

import androidx.room.Entity;
import androidx.room.Ignore;
import androidx.room.Index;
import androidx.room.PrimaryKey;

/** Room row for one photo/video attached to an affinity post. */
@Entity(tableName = "affinity_media", indices = @Index("postId"))
public class AffinityMediaEntity {
    @PrimaryKey(autoGenerate = true)
    public long id;

    public long postId;
    public String type = AffinityMedia.TYPE_IMAGE;
    public String path = "";
    public String thumbPath = "";
    public int width;
    public int height;
    public long durationMs;
    public int sortOrder;

    public AffinityMediaEntity() {
    }

    @Ignore
    public AffinityMediaEntity(long postId, String type, String path, String thumbPath,
                               int width, int height, long durationMs, int sortOrder) {
        this.postId = postId;
        this.type = type;
        this.path = path;
        this.thumbPath = thumbPath;
        this.width = width;
        this.height = height;
        this.durationMs = durationMs;
        this.sortOrder = sortOrder;
    }

    public AffinityMedia toModel() {
        return new AffinityMedia(id, postId, type, path, thumbPath, width, height, durationMs, sortOrder);
    }
}
