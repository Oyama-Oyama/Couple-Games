package com.velvet.couplesgame.core.vault;

import androidx.room.Dao;
import androidx.room.Insert;
import androidx.room.Query;
import java.util.List;

@Dao
public interface VaultItemDao {
    @Query("SELECT * FROM vault_items WHERE albumId = :albumId ORDER BY createdAt DESC, id DESC")
    List<VaultItemEntity> byAlbum(long albumId);

    @Query("SELECT * FROM vault_items ORDER BY createdAt DESC, id DESC")
    List<VaultItemEntity> all();

    @Query("SELECT * FROM vault_items WHERE id = :itemId")
    VaultItemEntity byId(long itemId);

    @Query("SELECT COUNT(*) FROM vault_items WHERE albumId = :albumId")
    int countInAlbum(long albumId);

    @Insert
    long insert(VaultItemEntity item);

    @Query("UPDATE vault_items SET viewCount = viewCount + 1 WHERE id = :itemId")
    void incrementViewCount(long itemId);

    @Query("DELETE FROM vault_items WHERE id = :itemId")
    void delete(long itemId);

    @Query("DELETE FROM vault_items WHERE albumId = :albumId")
    void deleteByAlbum(long albumId);
}
