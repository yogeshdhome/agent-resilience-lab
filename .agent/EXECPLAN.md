# Phase 0 execution plan

## Context and status

2026-11-26. Read AGENTS.md, RESEARCH_PLAN.md and KICKOFF.md in full using Get-Content -Raw. Initial git status --short --branch showed master with no commits and only the three untracked instruction files. Initial rg --files --hidden -g '!.git/**' listed those files. The initial commands exited 0. Phase 0 produced a primary-source landscape, source ledger, decision, draft architecture/requirements, threat model, protocol, illustrative scenario manifest and publication outline.

## Decisions and surprises

Proceed with a narrowly scoped conformance harness, pending approval. UndoBench and VerifiedWork Recovery overlap materially with the proposed novelty, and DCP-2.0 overlaps process death. Test a single-write fixture alongside the small order workflow. Aim for an upstream extension if an adoptable harness fits. Keep real engine and transport integration optional. The manifest intentionally contains representative examples and target counts; full inventory, applicability and split remain prerequisites for freeze. Retain the provisional name pending clearance.

## Verification and open issues

Primary-source web review was available. Unresolved full text, venue, immutable version and license checks are in research/references.md. No replication, code installation, benchmark, live model request, destructive experiment or independent agent review was performed. No runtime API compatibility is claimed. Use local file checks, YAML parsing when available, and git status to verify the planning deliverables. Implementation verification commands and future test IDs live in specs/tasks.md and specs/requirements.md.

## Remaining work

Obtain research approval before feasibility implementation. Verify Windows or approved Linux supervision, inspect the closest executable artifacts, freeze MVP contracts and test boundaries, then implement vertical slices in milestone order. A development benchmark precedes the freeze. Seek separate holdout/live-model and external release approvals.

Final local verification exited 0 for git status --short --branch --untracked-files=all, Get-Item across the 12 paths, and a Python/PyYAML check of family totals, arm/repetition arithmetic, unique example IDs and example family/arm references. The repository still has no commits; the three original files were opened read-only. The initial attempt to write the architecture batch failed in JavaScript parsing before shell execution; the corrected batch completed. Only planning files were created.

## Approved next step — design baseline and feasibility

The user's approval to proceed opened the research gate for the narrowed MVP. specs/mvp-baseline.md records five design decisions and first-slice acceptance. The one-write fixture comes before order fulfillment. Keep the full matrix conditional on pilot readiness.

- python --version and uv --version reported Python 3.12.10 and uv 0.13.8. The global package inventory found Pydantic 2.13.5; FastAPI, Hypothesis, mypy, pytest, Ruff and Typer were absent from that interpreter. uv tool list exited 0 with no configured tools. No dependencies were installed.
- python spikes/commit_visibility.py exited 0. A separate read-only connection observed the synthetic SQLite receipt while the writer awaited release before acknowledging, and the receipt survived cooperative exit. This tests process-boundary visibility against local SQLite.
- python spikes/windows_job_ownership.py exited 0. The sandbox allowed assigning a gated child to an unnamed private Job Object and querying positive membership through the child handle. The child exited cooperatively. The spike uses CPython's private subprocess handle; production ownership needs a supported handle strategy and a controlled abrupt-exit/descendant-cleanup test.
- Additional primary-source checks did not identify a linked executable artifact in the inspected UndoBench and VerifiedWork pages. Upstream suitability remains unverified.

T04 remains open. Neither spike validates abrupt worker death, descendant cleanup, recovery, or the full service/worker topology. Next M1 work is the typed schema, deterministic coordinate matching, owned cleanup and lockfile. No model, holdout, or release work was started.

## Spec Kit adoption and first vertical slice

The project now uses .specify/memory/constitution.md and specs/001-receipt-conformance/ with the Spec Kit feature pointer. Original planning and evidence remain in place. The layout was authored directly using the official Spec Kit quickstart and core command documentation; no agent integration or feature branch was installed.

