## Context

Maps discovery and the shared tour catalog serve different tasks in one project. Present their inputs and outputs before the implementation details.

## Decisions

- Use one GitHub Mermaid flow per workflow. Put setup, commands, and maintenance detail in the operator reference.
- Serve both real Mini App tabs on loopback with the existing app factory. Use temporary state, a synthetic session, a synthetic Maps search function, and locally seeded normalized tour choices. Exclude provider requests and external browser resources from the demo.
- Verify the paths a visitor will use through HTTP tests and check README links. Capture a live browser view only if the existing operator CDP session is available.

## Boundaries

Preserve production interfaces, authentication, source collection, and catalog behavior. Use invented demo business data, hotels, dates, prices and sample sources. Do not include private runtime data or change repository visibility.
