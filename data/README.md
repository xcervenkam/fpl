# Local data

- `raw/`: original API snapshots and historical source files, with retrieval metadata.
- `processed/`: normalized, validated tables and snapshot manifests.
- `forecasts/`: future versioned model outputs.
- `scenarios/`: future locally saved user-owned squad scenarios.

The documented subdirectories are ignored by Git. Do not put personal data in other paths without checking `.gitignore`. See `docs/data_sources.md` for the implemented snapshot contract, source conditions, timestamps and limitations.
