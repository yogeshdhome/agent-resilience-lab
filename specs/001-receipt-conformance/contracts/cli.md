# Local CLI contract

agent-resilience CONFIG reads one strict JSON experiment definition of at most 4096 bytes. It emits one JSON object containing run identity, config, candidate claim, support for the claim, committed effect count, fault lifecycle and execution status. Exit 0 denotes a valid acceptable outcome, 1 denotes a valid adverse outcome, and 2 denotes invalid input, missing required activation or a harness error.

The optional execution field defaults to in_process. worker_crash requires a forced after_commit_before_response fault and returns an additional crash evidence object with process identities, exit codes, chronology and cleanup evidence. Unsupported ownership or unavailable loopback produces a harness error.
