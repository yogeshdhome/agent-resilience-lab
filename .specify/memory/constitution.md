# AgentResilience Lab constitution

Version 1.0.0. [AGENTS.md](../../AGENTS.md) governs implementation and approvals.

1. Local synthetic experiments use registered resources, bounded budgets and verified cleanup.
2. Every verdict uses independently observed business state and authorization evidence. The harness never repairs candidate state.
3. An uncertain dispatch remains unknown until reconciled. Retries require definitive nonapplication or dependable downstream deduplication.
4. Fault coverage and outcome correctness are separate. An application exception cannot count as OS process death.
5. Preserve configs, raw evidence, negative results and limitations. Holdout, live requests and public releases require separate approvals.