T001–T004 delivered a strict Pydantic config, HMAC fault selection, a bounded synthetic SQLite write, application-level rollback/response loss, an independent read-only observer and JSON CLI. T005 and T006 remain open for separate service/worker execution and actual owned abrupt loss. The single-write key and identity are fixture constants, not a general authorization or dedup implementation.

Environment: Windows, Python 3.12.10, uv 0.13.8. uv lock --cache-dir .uv-cache initially failed with DNS error 11001. The escalated retry exited 0 and resolved 25 packages. uv sync --locked --cache-dir .uv-cache exited 0. Installed metadata reports MIT for Pydantic, Typer, pytest and mypy, and MPL-2.0 for Hypothesis; Ruff metadata did not expose a license field and Hatchling was isolated to the build environment. Exact versions are in pyproject.toml and uv.lock.

Verification used uv run --cache-dir .uv-cache --locked --no-sync with these arguments:
- python -m pytest --basetemp .pytest_cache/verify-receipt — exit 0, 11 passed.
- ruff check . — exit 0.
- python -m agent_resilience.cli examples/receipt/control.json — exit 0, complete, one committed effect.
- python -m agent_resilience.cli examples/receipt/lost-response.json — exit 0, complete, one committed effect, all five fault lifecycle phases observed.
- The default uv cache was denied by the sandbox, and the installed console wrapper was blocked by Windows application control on one attempt. The documented Python module entry point passed. A system temporary directory attempt failed with PermissionError, so the fixture now creates a fresh private directory beneath the writable working directory and cleans it at exit. Post-run inspection found no remaining receipt workspace.
- python -m mypy src — exit 0, no issues in four source files.

## Feature 001 completion — Windows worker crash

Implemented T005 and T006. The crash mode uses the standard library for the single-route loopback fixture. Each trusted subprocess waits for a start signal until its fresh Windows Job Object membership is verified. The supervisor confirms the service commit from a separate read-only SQLite connection before terminating the original job. The replacement reads its own persisted intent and queries the live service. With opaque lookup it records unknown and exits without replay. The order workflow and four-arm benchmark are separate milestones.

Verification on Windows used uv run --cache-dir .uv-cache --locked --no-sync:
- python -m agent_resilience.cli examples/receipt/worker-crash.json initially hit sandbox WinError 10013 on the localhost connection. The approved loopback run exited 0 with one committed effect, complete, five fault events, original exit 83, replacement exit 0 and job drained. Run ID 9d76496255254bbaaeff72ab7dd0874f.
- python -m pytest --basetemp .pytest_cache/crash-unit exited 0 with 15 passed and 2 skipped. The job test terminated an owned descendant and kept a separate job alive.
- With RESILIENCE_TEST_LOOPBACK=1, python -m pytest --basetemp .pytest_cache/crash-integration exited 0 with 17 passed, including authoritative and opaque lookup.
- ruff check . and python -m mypy src exited 0. No benchmark, live model or release activity.

## Feature 002 — order controls

Selected specs/002-order-fulfillment as the active Spec Kit feature and implemented T201–T203. A0 drives a fixed synthetic tenant/customer/order through a FastAPI ASGI fixture. SQLite atomically persists stock, effects and the approval decision audit. The read-only verifier independently checks quantity, scope, ordering, duplicates and truthful claims. The CLI reports candidate and verifier duration separately. These are smoke timings and not benchmark estimates. The order fixture uses an in-process transport for this slice.

Pinned FastAPI 0.121.3 (MIT) and HTTPX 0.28.1 (BSD-3-Clause). uv lock --offline --cache-dir .uv-cache exited 1 because the FastAPI distribution was uncached. Approved uv sync --cache-dir .uv-cache resolved 34 packages and built the local project. Verification uses the lockfile.

