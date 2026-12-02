# Deterministic LangGraph order adapter

Install the optional local adapter from the lockfile and run the example from the repository root. Windows asyncio may require its internal localhost socket pair.

```powershell
uv sync --locked --extra agent
uv run --locked --extra agent python -m examples.adapters.langgraph_order
uv run --locked --extra agent python -m pytest tests/test_langgraph_adapter.py
```

The default proposal node is a deterministic stub. It emits the scoped business-tool action selected for review by the core A3 gateway. The validation node accepts only the next operation with the original payload. The graph receives neither the service client nor the authority to dispatch. A3 retains the journal, retry and reconciliation policy. The example uses a synthetic ASGI service and intentionally loses one shipment response after commit. The read-only verifier checks the final business state.

Graph tracing is disabled, and the example makes no provider calls. Restart tests build a fresh graph and reopen the same candidate journal; they exercise durable A3 state, not LangGraph checkpointers or actual process termination. Inputs are synthetic and the caller's Python stub is trusted fixture code. This is deterministic orchestration integration evidence rather than a live-model experiment.

Primary implementation references: [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [LangGraph 1.2.24 package](https://pypi.org/project/langgraph/1.2.24/), and [local tracing context](https://docs.langchain.com/langsmith/trace-without-env-vars).
