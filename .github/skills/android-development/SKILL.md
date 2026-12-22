---
name: android-development
description: "Implement and maintain native Android applications and libraries using Java and XML Views while preserving the repository's existing architecture, lifecycle, API compatibility, and coding conventions."
---

# Android Development

## Workflow
1. Inspect the target class, XML, resources, callers, and related tests.
2. Identify owning module, build variant, minSdk, and Java language level.
3. Follow existing architecture and utility classes.
4. Implement the smallest coherent change.
5. Validate with relevant tests/build tasks.

## Java and framework
- Use Java APIs compatible with the project's source level and minSdk.
- Respect Activity, Fragment, Service, BroadcastReceiver, and Application lifecycles.
- Avoid blocking main-thread I/O and long-running work.
- Marshal UI updates to the main thread.
- Handle cancellation, nullability, duplicate callbacks, and destroyed Activities.
- Avoid leaking Context, View, Cursor, streams, or lifecycle-bound objects.
- Use AndroidX only if already present or explicitly approved.

## API compatibility
- Check API-level availability and documented compatibility behavior.
- Use AndroidX/Core compatibility helpers where the project already depends on them.
- Do not change targetSdk or permissions as an incidental implementation detail.
- Explain behavior changes caused by target API levels.

## Architecture
- Follow the project's existing patterns.
- Do not impose MVVM, Clean Architecture, DI, Kotlin, or Compose.
- Reuse existing managers and abstractions where appropriate.
- Avoid unrelated refactoring.

## Deliverable
Explain changed files, behavior, lifecycle/threading implications, compatibility, and validation performed.
