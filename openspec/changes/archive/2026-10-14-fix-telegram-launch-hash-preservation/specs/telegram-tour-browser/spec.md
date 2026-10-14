## ADDED Requirements

### Requirement: Preserve Telegram launch parameters before SDK initialization
Application scripts MUST preserve the opaque Telegram launch fragment without rewriting `location.hash` or replacing its history entry before the Telegram SDK has read its launch parameters. Early boot rendering and interaction SHALL remain usable without consuming, logging or exposing those parameters. Normal Map/Tours filter hashes SHALL continue to work after SDK initialization.

#### Scenario: Initial boot precedes the deferred SDK
- **WHEN** the boot shell renders before the SDK with `tgWebAppData` and other Telegram launch parameters in the fragment
- **THEN** it SHALL retain the fragment exactly and perform no history replacement that removes launch parameters

#### Scenario: Pending boot interaction and retry
- **WHEN** the user switches pending tabs, boot stages change, or timeout and retry occur while Telegram launch parameters remain in the fragment
- **THEN** the shell SHALL update its UI without rewriting that fragment

#### Scenario: Signed fresh launch authenticates the unified UI
- **WHEN** an authorized deploy verification opens the deployed app with a valid signed Telegram launch fragment in a fresh owned browser context and unified Tours is enabled
- **THEN** the real SDK SHALL supply nonempty initData, normal session login SHALL succeed, the guest state SHALL be hidden and unified Tours SHALL render current results
- **AND** verification SHALL not pre-seed authentication, replace the SDK, expose signed parameters or touch operator-owned tabs

#### Scenario: Normal navigation retains filter state
- **WHEN** Map/Tours navigation uses an ordinary application fragment after SDK initialization
- **THEN** the existing tab and shared Tours filter-hash behavior SHALL remain unchanged
