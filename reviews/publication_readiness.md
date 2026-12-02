# Publication readiness assessment

**Current verdict: READY AFTER COMMIT AND RELEASE TAG**

See the independent review of 2026-12-02 at the end of this file. The earlier closure assessment is retained as history.

## Historical pre-V2 assessment

**Historical verdict: ADDITIONAL ENGINEERING AND BENCHMARKING RECOMMENDED**

The assessment applies to the proposed flagship article. The existing development-only report can be edited as a narrower technical case study. The score is an editorial engineering judgment, not a measurement or a passing threshold.

| Dimension | Score | Basis |
|---|---:|---|
| Evidence integrity | 2.0 / 2 | All three ledgers reconcile, including negative outcomes and distinct process evidence. |
| Comparative coverage | 0.75 / 2 | Two known groups, no idempotent service control, no equivalent process comparison. |
| Technical and AI relevance | 1.25 / 2 | Credible real commit/restart boundary and an independent verifier. Runtime is deterministic and model-free, with a narrow trusted receipt contract. |
| Reproducibility | 1.5 / 2 | Raw results and listed source bytes are reconstructible here. Environment equivalence and current static verification remain open. |
| Editorial readiness | 1.0 / 2 | Revised outline and claims audit are available. Canonical evidence graphics and publication copy still need a final claims review. |
| Total | **6.5 / 10** | Conditional on keeping claims within development scope. |

## Prioritized path to approval

1. Approve preservation of the matching source trees and a fresh snapshot-bound public reproduction run on a qualified host. Keep historical run provenance intact.
2. Approve E1 downstream idempotency and the two-window E2 comparative process subset, with E5 instrumentation and explicit negative tests for receipt authority. Separate these amendments from the archived runs.
3. Revise the canonical article against the new and historical evidence. If retaining only observed development evidence, label the piece as a development case study and remove benchmark-generalization language. Render evidence-generated figures and audit them against raw data.
4. Add one deterministic agent adapter only if the article claims orchestration interoperability. Leave live-model and independently sealed holdout work behind their separate gates.
5. Review the exact manuscript, artifact URLs and release destination before any external publication or remote push.

[Experiments and effort](recommended_experiments.md) · [Claims audit](article_claims_audit.md) · [Revised outline](../blog/revised_outline.md)


## Final closure assessment

The local manuscript and platform package are complete. The architecture decision table, exact code excerpts, action-instance identity constraint, operator guidance, related work, and matched operational measurement are included. Two original benchmark figures are retained and four publication assets are available. The V2 claims audit, reproduction report and release draft are current. [Canonical manuscript](../blog/canonical-publication.md) · [Claims audit](article_claims_audit.md) · [Drafts](../blog/publication/README.md) · [Release package](../docs/release-package.md)

The main result is dependence on the downstream contract. Ordinary bounded retry matched A2 and A3 on the measured outcome counts under qualified durable idempotency. Without deduplication, A2 and A3 had equal process completion counts while their safe stops and critical violations differed. All 256 attempts were re-scored against the frozen evidence. The three local examples and archive analysis were verified separately. [Reconciliation](benchmark_reconciliation.md) · [Reproduction report](reproducibility_audit.md)

