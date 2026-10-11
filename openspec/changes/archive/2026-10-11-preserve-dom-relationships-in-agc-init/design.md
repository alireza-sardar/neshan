## Context

The verified Tahagasht defect flattened a multi-hotel source card into one hotel and failed a concatenated-name price join. The existing AGC Init skill requests source associations but does not explain preserving DOM ownership before flattening. The archived hotel association fix supplies the concrete motivating case.

## Goals / Non-Goals

Make relationship preservation explicit for new agency collectors that digest HTML or rendered DOM. Keep the change confined to onboarding guidance and its canonical contract. Runtime/schema/data/UI behavior, skill invocation metadata and parent AGC transport/resource policies are preserved.

## Decisions

Add one concise section between source investigation and transport design. It applies conditionally to DOM-based extraction, including HTML from HTTP requests, without requiring browser automation for production collection. Cover meaningful source boundaries, nested members/shared rates, table/header/span/reference scope, captured group/member identity, original order/provenance, repeated labels, unknowns and persistence through consumers. Avoid a fixed selector/schema or treating every closest div as an owner.

Use the hotel combination example to clarify general ownership. Do not prescribe Tahagasht classes, counts or APIs for new providers. Extend acceptance to complete memberships and relationship regressions; source display order does not independently prove itinerary chronology. Keep the section in SKILL.md because all DOM-based onboarding needs it; no additional reference/script is warranted.

Validate frontmatter with skill-creator's validator, manually review guidance against the four delta scenarios, resolve local Markdown references, check the diff and strictly validate/archive OpenSpec. Documentation-only work requires no new live source probe, benchmark, service restart or implementation tests.

## Risks / Trade-offs

- Overgeneralizing one source markup → semantic boundary criteria and explicit references, with the actual source as authority.
- Flattening before normalization → require relationship identity in the raw observations and consumers.
- Cosmetic DOM reorder treated as travel order → explicitly require source evidence for itinerary chronology.
- Instructions mistaken for runtime enforcement → record this as onboarding guidance, not a retrospective provider compliance audit.

## Migration Plan

Edit the existing project-owned skill in place; future new-provider work reads it. Normal validated archive synchronizes the contract. Revert the documentation commit to roll back guidance; no data migration or deployment is required.

## Open Questions

None.
