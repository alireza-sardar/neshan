# Verification

- `.venv/bin/python -m unittest tests.test_portfolio_demo tests.test_unified_tours_preview_server tests.test_unified_tours_v2 -v` passed 44 tests. The demo tests cover the actual loopback HTTP routes for starting and sorting a synthetic Maps job, finding a destination, opening tour detail, narrowing dates, and viewing an itinerary. They also verify the demo banner, local content policy, session boundary, and disabled quote and login routes.
- `.venv/bin/python -m unittest discover -s tests -v` ran 624 tests in 35.580 seconds, with 623 passes and one skip.
- Checked 10 local README links and 19 operator-guide links against the checkout or tracked paths. Two tracked skill paths had pre-existing local deletions. The new README links resolve in the working tree.
- The existing operator CDP port had no listener, so browser visual review was unavailable. HTTP tests do not verify screenshots or GitHub Mermaid rendering. The demo uses synthetic values throughout.
- A tracked-filename check found no common credential or runtime-artifact filenames and no top-level license. A full release audit of tracked content, third-party fixtures and Git history remains pending. Repository visibility stayed private.
- The strict change validation and archive use the identical Persian responsive-interface requirement as a preservation delta.
