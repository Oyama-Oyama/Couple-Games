package com.velvet.couplesgame.core.intimacy;

import java.util.Collections;
import java.util.List;

/** A private "moments" entry shared by the couple, stored only on this device. */
public final class AffinityPost {
    public final long id;
    public final long createdAt;
    /** 1..5 mood score, 0 when not chosen. */
    public final int mood;
    public final String location;
    public final String note;
    public final List<AffinityMedia> media;

    public AffinityPost(long id, long createdAt, int mood, String location, String note,
                        List<AffinityMedia> media) {
        this.id = id;
        this.createdAt = createdAt;
        this.mood = mood;
        this.location = location == null ? "" : location;
        this.note = note == null ? "" : note;
        this.media = media == null ? Collections.emptyList() : Collections.unmodifiableList(media);
    }
}
