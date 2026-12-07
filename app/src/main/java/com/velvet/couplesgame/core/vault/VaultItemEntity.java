package com.velvet.couplesgame.core.vault;

import androidx.room.Entity;
import androidx.room.Index;
import androidx.room.PrimaryKey;

/** Room row for one encrypted photo or video. */
@Entity(tableName = "vault_items", indices = @Index("albumId"))
public class VaultItemEntity {
    @PrimaryKey(autoGenerate = true)
    public long id;

    public long albumId;
    public String type = VaultItem.TYPE_IMAGE;
    public String path = "";
    public String thumbPath = "";
    public String title = "";
    public String mime = "";
    public int width;
    public int height;
    public long durationMs;
    public long sizeBytes;
    public long createdAt;
    public int burnMode;
    public int burnSeconds;
    public int viewCount;
    public String sourceUri = "";

    public VaultItemEntity() {
    }

    public VaultItem toModel() {
        return new VaultItem(id, albumId, type, path, thumbPath, title, mime, width, height,
                durationMs, sizeBytes, createdAt, burnMode, burnSeconds, viewCount, sourceUri);
    }
}
