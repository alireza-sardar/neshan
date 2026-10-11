## Context

Tour cards and hotel detail headings concatenate names, localized star counts and `★` into one text node. Unicode bidirectional ordering depends on surrounding names, and whitespace can wrap the symbol away from its count.

## Goals / Non-Goals

**Goals:** Consistent adjacent Persian number/star pairs, aligned on the text baseline, independent of hotel-name direction; natural wrapping on small screens and accessible rating text.

**Non-Goals:** Change source rating values, star filters, hotel/offer associations, availability, date rendering, route order or Maps result ratings.

## Decisions

- Use shared DOM helpers for hotel labels on cards and detail headings. Hotel names use `bdi` with automatic direction; rating uses an isolated LTR inline flex group in stable count-then-star visual order. This handles bidi and wrapping explicitly without inserting hidden directional characters into source text.
- Render the Persian formatted count and a consistently aligned decorative star as separate children. Keep the rating group nonwrapping with a small gap and an accessible Persian `N ستاره` label. Preserve unknown omission and explicit zero values.
- Keep names/rating within a label with wrapping between the name and the complete rating pair. Preserve existing card hotel limits, separators and remaining-option count.
- Use an isolated local app/browser with compact saved Kusadasi records plus Persian, English, mixed and long-name fixtures. Inspect before/after screenshots; verify rendered geometry at 320px, 390px and desktop, light/dark theme, no overflow and no page errors. Never use the operator Chrome or load raw archives.

## Risks / Trade-offs

- Long hotel names need wrap opportunities → allow name wrapping and keep only the count/star indivisible.
- Markup changes could break absent-field behavior → run existing empty-field and date/duration UI checks.
- Browser checks cover local Chrome → retain simple standard HTML/CSS direction isolation; native Telegram webviews are not separately exercised.

## Migration Plan

Publish edits through existing static file serving; verify both running asset checksums and service PID without restart. Reload/reopen is needed for already open pages. Rollback restores the previous JS/CSS. Strictly validate and normally archive after verification.

## Open Questions

None block this scoped correction.
