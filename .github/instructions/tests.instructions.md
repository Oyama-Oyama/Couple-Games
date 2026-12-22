---
applyTo: "**/*Test.java,**/src/test/**,**/src/androidTest/**"
---

# Android Test Instructions
- Follow the test frameworks and patterns already used in this repository.
- Keep unit tests deterministic; avoid real network, ads, billing, and production backend calls.
- Mock boundaries, not every internal method.
- Cover success, failure, null/empty, boundary, lifecycle, and retry cases as appropriate.
- Do not weaken or delete existing assertions just to make tests pass.
- Report exact test task and results.
