---
name: android-code-review
description: "Review Android Java and XML changes for correctness, lifecycle, threading, security, architecture fit, API compatibility, resource correctness, and regression risk."
---

# Android Code Review

## Review order
1. correctness and regressions
2. lifecycle and memory leaks
3. threading and race conditions
4. API/minSdk compatibility
5. security and privacy
6. architecture and API compatibility
7. performance
8. readability and maintainability
9. tests and resource completeness

## Rules
- Review the diff and surrounding code, not isolated lines only.
- Trace callers and callbacks.
- Distinguish bugs from style preferences.
- Do not request broad refactoring unrelated to the change.
- Cite file/line locations for findings.
- Prioritize findings by severity and explain concrete impact.
- If no issue is found, state scope and limitations; do not invent findings.

## Output
Use: Severity | File/line | Finding | Impact | Suggested fix | Test needed.
