---
name: android-project-discovery
description: "Inspect and document an existing Android repository before changes. Use at the start of unfamiliar projects or when project environment, architecture, modules, dependencies, and conventions need to be understood."
---

# Android Project Discovery

## Goal
Build a verified map of the repository without changing source code.

## Inspect
- Root directory and module layout.
- `settings.gradle` / `settings.gradle.kts`.
- Root and module Gradle files, version catalogs, `gradle.properties`.
- Gradle Wrapper and configured JDK.
- Manifests and application IDs/namespaces.
- Java package structure and entry Activities/Application classes.
- XML layouts, styles, themes, resources, and navigation.
- Existing architecture patterns, managers, repositories, callbacks, DI.
- Tests, CI, scripts, and release configuration.
- SDK integrations and dependency versions.

## Rules
- Do not infer a version from IDE appearance; read project files and wrapper output.
- Do not print secrets or signing credentials.
- Distinguish verified facts, inferred patterns, and unknowns.
- Do not modify project files during discovery unless asked.

## Output
Produce:
1. module and package map
2. build toolchain table
3. UI and architecture description
4. major dependency/SDK inventory
5. test/build commands
6. constraints and unknowns
7. proposed updates to `PROJECT_CONTEXT.md`
