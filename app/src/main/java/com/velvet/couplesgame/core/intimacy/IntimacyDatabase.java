package com.velvet.couplesgame.core.intimacy;

import android.content.Context;
import androidx.room.Database;
import androidx.room.Room;
import androidx.room.RoomDatabase;

/**
 * Dedicated on-device database for the private calendar. It is a separate file from the
 * game database so health and intimacy entries stay isolated, and it is never backed up
 * (the app disables cloud backup entirely).
 */
@Database(
        entities = {CycleLogEntity.class, AffinityPostEntity.class, AffinityMediaEntity.class},
        version = 1,
        exportSchema = true
)
public abstract class IntimacyDatabase extends RoomDatabase {
    private static final String DB_NAME = "velvet_intimacy_private.db";

    public abstract CycleLogDao cycleLogDao();

    public abstract AffinityDao affinityDao();

    public static IntimacyDatabase create(Context context) {
        return Room.databaseBuilder(context.getApplicationContext(), IntimacyDatabase.class, DB_NAME)
                .build();
    }
}
