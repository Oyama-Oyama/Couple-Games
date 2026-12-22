---
name: android-crash-analysis
description: "Analyze Android Java/Kotlin exceptions, Logcat, native crashes, ANRs, tombstones, lifecycle failures, SDK runtime errors, and memory crashes."
---

# Android Crash and ANR Analysis

## Evidence
Collect full FATAL EXCEPTION/native signal, complete stack including `Caused by`, preceding logs, device/API/ABI, app version, build variant, install source, and SDK versions.

## Java crashes
Classify the exception and locate the earliest causal frame. Distinguish throw site from caller-provided invalid state. Consider NPE, IllegalStateException, VerifyError, LinkageError, NoClassDefFoundError, NoSuchMethodError, SecurityException, OOM, and transaction size errors.

## ANR
Inspect ANR reason, main thread, lock owners, binder calls, synchronous IPC, disk/network work, initialization, and service/broadcast deadlines. Do not assume every freeze is a network call.

## Native
Inspect signal, fault address, ABI, tombstone, native backtrace, loaded libraries, and symbols.

## Output
Provide crash category, causal frame, confirmed cause or ranked hypotheses, minimal fix, reproduction, and validation. Never claim certainty from an incomplete log.
