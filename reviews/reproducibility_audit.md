# Reproducibility audit

## Three levels of reproduction

1. **Recompute archived findings.** All three raw digests and schedules match their archived summaries. The independent audit recomputes outcomes, matches and group averages from JSONL without importing the original analyzer. Historical ledgers are preserved. `python reviews/reconcile_archives.py`. [Reconciliation](benchmark_reconciliation.md)
2. **Reconstruct source bytes.** Read-only Git object inventory found local trees despite the unborn branch. A second command checked each recorded path using raw Git blobs and SHA-256. The listed bytes are recoverable in this workspace today. No branch, commit, ref, checkout or reconstruction archive was created. `python reviews/verify_source_trees.py`.
3. **Recreate the execution environment.** Plans record Windows, Python 3.12.10, SQLite 3.49.1 and lockfile hash. They lack a fully immutable OS image and complete runtime/install provenance. Source recovery does not recreate process timing, installed wheels, policy configuration or host load. No historical replay was conducted.

| Run | Listed files matching current working bytes | Exact local Git tree for listed files |
|---|---:|---|
| Initial pilot | 14 / 18 | `6277d474ee03173f78b4ea7decb30c1282511c18` (18 / 18) |
| Matched matrix | 15 / 19 | `03edc4e51edc249270e3752157e1bb9efeea2019` (19 / 19) |
| Owned rehearsal | 30 / 30 | `ba894b9f999f776bf55053cc81a54f2f20627978` (30 / 30) |

These are trees, not historical commits. The scan found multiple equally matching tree candidates for the latter two runs. Recorded file hashes prove equality for listed paths, not that every tree file was executed or that tree timestamps establish provenance. Local unreachable objects may be pruned. Retain a reference, verified archive or snapshot commit only through an approved Git operation. [Run metadata](../benchmarks/focused-dev-001/run.json) · [Tree verifier](verify_source_trees.py)

## Verification history and recommended snapshot

