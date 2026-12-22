---
applyTo: "**/*.{gradle,gradle.kts,properties}"
---

# Gradle Configuration Instructions
- Inspect the Wrapper, AGP, JDK, plugin declarations, version catalogs, repositories, and module dependencies before edits.
- Preserve the existing Gradle DSL and dependency-management approach.
- Do not upgrade toolchain or SDK versions without explicit approval.
- Avoid duplicate repositories and redundant dependencies.
- Do not force versions or exclude transitive artifacts without dependency-graph evidence.
- Explain the impact of dependency changes and identify affected variants.
