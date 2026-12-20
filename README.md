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
- [ ] Polars lazy backtest skeleton
- [ ] Memory benchmark (RSS on 5M-row query)
