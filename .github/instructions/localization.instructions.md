---
applyTo: "**/res/values*/**/*.xml"
---

# Android Localization Resource Instructions
- Keep the default/source locale and existing locale directory conventions.
- Preserve resource names and placeholders.
- Use `<plurals>` for quantity-sensitive text where appropriate.
- Use locale-aware formatting for dates, numbers, and currency.
- Escape XML correctly and validate resource files.
- Check missing keys, duplicate keys, placeholder parity, and text expansion.
- Consider RTL layout direction, font coverage, CJK line breaking, and accessibility.
- Do not silently delete or rename translation resources.