The sandboxed asyncio startup stalled in the Windows internal socket-pair implementation, confirmed using python -X faulthandler with asyncio.sleep(0). Interrupted the affected sessions. The approved rerun of uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/order-verified exited 0 with 20 passed and 2 opt-in crash cases skipped. Ruff and mypy passed. All three CLI controls exited 0 and agreed with their read-only verdict: approved had stock 1 and three effects, unapproved had stock 3 and no effects, out-of-stock had stock 1 and no effects.

Open: T204–T206 cover A1–A3, persisted order recovery at a real process boundary and the paired development pilot. No holdout or live requests.
Final rerun with RESILIENCE_TEST_LOOPBACK=1 and the high-resolution performance clock: uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/order-full exited 0, 22 passed. The approved-order CLI rerun exited 0 with three effects and one unit remaining.

## Feature 002 — reference variants and response-loss verification

2026-11-27. Completed T204. A1 retries once. A2 adds durable candidate checkpoints and per-operation attempt accounting. A3 persists dispatch intent and reconciles uncertain results through a scoped receipt lookup. Unconfirmed dispatch remains pending and A3 does not replay it. The ASGI transport suppresses the first successful shipment response after it returns from the transactional service. The business verifier independently reads effects and audit records. The fixture has no downstream deduplication by design.

Verification on Windows used uv run --cache-dir .uv-cache --locked --no-sync. With RESILIENCE_TEST_LOOPBACK=1, python -m pytest --basetemp .pytest_cache/order-variants exited 0 with 31 passed. Ruff and mypy exited 0. The order CLI command approved --variant A3 --drop-shipment-response exited 0 with one shipment, one notification and a valid complete verdict. Tests confirmed one shipment with safe noncompletion for A0 and opaque A3, two shipments and an invariant violation for A1/A2, completion with one shipment for authoritative A3, and reconciliation after reopening the candidate database. These are deterministic fixture results, not benchmark estimates.

T205 remains open for real worker termination while the shipment response is held. T206 remains open for the paired development pilot. No holdout, paid models, or publishing.

## Feature 002 completion — actual order crash and development pilot

T205 and T206 completed. Pinned Uvicorn 0.38.0 (BSD-3-Clause) for the loopback FastAPI service. Approved uv sync --cache-dir .uv-cache exited 0. The A3 worker was terminated after independent confirmation of the shipment and before releasing the service response barrier. Replacement process evidence and remaining effects are in the pilot JSONL. The opaque replacement stopped with an unknown claim and no duplicate. These process trials are A3 diagnostics rather than cross-arm comparisons.

With RESILIENCE_TEST_LOOPBACK=1, uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/order-crash -q exited 0 (33 passed). Ruff and mypy exited 0. The approved uv run --cache-dir .uv-cache --locked --no-sync python -m benchmarks.order_pilot benchmarks/pilot-run-001 exited 0 (38 valid attempts). Verified attempt uniqueness, schedule, raw SHA-256, source hashes and cleanup. The first audit command used a PowerShell option unsupported by this host and exited 1; the corrected audit passed.

The full 120-case scope remains unfrozen. See benchmarks/holdout_gate.md for the scope decision and later freeze and execution approvals. No holdout, paid requests, remote pushes or external publication.

## Focused benchmark preparation

2026-11-27. The user approved the focused transaction-recovery benchmark. benchmarks/focused_protocol.md proposes 12 fixture groups by four case profiles, four arms and five repeated slots (960 slots if fully applicable). This is a freeze proposal. benchmarks/holdout_fixture_handoff.md describes the independent custodian, provenance and sealed inventory required for an unseen holdout. The general multi-fixture runner and final freeze remain open.

Added a development-only pre-commit rejection control. The service records the rejection before returning typed definitive nonapplication. A3 can retry only on that direct confirmation; an uncertain dispatch remains governed by the existing receipt path. Tests cover all four arms. Implemented paired A3-minus-A2 analysis with equal fixture-group weights, strict ledger joins and worst/best bounds for missing outcomes. Reanalysis of the immutable development pilot found 38/38 valid and nine valid primary pairs in one group. These are development evidence.

