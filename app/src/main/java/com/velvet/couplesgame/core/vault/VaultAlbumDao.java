package com.velvet.couplesgame.core.vault;

import androidx.room.Dao;
import androidx.room.Insert;
import androidx.room.Query;
import androidx.room.Update;
import java.util.List;

@Dao
public interface VaultAlbumDao {
    @Query("SELECT * FROM vault_albums ORDER BY id ASC")
    List<VaultAlbumEntity> all();

    @Query("SELECT * FROM vault_albums WHERE id = :albumId")
    VaultAlbumEntity byId(long albumId);

    @Query("SELECT COUNT(*) FROM vault_albums")
    int count();

    @Insert
    long insert(VaultAlbumEntity album);

    @Update
    void update(VaultAlbumEntity album);

    @Query("DELETE FROM vault_albums WHERE id = :albumId")
    void delete(long albumId);
}
