---
name: android-networking
description: "Implement and debug Android Java networking using the project's existing HTTP and JSON stack, including request lifecycle, timeouts, retries, caching, TLS, API errors, and offline behavior."
---

# Android Networking

## Inspect first
Identify current client (OkHttp, Retrofit, HttpURLConnection, or custom), JSON library, interceptors, authentication flow, API envelope, timeout policy, and threading model. Do not add another network stack by default.

## Implementation
- Keep network I/O off the main thread.
- Set explicit connect/read/write/call timeouts consistent with existing policy.
- Handle cancellation and Activity lifecycle.
- Distinguish transport errors, HTTP errors, API/business errors, parse errors, and empty payloads.
- Validate response status and content type before parsing.
- Close response bodies and streams.
- Avoid logging credentials, tokens, personal data, or full sensitive payloads.
- Use bounded retries only for retry-safe operations; do not blindly retry non-idempotent requests.
- Respect idempotency and server retry guidance.
- Handle JSON null, missing fields, type mismatches, and schema evolution.
- Do not disable TLS verification or certificate validation to bypass errors.

## Diagnostics
Capture sanitized method, host/path, status, timing, request correlation ID, and exception class. Avoid secrets and raw personal payloads.

## Output
Provide exact code compatible with the project's existing client and explain threading, cancellation, retry, parsing, and error behavior.
