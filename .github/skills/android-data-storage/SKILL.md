---
name: android-data-storage
description: "Use and troubleshoot Android local storage in Java, including SharedPreferences, files, SQLite, Room if already present, cache, serialization, migration, and backup behavior."
---

# Android Data Storage

## Discover
Inspect current storage APIs, schema/version, serialization format, encryption approach, file locations, backup rules, and migration behavior. Do not introduce Room/DataStore or another library unless approved.

## Rules
- Choose storage based on data size, query needs, durability, and sensitivity.
- Keep disk I/O off the main thread.
- Use transactions for multi-step database changes.
- Close cursors and streams.
- Handle schema migration and old app versions.
- Distinguish cache from durable user data.
- Do not store secrets in plain preferences or logs.
- Avoid destructive migrations unless explicitly approved and backed up.
- Handle corrupted, missing, partially written, or incompatible data safely.
- Consider scoped storage and Android version behavior.

## Validation
Test fresh install, upgrade from prior schema, empty state, corrupted state, and process restart where relevant.