Remaining scientific limits are the known deterministic fixture groups, one Windows host, the bundled A3 intervention, absent live-model evaluation and absent independent unseen holdout. Windows Application Control blocked the most recent static checker startup. These limitations are carried in the manuscript or its linked verification record. [Verification limits](reproducibility_audit.md#final-v2-closure-verification)

### Approval gate

1. Confirm the exact publication destinations and public evidence and image URLs. The previous DEV.to article is verified. New account routes and artifact locations are pending. Replace local links with the approved public destinations and check each preview.
2. For GitHub distribution, confirm the public name, license and notices, exact approved artifact list, repository and immutable source reference. This workspace has no configured remote, release tag or public URL.
3. Approve external publication and any Git operations explicitly after reviewing the exact destination-ready package. No publication, push, release or new benchmark execution is authorized by this assessment.

## Independent review, 2026-12-02

A separate review session re-ran the project from a fresh clone and audited code, evidence and documents against AGENTS.md. It was a second pass by the same model family, not an external human review.

**State at review.** Commit `6ec8ca37028ab830ebea50456fe49d491466fd4d` was already pushed to the public repository <https://github.com/yogeshdhome/agent-resilience-lab> on `main`, without a license file. The approval gate above had not yet recorded that push. That commit is byte-identical to the frozen benchmark source.

| Finding | Severity | Resolution |
|---|---|---|
| Git for Windows (`core.autocrlf=true`) rewrote line endings on checkout, breaking every SHA-256 check: 10 test failures and a failed publication audit on a fresh Windows clone. Committed blobs matched all recorded digests. | Blocker | Added `.gitattributes` (`* -text`). A fresh checkout then passed the archive tests, the publication audit and the freeze verification. |
| No license on a public repository. | Blocker | The owner selected MIT on 2026-12-02. Added `LICENSE` and `license = "MIT"` metadata. |
| Readiness, release and reproducibility documents said no commit, remote or public URL existed. | Blocker | Updated here and in the release package. The README was rewritten to state scope, requirements and limits. |
| `mypy src` was documented but never passed after the order crash child was added. A pure-Python mypy 1.17.1 reported five `arg-type` errors in `order/crash_child.py` and one `call-overload` error in the LangGraph adapter. | Blocker | Fixed; mypy 1.17.1 reports no issues in 20 files. Pinned mypy 1.19.1 is still blocked by Windows Application Control on this host. |
| `out-of-stock --idempotency durable` scored a correct, effect-free stop as a violation, because the worker skips its pre-check under durable replay and the verifier required an empty audit. | Bug | The verifier now accepts exactly one authoritative stock rejection with no effects. Eight new parametrized cases and a negative test were added. The frozen benchmark never ran this scenario. |
| The worker's pre-check change under durable replay was not disclosed as part of the contract contrast. | Disclosure | Added to the results report and the canonical and DEV.to articles. |
| The documented crash trial failed closed with harness errors in 3 of 10 fresh runs. Measured child startup and barrier arrival took 4.5–7.3 s against a fixed 10 s deadline. | Bug | Setup and replacement deadlines raised to 30 s (`SETUP_DEADLINE_S`). The frozen run used the old limits. |
| Platform drafts carried 42+ repository-relative links that break off GitHub. | Editorial | 56 links in the external drafts now point to GitHub. Code, evidence and figures are pinned to the executed commit; documents point to `main`. |
| The article omitted close prior work listed in the project's own research ledger. | Editorial | Added SagaLLM, Cordon, Agentic Transaction, AgentChaos, ReliabilityBench and *Exercised, Rarely Recovered*. All six arXiv identifiers were checked against arXiv. |
| Deterministic repetitions could read as independent samples. | Editorial | Distinct-condition counts are now stated in the results report and articles. |

**Scope alignment.** The delivered system is a focused transaction-recovery conformance study. AGENTS.md also lists a generic fault-injection SDK, adapter protocols, model and tool-schema faults, checkpoint-write faults, concurrent workers with fencing, compensation, OpenTelemetry, CI and a Linux process backend; none are implemented. The README now says so. The LangGraph adapter sits in `src/agent_resilience/adapters` rather than `examples/adapters`, but it is optional and imported only with the `agent` extra.

### Remaining approval gate

1. Commit these corrections, then tag the executed-source commit `6ec8ca3` (for example `benchmark-v2-freeze`) and the corrected commit as the release.
2. Decide whether `AGENTS.md`, `KICKOFF.md` and the superseded drafts (`blog/canonical-draft.md`, `blog/canonical-v2.md`, `blog/professional-version.md`, `blog/platform-drafts.md`) stay public. `AGENTS.md` is a member of the frozen source manifest, so keep it if you remove the others.
3. Preview each platform draft before posting. No external publication was performed by the review.
