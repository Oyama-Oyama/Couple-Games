package com.velvet.couplesgame.core.intimacy;

import androidx.room.Dao;
import androidx.room.Insert;
import androidx.room.OnConflictStrategy;
import androidx.room.Query;
import java.util.List;

@Dao
public interface CycleLogDao {
    @Query("SELECT * FROM cycle_logs ORDER BY dateIso")
    List<CycleLogEntity> all();

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    void upsert(CycleLogEntity entity);

    @Query("DELETE FROM cycle_logs WHERE dateIso = :dateIso")
    void delete(String dateIso);
}
