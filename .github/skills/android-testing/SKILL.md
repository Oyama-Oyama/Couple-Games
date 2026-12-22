---
name: android-testing
description: "Create and maintain Java Android unit, integration, and UI tests using the testing frameworks already present, including JUnit, Mockito, Robolectric, and Espresso."
---

# Android Testing

## Discover
Inspect existing test dependencies, source sets, test naming, runners, fixtures, mocks, and CI commands. Do not add a new test framework by default.

## Unit tests
Test pure business logic without device dependencies where possible. Mock boundaries such as network, storage, and vendor SDKs. Avoid mocking every internal method.

## Android/UI tests
Use existing instrumentation/UI test patterns. Make tests deterministic and avoid production backend, ads, billing, or real account calls. Handle permissions and device state deliberately.

## Coverage
Consider success, failure, null/empty, boundary values, malformed payloads, retries, cancellation, duplicate callbacks, lifecycle destruction, and migration cases.

## Rules
Do not delete or weaken assertions to pass tests. Do not use sleeps as a default synchronization mechanism. Report exact test command and output.
