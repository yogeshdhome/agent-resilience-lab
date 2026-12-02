# Implementation plan

## Constitution check

Fixed synthetic identities, fresh temporary stores, bounded dispatch and no configurable network targets define slice 1. Separate observer and candidate lookup paths. Capture before/after-commit evidence. Request separate approval before holdout or live inference.

## Structure

- src/agent_resilience/model.py — configuration and event coordinates.
- src/agent_resilience/receipt.py — fixture, candidate, fault controller and observer.
- src/agent_resilience/cli.py — run a local JSON configuration.
- tests/ — contract and local integration checks.
- examples/receipt/ — executable controls.

Slice 1 uses application-level loss and isolated SQLite connections in one process. Slice 2 uses a standard-library loopback HTTP fixture to exercise a real process boundary without adding dependencies. The fixture is limited to one write. Adopting FastAPI for the order service belongs to the order feature. The crash runner verifies private Windows Job Object membership before releasing either child role and confirms job drainage after termination. The order workflow and A0–A3 comparison follow under their own numbered feature. See [design baseline](../mvp-baseline.md) and [original milestones](../tasks.md).