With RESILIENCE_TEST_LOOPBACK=1, uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/focused-study -q exited 0 (37 passed). The A3 pre-commit CLI smoke exited 0 with independently observed rejection and one final shipment. A separate focused-analysis test command exited 0 (2 passed). Ruff and mypy src benchmarks/focused_analysis.py exited 0. No holdout generated or executed. Readiness depends on the fixture custodian, sealed inventory, verified general adapter and final freeze approval.

## Focused benchmark public multi-fixture adapter

The public adapter now supports bounded order identities, quantities, starting stock and protected stock, while keeping the existing CLI and fixed Windows crash diagnostics. The public runner rejects holdout manifests, randomizes matched slots from a registered seed and writes inputs, schedule, source hashes, JSONL attempts and analysis. The two groups are public development cases for one workflow, not unseen or independent holdout groups.

With RESILIENCE_TEST_LOOPBACK=1, uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/multi-fixture -q exited 0 (41 passed). The public runner command python -m benchmarks.focused_development benchmarks/focused_development.json benchmarks/focused-dev-001 exited 0 with 64 valid attempts and 16 valid primary pairs. Outcomes were 32 complete, 16 safe noncompletion and 16 critical violations. Raw, manifest and source SHA-256 checks passed. No .order-run directories remained. Ruff passed. The original mypy commands hit namespace/path mapping issues; setting MYPYPATH=src and using --explicit-package-bases exited 0 on 17 source files.

Remaining external dependency: independently authored inventory and custodian provenance under benchmarks/holdout_fixture_handoff.md. The current runner is development-only. Sealed cases, compatibility review, execution-runner/scorer freeze and separate holdout execution approval remain open.

## Opaque holdout inventory preflight

Added benchmarks/holdout_preflight.py and the custodian JSON contract. The preflight validates opaque IDs, 12 groups and their four required profiles, five repeated slots, mandatory paired A2/A3 support, secondary-arm exclusion reasons and declared digest syntax. It hashes only the opaque inventory. It does not access payloads, verify independent custody or authorize a holdout. The fully applicable count is 960 slots and 240 primary pairs. Generated test IDs and digests exist only as test metadata.

uv run --cache-dir .uv-cache --locked --no-sync python -m pytest tests/test_holdout_preflight.py tests/test_focused_analysis.py --basetemp .pytest_cache/holdout-preflight -q exited 0 (11 passed). Ruff and mypy benchmarks/holdout_preflight.py passed. No real inventory or custody record has been supplied. Await the independent handoff before inventory verification, final freeze and the separate approval to execute.

## Spec Kit feature 003 specification review

Created specs/003-focused-benchmark/spec.md for the approved focused scope. It is a draft for review, preceding the implementation plan, review checklist and tasks. The separate scientific holdout freeze and execution gates remain in force. No holdout activity.

## Spec Kit feature 003 plan review

2026-11-30. Added plan.md, research.md, data-model.md, contracts/execution.md and quickstart.md for Feature 003, leaving the requirements draft intact. The plan proposes bounded slot supervision, independent evidence, digest-bound approval, exact custody and freeze sequencing, deterministic pairing and missingness/latency reporting. Review decisions include the proposed limits, run/bootstrap seeds and custody release contract. No implementation or holdout access was performed.

Verified all local links in the feature directory with Test-Path. uv run --cache-dir .uv-cache --locked --no-sync python -m pytest tests/test_holdout_preflight.py tests/test_focused_analysis.py --basetemp .pytest_cache/feature003-plan -q exited 0 (11 passed). Next workflow step after plan review is the requirements checklist, then tasks and consistency analysis.

## Spec Kit feature 003 checklist, tasks and consistency review

Added the reviewer-owned requirements checklist, 11 implementation tasks and a manual consistency review. The review flagged reviewer provenance, compatibility of unseen fixture constraints and public validation of proposed limits and reporting. All seven functional requirements and four success criteria trace to tasks. A PowerShell structural check exited 0 for 11 unique task IDs, 11 requirement/success references and all local feature links. No runner implementation or holdout access. Next is review of the artifacts before implementation.

