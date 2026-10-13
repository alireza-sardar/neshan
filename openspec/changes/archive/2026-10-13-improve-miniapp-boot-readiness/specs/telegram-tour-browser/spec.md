## ADDED Requirements

### Requirement: First-paint Mini App boot feedback
The Mini App SHALL paint boot feedback without waiting for the Telegram SDK. While Tours is preparing, its tab SHALL retain the label «تورهای سفر», show a busy indicator with `aria-busy` and `aria-disabled`, and remain tappable to open a Tours placeholder with a search-header skeleton, three card skeletons and a polite «در حال آماده‌سازی تورها…» status. Pending Map content SHALL show a light skeleton and «در حال بارگذاری…». Feedback SHALL use semantic theme tokens and respect reduced motion.

#### Scenario: Slow SDK or authentication
- **WHEN** the SDK or authentication is still pending after the initial document paints
- **THEN** visible boot feedback is present and tapping Tours opens its loading panel without requiring authenticated data

### Requirement: Bounded honest boot progress and retry
Boot feedback SHALL report connection, login and Tours-loading stages without fake percentages. Pending boot SHALL add a slow-connection message after 12 seconds and stop its spinner with an error/retry control after 30 seconds or an error. Retry SHALL rerun unfinished boot/gate work on the page, avoid duplicate controllers, and ignore abandoned attempts. A reload SHALL be permitted only when the deferred SDK has prevented app execution.

#### Scenario: Slow connection
- **WHEN** Tours readiness remains pending for 12 seconds
- **THEN** the UI adds «اتصال کند است؛ هنوز در حال تلاش…» while continuing the current attempt

#### Scenario: Timeout and retry
- **WHEN** boot reaches 30 seconds without readiness or fails and the user chooses «تلاش دوباره»
- **THEN** the spinner has stopped, the failure is explained, and a fresh bounded attempt can settle without stale responses overriding it

### Requirement: Independent Tours readiness work
The authenticated ready event SHALL be dispatched immediately after `/api/me` succeeds without awaiting Maps job restoration. V2 asset downloads SHALL overlap while preserving script dependency execution order, and authenticated Tours metadata SHALL be fetched alongside asset loading. Tours SHALL become usable when its metadata is ready without waiting for first search results. Guest, flag-off v1, quotas and private data boundaries SHALL remain intact. The client SHALL expose local performance marks for boot/authentication, assets, metadata, tab usability and first results without telemetry requests.

#### Scenario: Large last Maps job
- **WHEN** an authenticated user has a last Maps job that is slow to restore
- **THEN** Tours initialization proceeds independently and Maps restoration retains its existing ownership guards

#### Scenario: First search still loading
- **WHEN** v2 metadata succeeds while the first search is pending
- **THEN** the Tours controls are usable and result loading remains visible

#### Scenario: Flag off or guest
- **WHEN** v2 is disabled or the user is unauthenticated
- **THEN** the existing v1 or guest view settles without an indefinite boot spinner or unauthorized data access
