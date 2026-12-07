package com.velvet.couplesgame.core.intimacy;

import androidx.annotation.NonNull;
import androidx.room.Entity;
import androidx.room.PrimaryKey;

/** Room row for one private cycle diary day. */
@Entity(tableName = "cycle_logs")
public class CycleLogEntity {
    @PrimaryKey
    @NonNull
    public String dateIso = "";

    public int flow;
    public int mood;
    public String symptoms = "";
    public String note = "";
    public long updatedAt;

    public CycleLogEntity() {
    }

    public static CycleLogEntity from(CycleLog log) {
        CycleLogEntity entity = new CycleLogEntity();
        entity.dateIso = log.dateIso;
        entity.flow = log.flow;
        entity.mood = log.mood;
        entity.symptoms = log.symptoms;
        entity.note = log.note;
        entity.updatedAt = log.updatedAt;
        return entity;
    }

    public CycleLog toModel() {
        return new CycleLog(dateIso, flow, mood, symptoms, note, updatedAt);
    }
}
