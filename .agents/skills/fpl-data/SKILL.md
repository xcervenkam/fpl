---
name: fpl-data
description: Build or review FPL public API ingestion, historical data imports, data validation, price snapshots and data contracts.
---

# fpl-data

## Workflow
1. Read PROJECT_BRIEF.md §3 and docs/data_sources.md. Identify observation unit, season, keys, source, timestamp, cutoff and purpose.
2. Verify actual public API response schemas at implementation time. Use timeouts, limited retries/backoff, cache, error handling and source/timestamp provenance. Respect service terms; no private credentials or write operations.
3. Normalize ids, numeric strings, UTC and missing values carefully. Keep current list price in integer tenths of £m; private selling prices and bank are distinct. Do not confuse zero and unknown.
4. Store raw snapshots and normalized data separately. Preserve team membership at fixture time; deduplicate match labels; inspect blank/DGW, rescheduling and finalization.
5. Add synthetic/mocked schema tests, missing/duplicate tests, stale-cache/error checks and data dictionary. Run live retrieval only as an explicit operational validation, not required for normal CI.
6. Record coverage, source terms, attribution and schema caveats; avoid unlicensed raw data and personal configs in Git.

## Output
Endpoint contract, verified examples (without sensitive data), implementation, tests, known limitations and state update.
