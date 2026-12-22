---
name: android-attribution
description: "Implement and debug Firebase Analytics, AppsFlyer, Meta/Facebook SDK, Play Install Referrer, attribution events, deep links, and deferred deep links on Android."
---

# Android Attribution and Deferred Deep Links

## Distinguish systems
- Firebase Analytics event reporting
- AppsFlyer attribution and deferred deep linking
- Meta App Links / Deferred App Links
- Google Play Install Referrer
- Android App Links and intent delivery

Install attribution data is not automatically a deferred deep-link payload.

## Diagnostic flow
1. Record exact SDK versions and initialization order.
2. Confirm package, app configuration, signing/build variant, and test account/device.
3. Inspect callback payload fields independently.
4. Separate event upload acceptance from returned deep-link data.
5. Verify test mode, deferred delivery option, fresh install, and first-launch conditions.
6. Test one provider at a time.

## Meta AppLinkData
For the exact SDK version, inspect available accessors such as target URI, ref, promotion code, argument bundle, and app link JSON. Do not confuse JSONObject and Bundle. Do not assume SDK object's `toString()` serializes its fields. A Graph API `success: true` or Install Referrer campaign marker does not prove that a DDL target URI was returned.

## Security
Do not enable INCLUDE_ACCESS_TOKENS or share logs containing tokens. Redact advertising IDs and user identifiers.

## Reporting
State exactly which stage succeeded and which did not. Provide field-by-field callback evidence and a clean-install verification procedure when relevant.
