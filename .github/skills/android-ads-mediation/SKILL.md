---
name: android-ads-mediation
description: "Integrate and debug Android ads and mediation, including AdMob, custom adapters, APS, AppLovin, Meta Audience Network, bidding, waterfall, ad formats, callbacks, and OMID."
---

# Android Ads and Mediation

## Inventory
Record mediation SDK, network SDK, adapter versions, ad format, placement, bidding/waterfall mode, device/API/ABI, consent state, and test-device setup.

## Trace lifecycle
1. mediation initialization
2. adapter initialization/status
3. ad request
4. bidder/waterfall participation
5. network request/response
6. load callback
7. show callback
8. impression/click/revenue callback

Do not conflate no-fill, no-bid, adapter initialization failure, network failure, and show failure.

## APS/custom mediation
Verify APS SDK and adapter compatibility, app/slot configuration, ad size, request parameters, and whether the request reached Amazon and returned a price point. Inspect APS logs separately from AdMob adapter logs.

## Runtime errors
For VerifyError, NoSuchMethodError, or missing classes, inspect resolved versions, adapter bytecode expectations, duplicate classes, ABI, and R8 output.

## UI/lifecycle
Use documented Activity/context types. Prevent duplicate load/show, avoid showing from destroyed Activities, and release resources as documented. Update UI on main thread.

## Privacy
Respect consent and regional requirements. Never enable token logging in production. Redact advertising IDs and identifiers.
