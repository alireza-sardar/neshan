# telegram-auth Specification

## Purpose

Authenticate Telegram users and protect private job/tour access and mutations.

## Requirements
### Requirement: Signed Telegram identity
Authentication SHALL verify Telegram initData HMAC, one-hour age, duplicate-field rejection and a signed positive user ID.

#### Scenario: Tampered identity
- **WHEN** a signed payload is modified or a caller supplies only initDataUnsafe
- **THEN** authentication is rejected

#### Scenario: Expired or duplicate field
- **WHEN** initData is older than one hour or contains duplicate fields
- **THEN** no authenticated session is issued

### Requirement: Session protection
Sessions SHALL expire after 12 hours, use random IDs stored hashed and Secure HttpOnly SameSite Strict cookies.

#### Scenario: Session expiry
- **WHEN** a session passes its configured lifetime
- **THEN** protected access requires authentication again

### Requirement: Mutation origin and CSRF
Protected mutations SHALL require the session CSRF token and same-origin browser access.

#### Scenario: Foreign origin
- **WHEN** a valid session posts a search/stop/tour request from another origin
- **THEN** the mutation is rejected

#### Scenario: Missing token
- **WHEN** an authenticated tour/search POST omits its CSRF token
- **THEN** it is rejected without crawl or quota effects

### Requirement: User ownership
Private job, result and stop views SHALL be available only to their authenticated owner.

#### Scenario: Other user job
- **WHEN** a user requests another user's result stream or stop action
- **THEN** access is denied

### Requirement: Guest and secret boundary
Guests SHALL receive the launch/login view without access to crawls or results, and server credentials SHALL never be served as assets or token-bearing errors.

#### Scenario: Guest tour access
- **WHEN** an unauthenticated browser requests tour data
- **THEN** the login requirement is returned

#### Scenario: Bot transport error
- **WHEN** Telegram transport fails with a token-bearing endpoint
- **THEN** the public diagnostic is sanitized

