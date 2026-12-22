---
name: android-performance
description: "Profile and optimize native Android app startup, rendering, memory, CPU, battery, network, ANR, and UI jank using evidence and platform tools."
---

# Android Performance

## Measure first
Identify symptom, device/API, build type, reproduction, frequency, and baseline. Prefer release-like builds for performance measurement.

## Areas
- cold/warm startup and Application initialization
- main-thread work and frame rendering
- RecyclerView binding/layout
- memory allocations, leaks, bitmap sizing, caches
- CPU, background threads, lock contention
- network latency and payload sizes
- battery and background work

## Tools
Use Android Studio Profiler, Perfetto/System Trace, Memory Profiler, StrictMode, Macrobenchmark/Baseline Profiles only if supported by the project, and relevant Logcat/ANR traces.

## Rules
Do not optimize based on guesses. Avoid premature caching, unbounded pools, global bitmap retention, and unnecessary object churn. Quantify before/after where possible. Keep behavior correct and explain tradeoffs.
