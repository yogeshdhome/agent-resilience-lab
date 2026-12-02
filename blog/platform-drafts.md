# Platform drafts for the transaction recovery article

These are local editorial drafts. Before any external post, replace repository-relative links with approved public destinations.

## DEV.to

### Testing an agent after a shipment commits and its response disappears

A shipment commit and a worker checkpoint can fall on opposite sides of a failure. In our synthetic order test, the service wrote the shipment and then the agent lost the response. We exercised four variants, from a single-attempt baseline through bounded retry, checkpoints, and persisted intent with reconciliation.

Here is the first question to test: can the worker distinguish a definitive write rejection from an ambiguous outcome? When authority was available, the reconciler found the first shipment and continued. When the service exposed no authoritative lookup, the worker stopped with an unknown result and one shipment. Ordinary retry duplicated the shipment in both response-loss profiles, including with a durable checkpoint.

The test checks SQLite business state and authorization through a read-only verifier. The worker claim is also scored, which exposed attempts that reported success with two shipments. The 64-attempt matrix used two public synthetic groups. A separate Windows test terminated an owned worker after observing the service commit.

Recompute the paired analysis from the existing JSONL ledger with `uv run --locked python -m benchmarks.focused_analysis benchmarks/focused-dev-001`. [Canonical article](canonical-draft.md) · [Development report](../docs/development-report.md)

## Medium

### The shipment existed before the agent knew it

We terminated a synthetic fulfillment worker in the gap between a shipment commit and its response. The replacement could resume the workflow, but it still had to establish whether the shipment already existed. When the service offered an authoritative receipt, it finished the order. When the service could not answer, it reported uncertainty and left one shipment.

That distinction matters because a checkpoint represents the worker's progress. The shipment belongs to the service. In our in-process development tests, retries duplicated shipments when a committed response was lost, even when the worker saved durable checkpoints. The independent verifier observed two shipments in runs that reported completion.

The experiment represents two public synthetic fixture groups without downstream deduplication. The actual process tests were A3-only diagnostics. Both are useful for tracing a failure from dispatch to end state. [Canonical article](canonical-draft.md) · [Business evidence](../docs/development-report.md)

## LinkedIn

What should a workflow report when it loses a shipment response after the service commits?

In a 64-attempt synthetic development matrix, ordinary retry duplicated shipments, including with checkpoints. A transaction-aware worker completed when an authoritative receipt was available. With opaque lookup, it reported uncertainty and left one shipment.

The independent verifier checked the business records. All 16 critical violations in this matrix were duplicate shipments accompanied by completion claims. We also exercised real Windows worker termination in two separate A3 diagnostics.

The question I would put in a workflow review is simple: what evidence must the worker have before it sends the same business write again? [Development report](../docs/development-report.md)

## Substack

**Subject:** The shipment was committed. The agent never saw the receipt.

A workflow can restart cleanly and still be wrong about the last write it made. In our local fulfillment fixture, we held a shipment response after the service committed, then terminated the worker. The replacement had to make a business decision about an effect the previous worker could not confirm.

We tested four reference variants in a separate 64-attempt development matrix. Retrying after response loss produced duplicate shipments. The reconciler completed the order with authoritative lookup and stopped safely when it could not confirm what happened. This issue walks through those cases and the independent SQLite checks that caught them. The evidence covers public synthetic fixtures with no downstream deduplication. [Read the canonical article](canonical-draft.md)

## Personal site

### AgentResilience Lab development study

A local test harness for ambiguous business writes in agent workflows. The initial study compares four recovery variants over two public order fixtures and demonstrates actual worker termination after shipment commit in two A3 diagnostics.

The matched development matrix found 16 duplicate-shipment violations in ordinary retry variants. Transaction-aware recovery verified the existing receipt where possible and left one shipment with a truthful unknown claim where lookup was opaque. Explore the implementation, run ledger, and reproduction commands. [Article](canonical-draft.md) · [Technical development report](../docs/development-report.md)
