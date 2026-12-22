---
applyTo: "**/*.java"
---

# Java Source Instructions
- Match the project's Java language level and formatting.
- Follow existing package structure, naming, access modifiers, and error-handling conventions.
- Inspect all call sites before changing method signatures or behavior.
- Avoid retaining Activity, Fragment, View, or short-lived Context references in static fields or long-lived singletons.
- Make threading assumptions explicit; UI work must run on the main thread.
- Handle nullability, cancellation, lifecycle destruction, and duplicate callbacks.
- Use try-with-resources where applicable.
- Do not introduce Kotlin or new frameworks unless requested.
- Keep public APIs and binary compatibility in mind for library modules.
