package com.velvet.couplesgame.core.vault;

/** A sub-album inside the private vault, optionally guarded by its own password. */
public final class VaultAlbum {
    public final long id;
    public final String name;
    public final long createdAt;
    public final boolean secret;
    public final boolean hasPassword;
    public final int itemCount;

    public VaultAlbum(long id, String name, long createdAt, boolean secret,
                      boolean hasPassword, int itemCount) {
        this.id = id;
        this.name = name == null ? "" : name;
        this.createdAt = createdAt;
        this.secret = secret;
        this.hasPassword = hasPassword;
        this.itemCount = itemCount;
    }
}
