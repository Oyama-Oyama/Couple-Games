# Copilot Usage Guide

## First task: understand the project
Use Agent mode:
```text
Use the android-project-discovery skill.
Inspect the repository and prepare a verified project map.
Update PROJECT_CONTEXT.md only after showing me the proposed values.
Do not modify source or build files.
```

## Implement a feature
```text
Use android-development and android-architecture.
Inspect the existing implementation and call sites.
Implement this feature using Java and XML, preserving current architecture.
Do not add dependencies or migrate UI frameworks without asking.
```

## Design a screen
```text
Use android-xml-ui, android-ui-copywriting, and android-localization.
Inspect existing layouts, styles, colors, dimensions, and string resources.
Propose the screen structure and states first. Then implement after approval.
```

## Diagnose a build issue
```text
Use android-gradle-debug.
Inspect the exact failing task, Wrapper, AGP, JDK, and dependency graph.
Find the earliest causal error. Do not upgrade versions or clear caches speculatively.
```

## Review a change
```text
Use android-code-review.
Review the current diff and surrounding code for correctness, lifecycle,
threading, security, compatibility, resource completeness, and regression risk.
Report findings with file and line references. Do not edit files.
```

## Check translations
```text
Use android-localization.
Check missing keys and placeholder parity across all values-* folders.
Run scripts/check-localization.py and explain any limitations.
Do not overwrite translator-owned text.
```
