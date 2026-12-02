# Data model

Experiment identifies schema version, bounded unsigned seed, recovery policy, business lookup capability and optional fault. Fault specifies exact local phase and integer trigger probability in basis points. Operation, actor, attempt and occurrence are fixed for the one-write fixture. The service commits one synthetic receipt with its tenant, business key, fixed payload and authorized principal. The observer issues a verdict separate from the candidate claim and fault record.

The crash mode adds a candidate-only SQLite record for the fixed operation, transitioning from dispatching to complete or unknown. A service-side marker signals that the receipt committed and the response remains gated. The supervisor joins the independent receipt read with process exit and job accounting before releasing the service response barrier. The replacement uses the ordinary business lookup, or records unknown when that lookup is unavailable.
