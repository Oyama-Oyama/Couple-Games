package com.velvet.couplesgame.core.vault;

import androidx.room.Entity;
import androidx.room.Ignore;
import androidx.room.PrimaryKey;

/** Room row for one private sub-album. */
@Entity(tableName = "vault_albums")
public class VaultAlbumEntity {
    @PrimaryKey(autoGenerate = true)
    public long id;

    public String name = "";
    public long createdAt;
    public boolean secret;
    /** Empty when the album has no secondary password. */
    public String passwordHash = "";
    public String passwordSalt = "";
    public int passwordIterations = VaultPasswordHasher.ITERATIONS;

    public VaultAlbumEntity() {
    }

    @Ignore
    public VaultAlbumEntity(String name, long createdAt, boolean secret) {
        this.name = name;
        this.createdAt = createdAt;
        this.secret = secret;
    }

    public boolean hasPassword() {
        return passwordHash != null && !passwordHash.isEmpty();
    }
}
