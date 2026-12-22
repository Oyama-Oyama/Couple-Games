# Repository-wide Copilot Instructions — Android Java + XML

These instructions apply to every task in this repository.

## Project identity
- This is a native Android project primarily written in Java.
- UI is implemented with Android XML layouts and native Views.
- The project has an existing architecture. Follow it; do not impose MVVM, MVC, Clean Architecture, Jetpack Compose, Kotlin, or a new dependency-injection framework.
- `PROJECT_CONTEXT.md`, source code, Gradle files, manifests, and existing tests are the sources of truth. If they conflict, report the conflict and prefer verified repository facts.

## Mandatory workflow before editing
1. Inspect the relevant files and their callers/callees.
2. Identify the owning module and build variant.
3. Inspect existing patterns for lifecycle, threading, error handling, logging, resource naming, and dependency injection.
4. Check exact dependency and tool versions before using version-sensitive APIs.
5. State the intended change and likely impact.
6. Make the smallest change that satisfies the request.
7. Review the final diff for unrelated changes and compatibility risks.

## Architecture preservation
- Reuse existing classes, interfaces, managers, callbacks, and utilities where appropriate.
- Do not create duplicate managers or parallel abstractions without a demonstrated need.
- Do not move packages, rename public APIs, or change module boundaries unless explicitly requested.
- Do not convert Java to Kotlin or XML to Compose unless explicitly requested.
- Do not add a new architecture, DI framework, networking stack, or persistence library as a default solution.
- If the current architecture is inconsistent, explain the issue and propose an incremental change rather than silently refactoring.

## Java rules
- Match the repository's Java language level and source compatibility.
- Follow existing nullability and annotation conventions.
- Prefer clear, maintainable Java over unnecessarily clever abstractions.
- Handle checked exceptions and resource cleanup deliberately.
- Avoid leaking Activity, Fragment, View, Context, Cursor, streams, or other lifecycle-bound resources.
- Do not use APIs newer than minSdk without an appropriate compatibility path.
- Do not assume Kotlin-only APIs or syntax.

## XML and native View rules
- Keep user-facing text in string resources.
- Reuse existing styles, themes, colors, dimensions, drawables, and common components.
- Follow existing layout conventions; use ConstraintLayout only if it is already present or approved.
- Consider configuration changes, density, font scaling, insets, keyboard, orientation, tablets, and foldables where relevant.
- Preserve accessibility labels, focus order, touch targets, and content descriptions.
- Avoid hard-coded coordinates and dimensions unless the existing UI deliberately uses them.
- Do not replace the project's design system with Material 3 or another library without approval.

## Build and dependency rules
- Never upgrade Gradle, AGP, JDK, compileSdk, targetSdk, minSdk, AndroidX, Firebase, Google Play services, or vendor SDKs without explicit approval.
- Use the repository Gradle Wrapper.
- Inspect dependency trees and `dependencyInsight` before forcing versions or excluding transitive dependencies.
- Do not add broad `resolutionStrategy.force`, blanket exclusions, or broad ProGuard rules without evidence.
- Inspect the merged manifest for manifest-related problems.
- Do not delete caches, lockfiles, or generated files as a first-line fix.

## SDK and privacy rules
- Verify vendor APIs against the exact resolved SDK version.
- Separate initialization, request, response, callback, and dashboard/reporting stages.
- Never expose access tokens, client secrets, private keys, advertising IDs, or user identifiers in logs or committed files.
- Never enable access-token logging in release builds.
- Do not bypass consent, permissions, purchase verification, or platform privacy controls.

## Testing and validation
- Run the narrowest relevant test/build task after changes when possible.
- Report commands actually executed and whether they passed.
- Do not claim a build, test, or visual check succeeded if it was not run.
- If unable to build, explain the blocker and give exact validation commands.

## Response expectations
For implementation tasks: summarize approach, list changed files, explain behavior and compatibility, report validation, and mention remaining risks.
For debugging tasks: separate confirmed evidence from hypotheses, identify the earliest causal failure, give minimal verification steps, and avoid unsupported certainty.