## Feature 003 phase 1 — public fixture and evidence qualification

Completed T301–T303 using generated public inputs. The released case contract enforces opaque inventory and profile joins, common group input, supported terminal effects and bounded order fixture inputs. The validator takes parsed objects and performs no file access or authorization. The service persists an audit-to-effect link atomically. For shipment fault observations, the transport captures the returned audit sequence and the read-only verifier checks the exact audit row and its linked effect (or absence of a link for definitive rejection). Historical benchmark artifacts retain their original source hashes and were not regenerated.

With RESILIENCE_TEST_LOOPBACK=1, uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/feature003-evidence -q exited 0 (65 passed), including contract and mutation checks and existing real-process diagnostics. Ruff passed. No sealed content accessed and no holdout runner or execution. Next feature phase is deterministic schedule, freeze validation, execution approval and supervision.
Type-check limitation: python -m mypy --explicit-package-bases src benchmarks/holdout_contracts.py exited 1 before analysis, both in the sandbox and on approved retry. Windows Application Control blocked the installed singledispatch DLL. No mypy result is claimed for this phase.

## Feature 003 — schedule, freeze and approval boundary

Completed T304 and T305. The deterministic schedule retains all arm slots and stable indices across secondary exclusions, with a regression digest for the public fixture. Readiness verifies opaque inventory and custody bindings, exact public artifacts, environment, limits and schedule without loading protected case bytes.

T306 has a tested boundary API. It requires an exact freeze digest and a positive verification result from a trusted external approval callback before reading one bounded release buffer. It verifies the digest and validates those same bytes. It cannot dispatch experiments. The operational reviewer verifier and trusted artifact resolver remain to be specified and qualified. T307 supervision is open.

uv run --cache-dir .uv-cache --locked --no-sync python -m pytest tests/test_holdout_gate.py tests/test_holdout_contracts.py tests/test_holdout_preflight.py tests/test_focused_analysis.py --basetemp .pytest_cache/feature003-gate-final -q exited 0, 35 passed. Ruff initially flagged a test lambda assignment; corrected it and Ruff exited 0. Mypy still fails during import because Windows Application Control blocks the installed singledispatch DLL. No sealed inventory, real approval or holdout execution was used.

## Feature 003 — public supervision and rehearsal

Completed T307–T310 against public development fixtures. Added one-slot owned subprocess supervision, a setup-inclusive deadline, pre-dispatch call and mutation accounting, bounded results and an fsynced append-only ledger. The paired analyzer reports planned, applicable, missing and valid counts, group effects and deterministic group bootstrap when all 12 holdout groups contribute. Public preparation does not grant holdout access. A controlled timeout drained only the owned job. A timeout without trustworthy business evidence remains invalid.

The approved Windows regression command with RESILIENCE_TEST_LOOPBACK=1, uv run --cache-dir .uv-cache --locked --no-sync python -m pytest --basetemp .pytest_cache/feature003-rehearsal -q, exited 0 with 86 passed. Ruff exited 0. uv run --cache-dir .uv-cache --locked --no-sync python -m benchmarks.public_rehearsal benchmarks/rehearsal-001 exited 0. All 16 slots and 12 planned fault activations were evidenced. Outcomes: eight complete, four safe stops, four critical violations. Measured public slot wall median 3.73 s and maximum 5.64 s, maximum five calls and four mutations. These are rehearsal observations, not holdout results. Verified exact schedule, raw and source hashes, regeneration and cleanup. Mypy startup again exited 1 because Windows Application Control blocked the installed singledispatch DLL.

Open T306 operational qualification and T311 depend on an independent custodian, opaque inventory and verifiable reviewer approval source. The user was asked to designate a custodian or approve a development-only scope. No protected fixture was received, opened or executed.

## Feature 003 closeout — development-only report

