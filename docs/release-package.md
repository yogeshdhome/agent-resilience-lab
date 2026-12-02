# GitHub release package draft

## Release description

AgentResilience Lab is a local research prototype for testing how tool-using agents recover synthetic fulfillment transactions after failed writes and worker termination. The V2 package includes four deterministic recovery policies, two downstream service contracts, a read-only business-state verifier and an optional deterministic LangGraph example.

The frozen public-fixture study retained 192 application attempts and 64 actual owned-worker termination trials. With the qualified durable idempotency contract, bounded retry and the two durable policies each completed 24 of 24 application attempts and eight of eight process trials, with zero observed critical violations. Without deduplication, A2 and A3 each completed four of eight process trials. A2 also recorded four critical violations, while A3 recorded four safe stops. The benchmark covers known fixtures on one Windows host. [Benchmark report](extension-benchmark-results.md)

## Reproduction and artifact layout

| Artifact | Local location |
|---|---|
| Installation and examples | [Repository README](../README.md) and [verified commands](../reviews/reproducibility_audit.md) |
| Frozen source and schedule | [Freeze manifest](../provenance/extension-v2/freeze.json) |
| Run identity, raw attempts and analysis | [Run metadata](../benchmarks/extension-final-001/run.json), [JSONL](../benchmarks/extension-final-001/attempts.jsonl) and [summary](../benchmarks/extension-final-001/summary.json) |
| Figure reproduction | [Original benchmark figures](../blog/generate_benchmark_figures.py) and [closure assets](../blog/generate_closure_assets.py) |
| Publication figures | [Application outcomes](../blog/figures/recovery-v2-application.png), [process outcomes](../blog/figures/recovery-v2-process.png), [crash windows](../blog/figures/recovery-v2-crash-windows.png), [recovery responsibilities](../blog/figures/recovery-responsibilities.png), [architecture](../blog/figures/recovery-architecture.png) and [crash sequence](../blog/figures/recovery-crash-sequence.png) |
| Audit trail | [Benchmark reconciliation](../reviews/benchmark_reconciliation.md), [technical claim boundaries](../reviews/article_claims_audit.md) and [historical evidence manifest](../provenance/historical-v1/manifest.json) |

Before creating any public package, review the exact distributable file list, license and notices, public name, selected immutable source reference and public artifact locations. Review environment metadata and synthetic raw records for material that should remain local. Use the frozen hashes to verify whatever original artifacts are authorized for distribution. Keep caches, virtual environments and transient run directories outside the package. The repository is public at <https://github.com/yogeshdhome/agent-resilience-lab>; commit `6ec8ca37028ab830ebea50456fe49d491466fd4d` is byte-identical to the frozen benchmark source. The code is released under the MIT License. A release tag and release are still pending. The pinned mypy 1.19.1 cannot start on the reference host; a pure-Python mypy 1.17.1 passes on the corrected source. [Release gate](../reviews/publication_readiness.md)
