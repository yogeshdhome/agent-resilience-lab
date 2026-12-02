# Implementation plan

Use a FastAPI fixture with a transactionally updated SQLite business store. Use an in-process ASGI transport for deterministic development controls. Keep the read-only verifier outside service and workflow code. Each experiment provisions its own database under a fresh workspace directory. Credentials, routes, payloads and scenario choices are synthetic and closed.

First implement clean, denied and out-of-stock cases. Then add persistent candidate state, exact fault windows, matched A0–A3 and an owned Windows worker crash. Separate service time, candidate time, restart, fault time and verification before the development pilot. Preserve the original feature and its CLI entry point.