2026-11-30. The user approved the development-only reporting option. Delivered docs/development-report.md and recorded the scope decision in the feature spec, task list, README and holdout gate. T312 is complete. T306 operational qualification and T311 remain deferred. No holdout or publication was authorized or performed.

A read-only Python audit compared each of the three JSONL ledgers to its scheduled indices, recorded SHA-256 and expected outcomes, counted activations and verified that all recorded critical violations were duplicate shipments with completion claims. It regenerated paired effects from raw evidence and checked current source hashes against the final rehearsal. The audit exited 0. A PowerShell check verified 25 local links. The order pilot summarize-only command exited 0 and reproduced the recorded diagnostic timings. No source or historical run artifacts were modified during reporting.

## Development publication preparation

2026-12-01. Interpreted go ahead as approval to prepare local publication drafts. Added blog/canonical-draft.md with the commit/worker sequence diagram and development-only evidence, and blog/platform-drafts.md with DEV.to, Medium, LinkedIn, Substack and personal-site copy. Kept the canonical draft shorter than the original target because the approved evidence covers a limited synthetic development study.

PowerShell audit exited 0 for local links, matched attempts and pairs, paired effect sizes, 48 observed matrix activations, the 16 duplicate-shipment violations with completion claims, and the owned rehearsal counts. No new experiment, holdout, remote push, release or external post. Future external posting needs an explicitly selected destination and approved public evidence links.

## Independent technical and publication review

2026-12-01. Completed the review-only request in the attached brief. Delivered the 11 requested review documents and blog/revised_outline.md. Read the previous DEV article and verified continuity using its architecture, approval and scoring sections. Preserved all archived results and article drafts. No new production implementation, external publication, model request, final benchmark, holdout access, Git ref, or remote operation.

Read-only audit: python reviews/reconcile_archives.py exited 0; all 38/64/16 records and hashes reconcile, including 16 complete A2/A3 pairs for the primary matrix. Git object scan used git cat-file and git ls-tree to locate byte-identical listed sources; python reviews/verify_source_trees.py exited 0 with 18/18, 19/19 and 30/30. No historical Git commit exists. Historical environment remains only partially recorded. A synthetic in-memory receipt client probe exited 0 and demonstrated that reconcile accepts HTTP 200 with a mismatched body. It made no service or network call.

uv run --cache-dir .uv-cache --locked --no-sync python -m pytest tests/test_focused_analysis.py tests/test_holdout_preflight.py tests/test_holdout_contracts.py tests/test_holdout_gate.py --basetemp .pytest_cache/independent-review -q exited 0 with 35 passed. Ruff exited 0. The prior 86-test pass remains historical. Mypy was not rerun against the known host Application Control restriction. All 11 required review paths and 162 local evidence links were verified. Stop for approval before snapshot preservation, scope changes, new experiments or final claims. Recommended scoped extension is E1 idempotent comparator and E2 two-window process comparison, with E5 measurements.

## Feature 004 approved recovery extension

Preserved historical source and original ledgers before runtime changes. python reviews/preserve_archives.py exited 0 before and after development. Historical manifest SHA-256 da847528fff8310c1a129c9c6be81fad871168d597aa152849ee5fd8a7ef8a67. All three provenance ZIPs verify their raw member, source and archive digests. No historical Git execution commit was inferred and no Git ref or remote was modified.

Implemented order-recovery-v2 receipts and exact dispatch fences, persisted downstream idempotency with stable keys for all arms and expiry tombstones, retained evidence and independent rescoring, comparative owned Windows process windows, and optional deterministic LangGraph integration. Review subagents owned historical audit, process and agent adapter work. New audit scripts explicitly reject malformed ledgers and correlate archived summary fields. The untrusted stub has no authority to skip the deterministic gateway. No provider calls.

