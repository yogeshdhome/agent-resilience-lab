# Design and decisions

1. Preserve historical listed source and evidence as content-addressed local ZIPs, with no changes to Git refs or archived runs.
2. Introduce `order-recovery-v2`. A typed receipt binds service, operation, tenant/order key, full canonical order fingerprint, per-dispatch correlation, audit and effect identifiers, outcome and service consistency contract. The trusted fixture is a closed local boundary. Full technical details are in the [evidence contract](../../docs/recovery-evidence-v2.md).
3. Keep the original downstream profile. In the durable profile, store the exact receipt and key with the effect in one SQLite transaction. All arms compute the same logical key. Duplicate requests return the original effect while the replay horizon is open. Retain a tombstone after observed expiry for this fixture lifetime.
4. Use deterministic barriers and Windows Job Object controls in the comparative process runner. The pre-dispatch barrier pauses after durable dispatching state is saved and before HTTP dispatch. The post-commit barrier confirms the effect from business state before an owned exit. [Process design](../../docs/process-comparison.md)
5. Keep LangGraph and LangSmith behind an optional extra. The graph produces typed proposals with tracing disabled. The deterministic A3 workflow and service retain write authority. [Adapter example](../../examples/adapters/README.md)
6. Record elapsed timing in distinct layers. Use stored structured business and candidate data for reanalysis rather than assuming an online scorer's flags are sufficient.
7. Compile the proposed final public matrix without providing an authorized final dispatcher. Publish no external artifacts. See the [proposed protocol](../../benchmarks/extension_protocol.md).
