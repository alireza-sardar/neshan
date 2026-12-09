## ADDED Requirements

### Requirement: Flight-and-room stock qualification
For an agency package that combines flight and hotel inventory, current eligibility SHALL require a fresh completed source result, a numeric source
price, an enabled source booking action, positive source seats on every selected
flight leg, and no explicit source sold-out or offline-reservation signal. A
source field whose zero value is evidenced as an untracked supplier inventory
count SHALL remain publishable with an availability-confirmation note rather
than being treated as sold out. Rejected rows SHALL remain in the archive with
the source-specific reason.

#### Scenario: Hotel stock without a return seat
- **WHEN** a result has a positive room count but a selected return flight has no positive seat count
- **THEN** that result is retained as rejected and is not published as current

#### Scenario: Supplier room count is zero but booking is enabled
- **WHEN** the finished source result has a numeric price, positive selected flight seats, an enabled source booking action, no explicit sold-out signal, and `remainRoom=0`
- **THEN** the provider publishes the offer with the note `تعداد اتاق اعلام نشده — موجودی در سایت تأیید شود` and does not label it sold out

#### Scenario: Explicit offline or sold-out reservation
- **WHEN** the source marks a room offline or its reservation state is explicitly sold out
- **THEN** the provider retains the row as rejected with its source-specific reason and does not publish it as current
