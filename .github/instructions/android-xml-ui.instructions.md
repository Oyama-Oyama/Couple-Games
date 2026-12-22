---
applyTo: "**/*.{xml,java}"
---

# Android XML and Native View Instructions
- Inspect existing themes, styles, dimensions, colors, typography, common widgets, and layout patterns first.
- Keep user-facing strings in `strings.xml` and translated resource directories.
- Preserve the existing XML/View architecture; do not migrate to Compose.
- Respect resource qualifiers, density, font scale, safe areas/insets, keyboard, and configuration changes.
- Prefer `start`/`end` over `left`/`right` where direction-aware layout is intended.
- Provide content descriptions and meaningful accessibility semantics.
- Avoid fixed dimensions where the current design uses responsive constraints.
- Check loading, empty, error, disabled, selected, and pressed states where relevant.
- Do not claim a layout is visually validated without preview, screenshot, emulator, or device inspection.