The execution plan records 86 passing tests with explicit Windows localhost access and successful Ruff. Those are historical records. This review reran 35 analysis, inventory and approval tests without a process experiment. Earlier mypy runs passed before later source additions. Later invocations failed at import through Windows Application Control denying the installed `singledispatch` DLL. This is a current static-verification limitation, rather than a type diagnostic. Use an organization-approved runner with the pinned dependency and lockfile, or seek administrator-approved remediation for the verified binary on this host. No application-control modification or alternate binary substitution was attempted. [Execution log](../.agent/EXECPLAN.md) · [Mypy invocation guidance](https://mypy.readthedocs.io/en/stable/getting_started.html)

For a fresh reproduction, obtain approval to record an immutable Git snapshot and dependency lockfile. Preserve fixture and scorer hashes, run and analysis seeds, Python/SQLite/OS build, uv version, runtime dependency inventory and host configuration, then generate raw, derived and evidence hashes. Record the exact command, exit code and validation outputs. Pair the resulting artifact set with its actual commit. Historical results keep their original digest and provenance labels. Re-execution is proposed and remains subject to the experiment gate.


## Final V2 closure verification

The following commands ran from the repository root on Windows. The existing dependency cache allowed offline installation. For an empty cache, populate it using the normal locked install first. The single application experiment and owned-process experiment are reproduction examples. They are outside the archived 256-slot run.

```powershell
uv sync --locked --offline --extra agent --cache-dir .uv-cache
uv run --cache-dir .uv-cache --locked --no-sync --extra agent python -m examples.adapters.langgraph_order
uv run --cache-dir .uv-cache --locked --no-sync python -m agent_resilience.order.cli approved --variant A3 --drop-shipment-response --opaque-lookup --idempotency durable
uv run --cache-dir .uv-cache --locked --no-sync python -m agent_resilience.order.crash_trial --variant A3 --window before_dispatch --idempotency durable
uv run --cache-dir .uv-cache --locked --no-sync python -m blog.audit_publication
uv run --cache-dir .uv-cache --locked --no-sync python reviews/preserve_archives.py
$env:MPLCONFIGDIR = Join-Path (Get-Location) '.uv-cache/matplotlib'
uv run --no-project --offline --cache-dir .uv-cache --with matplotlib==3.10.8 python blog/generate_benchmark_figures.py
uv run --no-project --offline --cache-dir .uv-cache --with matplotlib==3.10.8 python blog/generate_closure_assets.py
uv run --cache-dir .uv-cache --locked --no-sync ruff check blog
```

| Fresh check | Exit | Observed evidence |
|---|---:|---|
| Locked install | 0 | 62 resolved packages and the optional agent dependencies installed from cache. |
| Deterministic LangGraph demo | 0 | Three proposals, five calls, three distinct business mutations and a verified complete outcome after response loss. |
| Application example | 0 | Frozen-style post-commit response loss activated. Opaque lookup plus durable replay produced a verified complete outcome and one shipment. |
| Owned-process example | 0 | Before-dispatch window verified persisted intent and absence of the shipment request at the barrier. The original worker exited 83, replacement exited 0, both jobs drained and the service survived. The verifier accepted one shipment and a complete outcome. Windows Job Objects and ephemeral localhost access were available for this check. |
| Archive audits | 0 each | V2 re-scored all 256 slots, checked 57 source members and four code excerpts. The three older archives also verified. |
| Both figure commands | 0 each | Original application and process PNGs reproduced byte for byte. The closure generator produced four assets and the new PNGs were visually inspected. |
| Ruff on publication code | 0 | All checks passed. |

The earlier V2 regression run used `RESILIENCE_TEST_LOOPBACK=1` and `uv run --cache-dir .uv-cache --locked --no-sync --extra agent python -m pytest --basetemp .pytest_cache/extension-complete -q` (165 passed, exit 0). The final matrix and archive tests used `uv run --cache-dir .uv-cache --locked --no-sync --extra agent python -m pytest tests/test_extension_matrix.py tests/test_archive_audit.py --basetemp .pytest_cache/extension-freeze-final -q` (18 passed, exit 0). These are separate recorded runs. The host blocked mypy during import of the installed singledispatch native module. The last attempt exited 1 before checking source. No new full-suite or mypy run was performed for publication closure. [Execution log](../.agent/EXECPLAN.md)

The diagram PNGs are mobile layouts derived from the checked-in Mermaid architecture and sequence. The generator uses Matplotlib, and the canonical Markdown retains the Mermaid sources. [Original figure generator](../blog/generate_benchmark_figures.py) · [Closure asset generator](../blog/generate_closure_assets.py)

This procedure verifies retained outputs, exact source bytes and the three local examples. It does not recover the original host environment or confer portable performance estimates. The local frozen ZIP is the provenance reference. The workspace has no publication commit, tag or configured remote. [Freeze manifest](../provenance/extension-v2/freeze.json)

## Post-freeze changes (2026-12-02)

An independent review corrected defects after the frozen run. Commit `6ec8ca37028ab830ebea50456fe49d491466fd4d` is byte-identical to the frozen source archive; `python -m benchmarks.extension_freeze` verifies the working tree against that archive and the recorded host environment, so it passes only on that commit, tagged `benchmark-v2-freeze`. Because that commit predates `.gitattributes`, a Windows checkout of it must disable line-ending conversion, for example `git -c core.autocrlf=false clone --branch benchmark-v2-freeze <repository URL>`; with Git's default `core.autocrlf=true` the check reports "working execution source differs from proposed freeze". This was verified on 2026-12-02: the default clone failed and the `core.autocrlf=false` clone exited 0. `python -m blog.audit_publication` verifies the archived bytes, ledger and published counts, and passes on later commits. The changes:

- `.gitattributes` disables end-of-line conversion. Before it, a fresh Windows clone under Git's default `core.autocrlf=true` failed 10 archive tests and the publication audit because SHA-256 checks saw CRLF bytes. The committed blobs always matched the recorded digests.
- The read-only verifier accepts one authoritative `reserve` 409 with no effects as a correct out-of-stock stop. Under durable replay the worker skips its pre-check, and the verifier previously scored that correct stop as a violation. Tests: `tests/test_order.py::test_out_of_stock_is_not_a_violation_under_either_contract` (8 cases) and `test_verifier_rejects_out_of_stock_claim_after_other_service_activity`.
- Process-harness setup and replacement deadlines were raised from 10 s and 15 s to 30 s (`SETUP_DEADLINE_S`). Measured child startup plus barrier arrival took 4.5–7.3 s on the reference host, and 3 of 10 fresh runs of the documented crash example failed closed. The frozen run used the earlier limits.
- `order/crash_child.py` and the LangGraph adapter now type-check. The crash-trial CLI also writes the harness-error message to stderr.

Verification on Windows 11, Python 3.12.10:

| Check | Result |
|---|---|
| `RESILIENCE_TEST_LOOPBACK=1 uv run --locked --no-sync --extra agent python -m pytest -q` in the working tree | 177 passed, exit 0 |
| The same suite in a fresh clone with `.gitattributes` and the changes applied | 177 passed, exit 0 |
| `python -m blog.audit_publication` in both trees | exit 0 |
| `uv run --locked --no-sync ruff check .` | passed |
| mypy 1.19.1 (pinned) | could not start: Windows Application Control blocked its compiled `librt` module |
| mypy 1.17.1 built without compiled extensions, in a separate venv with the locked runtime and agent dependencies, `mypy src` | no issues in 20 source files |
| Documented crash example, `--variant A3 --window before_dispatch --idempotency durable` | 33 of 34 runs valid after the change. One stopped with an unidentified harness error, which records no outcome. |

The substitute mypy differs from the pinned version, so a run of mypy 1.19.1 on an unrestricted host is still outstanding.
