"""Benchmark Polars lazy query memory footprint on 5M rows.

Reproduces the Phase 1 result (~120 MB RSS) inside the repo venv.
Writes a synthetic Parquet fixture, runs a lazy query, measures RSS.

Usage:
    uv run python scripts/bench_memory.py
"""
from __future__ import annotations

import datetime as dt
import os
import resource
import time
from pathlib import Path

import numpy as np
import polars as pl


def main() -> None:
    fixture = Path("/tmp/nse_bench_5m.parquet")
    if not fixture.exists():
        n = 5_000_000
        t0 = time.time()
        df = pl.DataFrame(
            {
                "ts": pl.datetime_range(
                    start=dt.datetime(2020, 1, 1),
                    end=dt.datetime(2020, 1, 1) + dt.timedelta(seconds=n - 1),
                    interval="1s",
                    eager=True,
                ),
                "sym": pl.Series(
                    np.random.choice(["RELIANCE", "TCS", "INFY", "HDFCBANK"], n)
                ),
                "price": pl.Series(np.random.rand(n) * 1000).cast(pl.Float32),
                "qty": pl.Series(np.random.randint(1, 1000, n)).cast(pl.Int32),
            }
        )
        df.write_parquet(fixture)
        print(f"fixture: {fixture} ({fixture.stat().st_size / 1e6:.1f} MB) "
              f"built in {time.time() - t0:.1f}s, rows={df.height}")

    t0 = time.time()
    q = (
        pl.scan_parquet(fixture)
        .filter(pl.col("sym") == "RELIANCE")
        .filter(pl.col("price") > 500)
        .group_by("sym")
        .agg(
            pl.col("price").mean().alias("avg_price"),
            pl.col("qty").sum().alias("total_qty"),
            pl.len().alias("n_rows"),
        )
    )
    out = q.collect()
    elapsed = time.time() - t0

    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    rss_mb = rss_kb / 1024
    print(f"in-process wall time: {elapsed:.3f}s")
    print(f"in-process peak RSS (includes fixture build): {rss_mb:.1f} MB")
    print(out)

    # Query-only measurement in a fresh subprocess so ru_maxrss is not
    # polluted by the fixture build's allocation peak.
    import subprocess, sys
    query_code = """
import resource, time, polars as pl
fixture = "/tmp/nse_bench_5m.parquet"
t0 = time.time()
out = (
    pl.scan_parquet(fixture)
    .filter(pl.col("sym") == "RELIANCE")
    .filter(pl.col("price") > 500)
    .group_by("sym")
    .agg(
        pl.col("price").mean().alias("avg_price"),
        pl.col("qty").sum().alias("total_qty"),
        pl.len().alias("n_rows"),
    )
    .collect()
)
elapsed = time.time() - t0
rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
print(f"query-only wall time: {elapsed:.3f}s")
print(f"query-only peak RSS: {rss_mb:.1f} MB")
print(out)
"""
    subprocess.run([sys.executable, "-c", query_code], check=True)


if __name__ == "__main__":
    main()
