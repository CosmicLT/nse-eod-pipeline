# NSE EOD Pipeline

Point-in-time NSE daily data pipeline with corporate-action adjustment,
survivorship-bias-free universes, and a Polars backtest skeleton.

Built and benchmarked on a 16 GB RAM / 8 GB VRAM laptop.

## Status

- [x] Project scaffold
- [x] NSE EOD ingestion (one symbol-year, Parquet float32)
- [x] Point-in-time universe with survivorship-bias handling
- [x] NSE trading calendar (weekend/holiday filter)
- [ ] Corporate action adjustment
- [x] Polars lazy backtest skeleton
- [x] Memory benchmark (RSS on 5M-row query)

## Memory benchmark

Reproducible: `uv run python scripts/bench_memory.py`

| Measurement | Result |
|---|---|
| 5M-row Parquet fixture | 39.3 MB |
| Query wall time | 0.025 s |
| Query-only peak RSS | 102 MB |
| Comparable pandas materialization | ~1-2 GB |

Measured on a 16 GB RAM / 8 GB VRAM laptop, WSL2 Ubuntu 24.04, Polars 2.2.0.

## Usage

    uv sync
    uv run python -m nse_eod_pipeline.ingest RELIANCE
    uv run python -m nse_eod_pipeline.backtest 2024-06-28 20
    uv run pytest -q
