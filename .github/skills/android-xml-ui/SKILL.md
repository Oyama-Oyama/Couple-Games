---
name: android-xml-ui
description: "Build and maintain Android native interfaces using XML layouts and Java Views. Use for Activity/Fragment UI, RecyclerView, dialogs, custom Views, themes, styles, responsive layouts, accessibility, and visual debugging."
---

# Android XML and Native View UI

## Discovery
Inspect existing layouts, themes, styles, dimensions, colors, fonts, reusable components, ViewBinding/DataBinding use, and UI libraries. Do not assume Material 3 or ConstraintLayout is installed.

## Layout implementation
- Reuse the current design system and common widgets.
- Keep user-visible text in string resources.
- Use dimensions and styles rather than repeated hard-coded values.
- Follow the project's layout approach (ConstraintLayout, LinearLayout, FrameLayout, etc.).
- Avoid deep nesting and unnecessary overdraw where practical.
- Handle empty/loading/error/disabled/selected/pressed states.
- Respect insets, status/navigation bars, keyboard, cutouts, and edge-to-edge policy.
- Consider small phones, tablets, landscape, foldables, and font scaling where relevant.
- Prefer start/end for direction-aware layouts.
- Preserve accessibility labels, focus order, and adequate touch targets.

## Java View behavior
- Bind and unbind listeners safely.
- Avoid Activity leaks through adapters, callbacks, handlers, and static fields.
- Recycle/clear resources appropriately.
- Do not update Views from background threads.
- Handle Activity/Fragment recreation and view lifecycle correctly.

## Visual QA
If screenshots or references exist, compare hierarchy, spacing, typography, colors, and states. Do not claim visual validation unless actually previewed or run.
