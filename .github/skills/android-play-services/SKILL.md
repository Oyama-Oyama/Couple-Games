---
name: android-play-services
description: "Integrate and troubleshoot Google Play Games Services, Google Play Billing, OAuth clients, server-side authorization, Play Console credentials, signing SHA-1, and related Google Play services."
---

# Google Play Services, Play Games and Billing

## Identify exact API
Distinguish Play Games Services v2, legacy Games APIs, Google Sign-In, Play Integrity, and Billing Library. Inspect exact dependency versions and API signatures.

## Play Games
For authentication and server-side access, check separately:
- interactive/silent sign-in and authenticated state
- Play Console game setup and Cloud project linkage
- tester account eligibility and publication/testing state
- package name and signing certificates
- Android OAuth client package + SHA-1
- Web OAuth client ID
- Game server credential association in Play Console
- install source and build variant

`isAuthenticated() == true` does not prove server-side authorization is configured correctly. Do not map numeric error codes from memory; verify exact exception/status class and API version documentation.

## Signing
Distinguish debug, upload, and Play App Signing certificates. For Play-distributed builds, verify the Play App Signing SHA-1 in Play Console.

## Billing
Check Billing Library version, Play Store version, product activation, license tester, package/signing, purchase state, acknowledgement/consumption, and backend verification. Do not trust client-only purchase validation for valuable entitlements.

Never request client secrets or service-account private keys. Report a configuration matrix with confirmed/missing/unknown states.
