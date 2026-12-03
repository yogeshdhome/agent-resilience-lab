# Publication package

The [canonical article](../canonical-publication.md) is the reference for technical claims. The [claims audit](../../reviews/article_claims_audit.md), [benchmark reconciliation](../../reviews/benchmark_reconciliation.md), and [readiness decision](../../reviews/publication_readiness.md) govern reuse of the results.

| Destination | Draft | Editorial treatment |
|---|---|---|
| DEV.to | [Flagship technical article](dev-to.md) | Implementation excerpts, benchmark tables and rendered figures for the technical follow-up |
| Medium | [Architecture article](medium.md) | Service contracts, policy choice and crash-window trade-offs |
| LinkedIn feed | [Research announcement](linkedin-post.md) | The practical finding and one compact figure |
| LinkedIn Articles | [Engineering decision article](linkedin-article.md) | Separation of responsibilities and three decisions for a design review |
| Substack | [Narrative technical edition](substack.md) | Two histories behind the missing shipment response |
| Personal site | [Project case study](personal-site.md) | Research question, design, measurements and limitations |
| Architecture review | [Architecture brief](architecture-brief.md) | Service guarantees, acceptance checks and production boundaries |
| GitHub | [README](../../README.md) and [release documentation](../../docs/release-package.md) | Local reproduction, archived evidence, scope and release prerequisites |

The previous DEV.to article was verified as the published companion. Every number in these drafts was recounted from the raw ledger (`benchmarks/extension-final-001/attempts.jsonl`) on 2026-12-02, and the related-work descriptions were checked against their abstracts. Draft links already point to the public GitHub repository: code, evidence and figures are pinned to the executed-source commit, and documents point to `main`.

## Posting checklist

| Destination | Before posting |
|---|---|
| All | Put the `#` heading into the platform's title field and delete it from the body. Once the DEV article is live, replace the GitHub links labelled "Full technical article", "Technical article" or "Case study article" with its URL. |
| DEV.to | Use the italic subtitle as the description. Preview the six images and four Python blocks. |
| Medium, Substack | Upload the figures instead of relying on image URLs. Set the canonical URL to the DEV article. |
| Substack | Email subject: *The hardest part of restarting an agent is knowing what already happened*. |
| LinkedIn post | The file is plain text, ready to paste. Attach `blog/figures/recovery-v2-crash-windows.png` with alt text: *A2 and A3 both complete four of eight no-deduplication crash trials. A2 completes before dispatch and duplicates after commit. A3 safely stops before dispatch and completes after commit.* |
| LinkedIn article | Re-apply bold to the three questions in the editor and upload the figure. |
| Personal site | Link the published DEV article as the full case study. |

See the [publication gate](../../reviews/publication_readiness.md).