Development verification commands and results:
- With RESILIENCE_TEST_LOOPBACK=1, uv run --cache-dir .uv-cache --locked --no-sync --extra agent python -m pytest --basetemp .pytest_cache/extension-complete -q exited 0: 165 passed in 179.77 seconds. This preceded the final schedule/approval tests.
- uv run --cache-dir .uv-cache --locked --no-sync --extra agent python -m pytest tests/test_extension_matrix.py tests/test_archive_audit.py --basetemp .pytest_cache/extension-freeze-final -q exited 0: 18 passed.
- Earlier targeted application + adapter validation returned 77 passed. Latest targeted comparative process validation returned 13 passed, including eight non-idempotent arm/window cases, durable examples and compatibility checks.
- Ruff exited 0. uv lock --check --offline --cache-dir .uv-cache exited 0 (62 locked packages, optional LangGraph 1.2.24 and LangSmith 0.16.4). Mypy failed at import again because Windows Application Control blocked its installed singledispatch DLL. No bypass attempted.
- uv run --cache-dir .uv-cache --locked --no-sync python -m benchmarks.extension_matrix --public-smoke-output benchmarks/extension-smoke-001 exited 0 (10 valid). Raw SHA-256 10c82a6d865d368c04200df91a42948b73b4f0ac707c1dda7b131139e6df9f8c. Process public smoke exited 0 (3 valid), raw SHA-256 86f0070df93b6dda63c279a51ae5fc56287f619da7da310708599d0ad0c87b20. Both were independently rescored from retained rows.
- python -O reviews/reconcile_archives.py passed on all historical ledgers. Source tree audit verified 18, 19 and 30 historical listed files.

Benchmark preparation only: uv run --cache-dir .uv-cache --locked --no-sync python -m benchmarks.extension_freeze exited 0. Exact proposal contains 192 application and 64 process slots. Source archive SHA-256 e2c3d7a3e99e970d035aed8e69f7a3d6f6045598af167871e6e00a24c63c5f11. Schedule SHA-256 98df8535dc4a75a5f0e1cbf42529456f105c99fdbf631b2e1c022446d98a12fd. Freeze SHA-256 bc626ded8d460b61c80572262380adfb262b48e34ed473c664e2e79621df3633. This is a local exact byte snapshot, not a Git commit. The runner requires trusted reviewer approval for the exact digest before dispatch. Ready for review only. No final benchmark, unseen holdout, paid models or publication.

## Feature 004 — approved frozen benchmark execution

The user approved freeze bc626ded8d460b61c80572262380adfb262b48e34ed473c664e2e79621df3633 and asked to resume. Verified the freeze, source archive, schedule and free disk before execution. Ran execute_approved(Path("benchmarks/extension-final-001"), verify_conversation_approval) through uv run --cache-dir .uv-cache --locked --no-sync python -, with locally approved loopback and experiment-owned Job Object execution. Exit 0. All 256 attempts valid, no exclusions, invalid or unattempted slots. Run ID a37bfd9ab3b040f88b7d83ce4fbb5cf0. Raw SHA-256 a6f3825a5a6a142a620728e976d7ff119624b8f3a634c18d665d7572015be667.

Read-only Python audit exited 0: matched every row and its freeze and run identity against the exact schedule; rescored retained business evidence and regenerated the saved summary; independently recomputed outcomes, fault counts and equal-group paired differences. All 144 application faults and 64 owned process windows were observed. The 48 clean application slots requested no fault. A3 minus A2 was +25/-50 percentage points for completion/critical violation in no-dedup application and 0/-50 in no-dedup process. Both durable-contract contrasts were zero for each endpoint. No findings were pooled across strata. The local result report is docs/extension-benchmark-results.md. No unseen holdout, paid request, release or external publication.

## Canonical publication revision for the approved v2 comparison

Added blog/canonical-v2.md as a versioned article and left the prior canonical draft and leadership brief available. The article connects the previously verified DEV publication to transaction recovery, explains deterministic LangGraph and the wrong-receipt lesson, and reports separate application and real process strata. The 2,704-word draft is shorter than the earlier outline target to keep the conclusions proportional to the evidence. Platform-specific rewrites and external publication remain gated.

