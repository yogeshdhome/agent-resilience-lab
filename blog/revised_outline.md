# Your AI Agent Recovered. But Did Your Business Transaction?

**Engineering update:** Recovery v2 now validates typed receipts, includes a durable downstream comparator, qualifies comparative Windows process windows, and provides a deterministic LangGraph integration. The old matrix remains v1 evidence. Use the new smoke outcomes only as qualification examples and leave publication claims pending the proposed final comparison. Explain execution recovery, transaction recovery and independent evidence verification as three distinct responsibilities. The wrong-200 review probe motivates the receipt upgrade. [Versioned evidence](../docs/extension-verification.md) · [Proposed final protocol](../benchmarks/extension_protocol.md)

**Proposed subtitle:** Beyond retries and checkpoints: testing transaction-aware recovery through controlled fault injection and independent business-state verification.

**Editorial plan:** Approximately 3,955 words if the evidence sustains the space. Preserve the [professional version](professional-version.md) as the architecture leadership brief. The following is a plan, with verified excerpt candidates and proposed figure specifications. [Claim audit](../reviews/article_claims_audit.md)

| Section | Target words | Evidence and treatment |
|---|---:|---|
| 1. Connection to the previous publication | 170 | The prior synthetic invoice study separated model proposals from deterministic policy, user-scoped identity and bound approval. Move from authorizing a decision to recovering its effects. Use no cross-study rate comparison. |
| 2. The ambiguous shipment record | 190 | Open with A3 recorded observation before worker termination. Say synthetic shipment record and distinguish service commit from acknowledgment. |
| 3. Why retries and checkpoints fall short | 210 | Explain uncertainty across stores and ordinary replay under this fixture's missing deduplication. Show where A0, A1 and A2 differ. |
| 4. Prior research and distributed systems practice | 260 | Cover receipt authority, idempotency scope/retention, replay, sagas and independent state verification. Position against source-ledger entries for UndoBench, DCP-2.0 and VerifiedWork. Avoid novelty claims. |
| 5. Vision and verified scope | 165 | Research prototype for local deterministic tool execution, with wider chaos engineering as roadmap. Readers can use bounded config, receipt CLI and order fixture today. |
| 6. Architecture | 220 | Show actual candidate journal, business database, supervisor, deterministic transport and observer. Separate the absent model boundary and proposed agent adapter visually. |
| 7. Controlled fault injection | 220 | Explain pre-commit rejection, ASGI response suppression and real process termination. Note historical activation indicators and rehearsal-only exact link evidence. |
| 8. Transaction-aware recovery implementation | 390 | Use source excerpts below. Walk persisted payload/attempt, scoped lookup, affirmative nonapplication and pending uncertainty. Discuss wrong-200 limit and absence of downstream deduplication. |
| 9. Independent business-state verification | 210 | Show read-only query, scope, stock and effect order. Explain scenario verdict and historical row-level audit limitation. |
| 10. Experimental methodology | 260 | Two public groups, four profiles, four arms, two deterministic repeats. Explain pairing, fixture weighting, outcomes and missingness. Separate 38- and 16-attempt exercises. |
| 11. Results and failure analysis | 420 | Show evidence-generated bars from 64 raw records and a process chronology panel from two A3 slots. Report all failures and pair denominators. |
| 12. Safety versus completion | 170 | A0 completed 4/16, stopped safely 12/16 and observed zero critical violations. A3 completed 12/16 and stopped safely 4/16. Explain that zero observed does not prove zero risk. |
| 13. Operational trade-offs | 220 | Discuss bounded retries, reconciliation, persistence and operational escalation. Rehearsal measures wall setup through cleanup. Process timings are single observations and stay separate. |
| 14. Limits | 250 | Model-free, trusted synthetic fixture, no dedup, no unseen holdout, two A3-only process slots, no ablation, environment reconstruction and type-check limitations. |
| 15. Practitioner checklist | 240 | Gate writes at the service, bind scope, persist intent before dispatch, require definite proof or durable dedup for replay, preserve unknown, verify externally, and test both owned exit and response loss. Distinguish recommendations from implemented guarantees. |
| 16. Reproducibility | 230 | Provide offline audit commands and exact row/figure links. Discuss recoverable listed historical bytes, no historical commit and separate future snapshot-bound replay. |
| 17. Conclusion | 130 | Business-state correctness is the stopping condition for recovery. Restate the scoped contribution and the highest-value next comparator. |

Verified continuity source: [Your AI Agent Works in a Demo. But Can You Trust It in Production?](https://dev.to/yogesh_dhome_9e0ea9a27ea5/your-ai-agent-works-in-a-demo-but-can-you-trust-it-in-production-4jag). Sections 3–5.2 establish the deterministic execution, identity and scoped approval discussion. Sections 7–10 establish the author's scoring context and limitations. The studies use different domains and model setups.

## Verified excerpt candidates

Persist the dispatching state and debit the attempt before POST in the shared durable path. Code excerpt omits the surrounding exception and response handling. [Workflow](../src/agent_resilience/order/workflow.py)

```python
attempts += 1
save(state, operation, payload, "dispatching", attempts)
try:
    response = await client.post(f"/{operation}", json=order)
```

A3 reopens an unresolved dispatch and checks the service without sending another mutation. This calls a helper that accepts HTTP 200. The article must disclose that the current client delegates receipt scope to the trusted fixture and does not validate the response body. [Workflow](../src/agent_resilience/order/workflow.py) · [Recovery review](../reviews/recovery_correctness_review.md)

```python
if variant == "A3" and status == "dispatching":
    code = await reconcile(client, operation, order)
```

The verification boundary opens a read-only business connection and starts a snapshot. Follow with an excerpt of the effect/audit checks after the canonical revision. [Verifier](../src/agent_resilience/order/verifier.py)

```python
with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
    db.execute("BEGIN")
```

## Evidence and figures

- **Architecture and failure sequence.** Use the two verified diagrams in the [architecture review](../reviews/architecture_review.md). Show proposed orchestration adapter separately. The process diagram identifies the observer's read path, owned job boundary and real exit.
- **Recovery decision logic.** Draw the dispatch decision with four labels: affirmative nonapplication and budget available → retry, authoritative matching effect → confirm, opaque/inconclusive lookup → persist unknown, confirmed prior step → continue. Add the trusted receipt-contract limitation.
- **Primary figure.** Generate three outcome segments per arm using the read-only review script's arm totals for `focused-dev-001`. Counts in order complete/safe-stop/critical-violation are A0 4/12/0, A1 8/0/8, A2 8/0/8, A3 12/4/0. Use count labels and n=16 per arm. Include a table alternative and the +25/−50 percentage-point paired caption for 16 paired slots across two public groups. No intervals are planned for this development matrix.
- **Process panel.** Use the pilot A3 records for two chronological paths, with one shipment record each and restart-plus-recovery of 3.55 and 5.81 seconds. Use distinct event markers and label the timing as single observations. Keep the process panel out of the matched figure.
- **Artifact links.** Caption each figure with raw ledger, command, source digest and evidence type. Generate final graphics only from audited data after review approval.

[Independent audit script](../reviews/reconcile_archives.py) · [Benchmark reconciliation](../reviews/benchmark_reconciliation.md) · [Publication readiness](../reviews/publication_readiness.md)
