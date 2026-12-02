# Tasks

## Setup
- [x] T001 Pin runtime and test dependencies and verify the CLI on a locked environment.

## P1 — Control and ambiguous outcomes
- [x] T002 Implement strict config and stable fault coordinates. Verify malformed input and repeatability. FR-001/002.
- [x] T003 Implement atomic receipt and independent read-only verification. Verify before/after commit and opaque lookup. FR-003/004.
- [x] T004 Run example configurations through the CLI and document results.

## P2 — Abrupt process loss
- [x] T005 Isolate worker and service. Validate Windows ownership, abrupt exit and descendants. FR-005.
- [x] T006 Join post-commit barrier, abrupt exit, restart and authoritative receipt evidence in one trial. FR-003/005.
