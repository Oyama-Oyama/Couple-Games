---
name: android-sdk-integration
description: "Integrate and debug third-party Android SDKs and AAR/JAR/Maven dependencies with version-aware manifests, initialization, callbacks, lifecycle, privacy, and R8 rules."
---

# Android SDK Integration

## Before integration
Identify exact SDK and adapter versions, artifact source, official integration guide, release notes, supported API levels, transitive dependencies, required manifest entries, permissions, providers, services, receivers, and metadata.

## Integration
- Add only documented dependencies.
- Reuse existing initialization paths.
- Avoid duplicate initialization.
- Inspect merged manifest.
- Check consumer ProGuard rules before adding app-level rules.
- Verify callback thread and lifecycle requirements.
- Handle initialization failure and timeout.
- Check consent/privacy requirements before data collection or ad requests.

## Compatibility
Check adapter and SDK versions as a pair. For runtime linkage errors, inspect resolved dependency graph and bytecode expectations. Do not invent APIs or required metadata.

## Security
Never log access tokens or secrets. Do not place server secrets in APK resources or BuildConfig.

## Output
Give exact dependency/config/code changes, compatibility notes, privacy considerations, and a reproducible validation plan.
