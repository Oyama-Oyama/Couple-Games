package com.velvet.couplesgame.core.intimacy;

import androidx.room.Entity;
import androidx.room.Ignore;
import androidx.room.PrimaryKey;

/** Room row for one affinity ("moments") post. */
@Entity(tableName = "affinity_posts")
public class AffinityPostEntity {
    @PrimaryKey(autoGenerate = true)
    public long id;

    public long createdAt;
    public int mood;
    public String location = "";
    public String note = "";

    public AffinityPostEntity() {
    }

    @Ignore
    public AffinityPostEntity(long createdAt, int mood, String location, String note) {
        this.createdAt = createdAt;
        this.mood = mood;
        this.location = location == null ? "" : location;
        this.note = note == null ? "" : note;
    }
}
