---
name: android-architecture
description: "Understand and extend the existing Android Java architecture without imposing a new architecture. Use for module boundaries, Activity/Fragment responsibilities, managers, repositories, dependency flow, and refactoring."
---

# Android Architecture — Preserve Existing Design

## First understand
Map entry points, Application initialization, Activities/Fragments, managers, data sources, repositories, services, callbacks, event buses, and module dependencies.

## Rules
- Existing architecture is authoritative; do not assume MVVM/MVC/Clean Architecture.
- Follow established package, naming, visibility, and dependency direction.
- Keep UI responsibilities in the layer used by the project.
- Avoid adding singleton managers when an existing owner already exists.
- Avoid cyclic dependencies and hidden global mutable state.
- Keep public interfaces stable unless the task requests an API change.
- Separate a necessary fix from optional architectural cleanup.

## Refactoring
Before a refactor, describe current flow, proposed flow, affected call sites, compatibility risk, and rollback path. Refactor incrementally and preserve behavior with tests.

## Output
Provide a concise architecture map and explain why the proposed change fits the current design.
