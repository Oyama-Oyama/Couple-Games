---
name: android-security
description: "Review Android Java app security and privacy, including data storage, network security, permissions, exported components, PendingIntent, WebView, secrets, logging, and SDK privacy."
---

# Android Security and Privacy

## Review surfaces
- exported Activities/Services/Receivers/Providers and intent filters
- PendingIntent mutability and intent spoofing
- runtime permissions and least privilege
- cleartext traffic, TLS, certificate validation
- WebView JavaScript bridges and URL allowlists
- local data storage, backup, file sharing, content URIs
- deep links and untrusted input
- logging and crash reporting
- third-party SDK data collection and consent

## Rules
- Never hardcode server secrets or private keys in the app.
- Do not log tokens, credentials, purchase data, or unnecessary personal identifiers.
- Do not disable TLS validation or platform security controls.
- Validate all external intents, deep links, and IPC inputs.
- Use Android Keystore where suitable and compatible with project requirements.
- Avoid broad permissions.
- Preserve user consent and privacy controls.

## Output
Report threat, evidence, severity, exploit preconditions, minimal remediation, compatibility impact, and validation. Do not claim compliance certification.
