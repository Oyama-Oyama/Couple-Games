---
name: android-concurrency
description: "Design and debug Java threading, Handler, ExecutorService, callbacks, synchronization, background work, and lifecycle-safe asynchronous operations in Android."
---

# Android Concurrency

## Inspect existing model
Identify Handler/Looper usage, executors, thread pools, AsyncTask legacy code, WorkManager, callbacks, and synchronization conventions.

## Rules
- Never block the main thread with network, disk, or long CPU work.
- Update Views only on the main thread.
- Define ownership, cancellation, and shutdown for executors.
- Avoid unbounded thread creation and unbounded queues.
- Prevent duplicate tasks and stale callbacks.
- Avoid holding locks while calling external SDKs or performing I/O.
- Keep critical sections small and document shared mutable state.
- Handle Activity/Fragment destruction and process recreation.
- Use WorkManager for deferrable persistent work only when it matches the requirement; do not promise immediate execution.
- Do not introduce Kotlin coroutines into a Java-only codebase unless explicitly requested and dependencies are approved.

## Debugging
Inspect thread dumps, StrictMode, lock owners, callback thread, and lifecycle sequence. Distinguish race conditions from main-thread blocking.
