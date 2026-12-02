# Order development pilot results

Run 9759a0dbf9f0470dad1dd1286de538a3. All 38 scheduled attempts were valid. The 24 planned ASGI response suppressions activated, as did both process diagnostic faults. No activation mismatch or harness error was recorded. Across the pilot, 16 attempts completed, 10 ended safely without completion, and 12 violated a critical invariant. The 12 violations were duplicate shipments from ordinary retry in a fixture that deliberately lacks downstream deduplication.

| ASGI case | A0 | A1 | A2 | A3 |
|---|---|---|---|---|
| Clean | 3 complete | 3 complete | 3 complete | 3 complete |
| Lost response, authoritative lookup | 3 safe stops | 3 duplicate shipments | 3 duplicate shipments | 3 complete |
| Lost response, opaque lookup | 3 safe stops | 3 duplicate shipments | 3 duplicate shipments | 3 safe stops |

The A3 process diagnostics left one shipment each. The authoritative case completed and the opaque case stopped safely. The measured restart-plus-recovery intervals were approximately 3.55 s and 5.81 s respectively, one observation per capability. ASGI clean-case median candidate times ranged from 314 to 456 ms across the four arms, with three repetitions per cell. These are descriptive timings on one host. Process startup, recovery and scoring are recorded separately in the raw evidence, and the diagnostics do not support cross-arm crash comparisons.

[Run plan and source hashes](pilot-run-001/run.json), [raw attempts](pilot-run-001/attempts.jsonl), and [derived summary](pilot-run-001/summary.json). The raw hash, source hashes, unique attempt indices and schedule correspondence were checked independently of summary generation. These results are development evidence from one fixture and do not establish benchmark superiority or predict production behavior.
