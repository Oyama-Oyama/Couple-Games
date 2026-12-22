---
name: android-release
description: "Prepare and troubleshoot Android APK/AAB releases, signing, versioning, R8/ProGuard, build variants, Play Console tracks, and release validation."
---

# Android Release and Publishing

## Inspect
Check applicationId, versionCode/versionName, flavors, build types, signing configuration references, min/target/compile SDK, R8 settings, mapping outputs, native ABIs, and release dependencies.

## Signing safety
Never print or commit keystore passwords, private keys, or keystore files. Verify which certificate signs debug, upload, and Play App Signing artifacts without exposing secrets.

## Release checks
- correct package and variant
- version code monotonicity
- manifest permissions/components
- release dependency graph
- R8 mapping and missing rules
- ABI/native libraries
- app bundle/APK contents
- network endpoints and feature flags
- privacy disclosures and SDK configuration
- crash/analytics initialization
- purchase and deep-link flows

## Validation
Use the repository wrapper and actual release task. Do not claim a release artifact is Play-ready without inspecting relevant outputs. Explain differences between locally signed and Play-distributed builds.
