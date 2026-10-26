## Why

Large dynamic package windows can be collected and normalized with bounded
source memory, yet `TourCatalog.save_bundle()` still duplicates a complete
normalized bundle during validation and persistence. A measured 1,424-hotel
Istanbul window reached 272 MiB VmHWM, which prevents predictable catalog
refresh capacity as agencies and option depth grow.

## What Changes

- Define a transactional, batch-capable catalog persistence path for one
  logical `NormalizedTourBundle` without exposing a partial product.
- Preserve validation, content-versioning, source provenance, search
  projection consistency and rollback semantics while bounding retained batch
  memory.
- Add profiling and regression verification for large dynamic bundles.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tour-catalog`: Persist a logical bundle in bounded batches while retaining
  all-or-nothing publication semantics.

## Impact

Future implementation will affect `travel_crawlers/catalog.py`, base crawler
orchestration and catalog tests. It will require a schema migration for staged
batch membership and a projection compatibility review. This proposal makes no
runtime, schema or API change.
