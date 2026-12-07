package com.velvet.couplesgame.core.intimacy;

import androidx.room.Dao;
import androidx.room.Insert;
import androidx.room.Query;
import java.util.List;

@Dao
public interface AffinityDao {
    @Query("SELECT * FROM affinity_posts ORDER BY createdAt DESC, id DESC")
    List<AffinityPostEntity> posts();

    @Query("SELECT * FROM affinity_media ORDER BY sortOrder, id")
    List<AffinityMediaEntity> allMedia();

    @Insert
    long insertPost(AffinityPostEntity post);

    @Insert
    void insertMedia(List<AffinityMediaEntity> media);

    @Query("UPDATE affinity_posts SET mood = :mood, location = :location, note = :note "
            + "WHERE id = :postId")
    void updatePost(long postId, int mood, String location, String note);

    @Query("DELETE FROM affinity_media WHERE id = :mediaId")
    void deleteMediaById(long mediaId);

    @Query("DELETE FROM affinity_posts WHERE id = :postId")
    void deletePost(long postId);

    @Query("DELETE FROM affinity_media WHERE postId = :postId")
    void deleteMedia(long postId);
}
