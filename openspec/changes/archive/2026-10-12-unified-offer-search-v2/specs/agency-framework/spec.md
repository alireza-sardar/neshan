## ADDED Requirements

### Requirement: Search filter capability manifests
Providers SHALL declare honest evidence levels for origin_city, destination, dates, duration, price, stars, meal_plan, transport and availability, plus live_quote support. Partial capability SHALL NOT fabricate missing offer fields or suppress evidenced values. Per-offer quotation support SHALL require an implemented source configuration.

#### Scenario: Unsupported live quote
- **WHEN** Dalahoo appears in unified search
- **THEN** its capability reports live_quote false and no quote is fabricated

#### Scenario: Partial origin coverage
- **WHEN** only some provider origins resolve to evidenced cities
- **THEN** the provider advertises partial origin_city capability and unresolved offers retain null cities
