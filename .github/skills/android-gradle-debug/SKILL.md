---
name: android-gradle-debug
description: "Diagnose Android Gradle, AGP, JDK, dependency resolution, duplicate classes, manifest merger, R8, AAR/JAR packaging, and APK/AAB build failures."
---

# Android Gradle Debugging

## Gather facts
Inspect Wrapper, AGP, Gradle JDK, Java compatibility, plugin management, repositories, version catalogs, module dependencies, build variants, and exact failing task.

## Useful commands
Windows:
```bat
gradlew.bat --version
gradlew.bat :app:dependencies --configuration releaseRuntimeClasspath
gradlew.bat :app:dependencyInsight --dependency artifact-name --configuration releaseRuntimeClasspath
gradlew.bat :app:assembleDebug --stacktrace --info
```
macOS/Linux:
```bash
./gradlew --version
./gradlew :app:dependencies --configuration releaseRuntimeClasspath
./gradlew :app:dependencyInsight --dependency artifact-name --configuration releaseRuntimeClasspath
./gradlew :app:assembleDebug --stacktrace --info
```
Use the actual module and variant configuration.

## Diagnosis
- Start with the earliest causal error.
- Use dependencyInsight to trace conflicts.
- Inspect merged manifest and merger report.
- Inspect R8 missing rules and mapping output.
- For VerifyError/NoSuchMethodError, inspect binary/API compatibility and resolved artifacts.
- For duplicate classes, find both dependency paths.
- For resolution failures, separate repository, credentials, network/proxy, and artifact-coordinate issues.

## Rules
Do not upgrade Gradle/AGP/JDK/SDK speculatively. Do not force broad dependency families or add blanket exclusions. Do not clear caches as a first-line fix.
Report exact cause, changed files, commands, and validation result.
