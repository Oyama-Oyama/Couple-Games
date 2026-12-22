---
name: android-localization
description: "Implement Android localization with XML string resources, locale qualifiers, plurals, placeholders, locale-aware formatting, RTL support, font coverage, and translation QA."
---

# Android Localization and i18n

## Discover existing system
Inspect source locale, `res/values*/strings.xml`, locale naming, language selector, fallback behavior, font resources, translation glossary, and supported locales. Do not invent the supported-language list.

## Android resources
- Put UI strings in `strings.xml`, not Java literals.
- Use `values-<locale>` directories following Android locale conventions appropriate to the project.
- Use `<plurals>` for quantity-dependent grammar.
- Use formatted strings and preserve placeholders/types.
- Keep resource keys stable and descriptive.
- Escape XML-sensitive characters.
- Use locale-aware formatters for dates, numbers, and currency.
- Avoid assembling sentences from fragments.

## Translation quality
Translate meaning and context, not word-for-word syntax. Preserve product terms and brand names. Add translator comments for ambiguous terms and variables.

## QA
Check missing/unused keys, duplicate names, placeholder parity, XML validity, text expansion, truncation, line wrapping, font glyph coverage, CJK line breaking, RTL layout direction, and mixed-direction strings.
Do not shrink all text globally to hide overflow. Do not claim a locale is complete without checking key and placeholder parity.

## Output
Report locale matrix, changed keys/files, missing translations, placeholder mismatches, and validation performed.