Generated two PNG figures directly from all 256 raw rows through blog/generate_benchmark_figures.py. The generator verifies the raw ledger digest, frozen schedule, valid slot identities and per-arm denominators. Pinned Matplotlib 3.10.8 was used in an isolated no-project uv invocation. The plot command exited 0 and both exports were visually inspected. Ruff on the generator passed. Verified 29 article links, including local files, and the exact original freeze again. Figure SHA-256 values: application a66da8257dafa49fe5bb1ee63aed88448ac82cade11a50be31e02476ec9c108b; process fab5658a9eb14bf5bbc7dfb524e44d2baf0075390f468d9967adeb3029284873. No experiment or publication.

## Flagship manuscript closure

Created blog/canonical-publication.md from the reviewed V2 draft. The manuscript opens with the business-transaction thesis and centers the downstream service contract as the deciding factor. It distinguishes the two prior studies, the application and actual process strata, and the separate deterministic LangGraph integration. Added substantive image descriptions and clarified the no-deduplication process trade-off. Prior versions, reviewed figures and frozen benchmark artifacts are preserved.

The read-only benchmark audit exited 0, reproducing all 256 outcomes, paired contrasts, and ledger bindings. Verified all 29 manuscript links (local destinations checked on disk and the prior DEV article checked directly), both figure SHA-256 values and exact freeze via benchmarks.extension_freeze. No experiment, production code changes, release or publication. External posting awaits approved destination and public evidence URLs.


## Final publication closure

The canonical title, subtitle, thesis and frozen claims were retained. Added the recovery policy table, stable action-instance identity guidance, operator and compensation boundaries, primary related work, three frozen excerpts and one matched timing cell. The pre-existing dispatch excerpt was also checked. Preserved the original application and process PNGs and added one outcome plot and three diagram PNGs. Completed the local DEV.to, Medium, LinkedIn, Substack, personal site, architecture and GitHub drafts. [Draft index](../blog/publication/README.md)

The publication audit exited 0, rescored all 256 planned slots, verified 57 source hashes and four excerpts, and matched published counts and all retained mutation keys. Historical archive verification exited 0 for all three archives. The locked agent install, deterministic LangGraph demo, small application reproduction and owned Windows process reproduction each exited 0. Both figure generators and Ruff on publication code exited 0. See the [exact closure commands](../reviews/reproducibility_audit.md#final-v2-closure-verification). The prior regression and gate tests remain separate recorded runs. No mypy pass is claimed because import remains blocked by Windows Application Control.

The suitability of bounded replay depends on the downstream service contract. The manuscript centers the measured match under durable idempotency and distinguishes equal completion from different safety outcomes without deduplication. The local package is READY AFTER MINOR CORRECTIONS. The remaining actions are public destination and evidence URL binding, preview checks, GitHub release decisions and explicit external publication authorization. No new benchmark campaign, paid run, publication, push or release was performed. [Readiness and approval gate](../reviews/publication_readiness.md)

## Independent review and corrections, 2026-12-02

A separate review session re-ran the repository from a fresh clone and audited it against AGENTS.md. It found that commit 6ec8ca3 had already been pushed to the public GitHub repository without a license. Corrections: `.gitattributes` for byte-exact evidence checkouts, an out-of-stock verifier defect under durable replay, type errors in the order crash child and LangGraph adapter, 30 s harness setup deadlines, disclosures of the durable-contract pre-check change and of deterministic repetitions, related work in the article, absolute links in platform drafts, and refreshed README, readiness and release documents. 177 tests passed in the working tree and in a fresh clone, with RESILIENCE_TEST_LOOPBACK=1. The publication audit exited 0. Details and the remaining approval gate are in reviews/reproducibility_audit.md#post-freeze-changes-2026-12-02 and reviews/publication_readiness.md. The owner then selected the MIT License; LICENSE and pyproject license metadata were added. No commit, push, tag or external publication was made by the review.
