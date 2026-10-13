## Reproduction and fix

The private Arand execution 9203 returned `price.kind=from`, `original=null`, base `components=[2050000000 IRR,1295 USD]`, and a separate known `45 USD` visa `additional_cost`. The previous generic `money()` read only `original`, so its 390 px card displayed «از» above «نیاز به استعلام» despite the source amounts. The first text-only fix displayed both values but the RTL line wrap visually reversed their order. The final implementation renders each component as its own `<bdi dir="rtl">` in a wrapping RTL flex row on cards/details; plain-text option labels use bidi isolates. Visa stays in a separate «هزینهٔ جدا» line.

The source was rechecked in an owned tab attached to the operator's existing Chrome CDP session on 2026-10-13: `#glance_tour` and the enabled `#information_form` both showed the two per-person base currencies; the primary page displayed the additional visa amount. No booking was submitted and the operator tab remained open.

## Checks

- `node tests/unified_tours_ui.test.cjs` — passed mixed, single, quote-required, malformed, separate-extra and detail-choice formatter assertions.
- A disposable local preview at `http://127.0.0.1:8791/#tours` (private catalog, `ARAND_TOURS_PREVIEW=1`) was inspected at 390 px in light and dark mode. A Kenya card rendered «از» then ۲۰۵٬۰۰۰٬۰۰۰ تومان followed by ۱٬۲۹۵ دلار, with «هزینهٔ جدا: ۴۵ دلار ویزا». Detail showed the same components and no Arand live-quote form. Browser DOM assertions found exactly two ordered price `<bdi dir="rtl">` children on the card and detail, the separate visa text and no live quote section. Screenshots: `var/arand-preview/arand-mixed-card-390-light.png`, `arand-mixed-card-390-dark.png`, `arand-mixed-detail-after-light.png`, `arand-mixed-detail-after-dark.png`. Owned tab closed; operator tab count stayed one.
- `../../.venv/bin/python -m unittest discover -s tests -v` — 456 tests, OK, one skipped (52.528 s). Focused Arand/v2/registry suite — 47 passed.
- `openspec validate show-mixed-currency-tour-prices --strict --no-interactive` — valid. Canonical validation and archive results are recorded after synchronization.

This is a generic UI asset fix. It does not modify the API, pricing math, selection logic, quote controls, deployed service or shared catalog. The in-process backend benchmark and resource bounds for the same private snapshot are in the companion `preview-arand-unified-tours` verification; no browser performance claim is made from screenshots.

Normal validated archive synchronized the modified requirement into `openspec/specs/telegram-tour-browser/spec.md` and moved this change to `openspec/changes/archive/2026-10-13-show-mixed-currency-tour-prices/`. `openspec validate --specs --strict --no-interactive` then passed 28/28 canonical specs.
