package com.velvet.couplesgame.core.custom;

import android.content.Context;
import android.content.SharedPreferences;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.velvet.couplesgame.core.dateplanner.DatePlannerEngine;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.RoleplayActDto;
import com.velvet.couplesgame.core.i18n.AssetContentLoader.RoleplayScenarioDto;
import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

/**
 * Offline store for couple-authored date ideas and roleplay scenes.
 * SharedPreferences only, so Room schema stays at version 1.
 */
public final class CustomContentStore {
    private static final String PREF = "velvet_custom_content";
    private static final String KEY_DATES = "dates";
    private static final String KEY_SCENES = "scenes";
    private static final int MAX_ITEMS = 40;
    private static final int MAX_TITLE = 40;
    private static final int MAX_BODY = 180;

    private final SharedPreferences prefs;
    private final Gson gson = new Gson();

    public CustomContentStore(Context context) {
        prefs = context.getApplicationContext().getSharedPreferences(PREF, Context.MODE_PRIVATE);
    }

    public List<DatePlannerEngine.Activity> getCustomDates() {
        List<StoredDate> stored = readDates();
        List<DatePlannerEngine.Activity> out = new ArrayList<>();
        for (StoredDate d : stored) {
            if (d == null || d.id == null || d.title == null) continue;
            out.add(new DatePlannerEngine.Activity(
                    d.id, "custom", 1, d.durationMin <= 0 ? 60 : d.durationMin,
                    Collections.singletonList("custom"), d.title, d.detail == null ? "" : d.detail
            ));
        }
        return out;
    }

    public boolean addDate(String title, String detail) {
        String cleanTitle = clip(title, MAX_TITLE);
        if (cleanTitle.isEmpty()) return false;
        List<StoredDate> dates = readDates();
        StoredDate item = new StoredDate();
        item.id = "custom_dp_" + UUID.randomUUID().toString().substring(0, 8);
        item.title = cleanTitle;
        item.detail = clip(detail, MAX_BODY);
        item.durationMin = 60;
        dates.add(0, item);
        while (dates.size() > MAX_ITEMS) dates.remove(dates.size() - 1);
        prefs.edit().putString(KEY_DATES, gson.toJson(dates)).apply();
        return true;
    }

    public void deleteDate(String id) {
        if (id == null) return;
        List<StoredDate> dates = readDates();
        List<StoredDate> kept = new ArrayList<>();
        for (StoredDate d : dates) {
            if (d != null && !id.equals(d.id)) kept.add(d);
        }
        prefs.edit().putString(KEY_DATES, gson.toJson(kept)).apply();
    }

    public List<RoleplayScenarioDto> getCustomScenarios() {
        List<StoredScene> stored = readScenes();
        List<RoleplayScenarioDto> out = new ArrayList<>();
        for (StoredScene s : stored) {
            if (s == null || s.id == null || s.title == null) continue;
            RoleplayScenarioDto dto = new RoleplayScenarioDto();
            dto.id = s.id;
            dto.tier = 1;
            dto.tags = Collections.singletonList("custom");
            dto.title = s.title;
            dto.subtitle = s.premise == null ? "" : s.premise;
            dto.leadRole = s.leadRole == null || s.leadRole.isEmpty() ? "A" : s.leadRole;
            dto.partnerRole = s.partnerRole == null || s.partnerRole.isEmpty() ? "B" : s.partnerRole;
            dto.acts = new ArrayList<>();
            dto.acts.add(act("1", s.act1));
            dto.acts.add(act("2", s.act2));
            dto.acts.add(act("3", s.act3));
            out.add(dto);
        }
        return out;
    }

    public boolean addScenario(String title, String premise, String leadRole, String partnerRole,
                               String act1, String act2, String act3) {
        String cleanTitle = clip(title, MAX_TITLE);
        String a1 = clip(act1, MAX_BODY);
        String a2 = clip(act2, MAX_BODY);
        String a3 = clip(act3, MAX_BODY);
        if (cleanTitle.isEmpty() || a1.isEmpty() || a2.isEmpty() || a3.isEmpty()) return false;
        List<StoredScene> scenes = readScenes();
        StoredScene item = new StoredScene();
        item.id = "custom_rp_" + UUID.randomUUID().toString().substring(0, 8);
        item.title = cleanTitle;
        item.premise = clip(premise, MAX_BODY);
        item.leadRole = clip(leadRole, 24);
        item.partnerRole = clip(partnerRole, 24);
        item.act1 = a1;
        item.act2 = a2;
        item.act3 = a3;
        scenes.add(0, item);
        while (scenes.size() > MAX_ITEMS) scenes.remove(scenes.size() - 1);
        prefs.edit().putString(KEY_SCENES, gson.toJson(scenes)).apply();
        return true;
    }

    public void deleteScenario(String id) {
        if (id == null) return;
        List<StoredScene> scenes = readScenes();
        List<StoredScene> kept = new ArrayList<>();
        for (StoredScene s : scenes) {
            if (s != null && !id.equals(s.id)) kept.add(s);
        }
        prefs.edit().putString(KEY_SCENES, gson.toJson(kept)).apply();
    }

    private RoleplayActDto act(String index, String direction) {
        RoleplayActDto act = new RoleplayActDto();
        act.actTitle = index;
        act.durationSec = 40;
        act.direction = direction == null ? "" : direction;
        act.whisperLine = "";
        return act;
    }

    private List<StoredDate> readDates() {
        String raw = prefs.getString(KEY_DATES, "[]");
        Type type = new TypeToken<List<StoredDate>>() {}.getType();
        List<StoredDate> parsed = gson.fromJson(raw, type);
        return parsed != null ? parsed : new ArrayList<>();
    }

    private List<StoredScene> readScenes() {
        String raw = prefs.getString(KEY_SCENES, "[]");
        Type type = new TypeToken<List<StoredScene>>() {}.getType();
        List<StoredScene> parsed = gson.fromJson(raw, type);
        return parsed != null ? parsed : new ArrayList<>();
    }

    private static String clip(String value, int max) {
        if (value == null) return "";
        String trimmed = value.trim();
        return trimmed.length() <= max ? trimmed : trimmed.substring(0, max);
    }

    private static final class StoredDate {
        String id;
        String title;
        String detail;
        int durationMin;
    }

    private static final class StoredScene {
        String id;
        String title;
        String premise;
        String leadRole;
        String partnerRole;
        String act1;
        String act2;
        String act3;
    }
}
