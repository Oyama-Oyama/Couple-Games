package com.velvet.couplesgame.core.vault;

import android.content.Context;
import androidx.room.Database;
import androidx.room.Room;
import androidx.room.RoomDatabase;
import androidx.room.migration.Migration;
import androidx.sqlite.db.SupportSQLiteDatabase;

/**
 * Dedicated on-device database for the private vault. It is a separate file from the game
 * and intimacy databases so album metadata never mixes with other content, and cloud
 * backup is disabled for the whole app.
 */
@Database(
        entities = {VaultAlbumEntity.class, VaultItemEntity.class},
        version = 2,
        exportSchema = true
)
public abstract class VaultDatabase extends RoomDatabase {
    private static final String DB_NAME = "velvet_vault_private.db";

    private static final Migration MIGRATION_1_2 = new Migration(1, 2) {
        @Override
        public void migrate(SupportSQLiteDatabase database) {
            database.execSQL("ALTER TABLE vault_items ADD COLUMN mime TEXT NOT NULL DEFAULT ''");
        }
    };

    public abstract VaultAlbumDao albumDao();

    public abstract VaultItemDao itemDao();

    public static VaultDatabase create(Context context) {
        return Room.databaseBuilder(context.getApplicationContext(), VaultDatabase.class, DB_NAME)
                .addMigrations(MIGRATION_1_2)
                .build();
    }
}
