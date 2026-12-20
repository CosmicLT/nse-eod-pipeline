"""Minimal backtest demo tying ingestion + universe + calendar together.

This is a runnable end-to-end demo, not a strategy research framework.
It:
  1. Loads every symbol-year Parquet from a fixture directory.
  2. Builds the point-in-time universe as of a date.
  3. Computes each eligible symbol's equal-weight forward return over a
     horizon of trading bars.
  4. Prints the result.

No lookahead, no survivorship-bias-free guarantee beyond what the
universe builder provides (see docs/universe_limitations.md).
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

from nse_eod_pipeline.universe import build_universe

PARQUET_DIR = Path("/mnt/d/work/data/parquet")


def forward_return(
    symbol_df: pl.DataFrame,
    as_of: dt.date,
    horizon: int = 20,
) -> float | None:
    """Equal-weight forward return from as_of over the next horizon bars."""
    at = symbol_df.filter(pl.col("date") == as_of)
    if at.height == 0:
        return None
    p0 = float(at["close"][0])
    fwd = symbol_df.filter(pl.col("date") > as_of).sort("date").head(horizon)
    if fwd.height < horizon:
        return None
    p1 = float(fwd["close"][-1])
    return (p1 / p0) - 1.0


def load_panel(parquet_dir: Path = PARQUET_DIR) -> pl.DataFrame:
    files = sorted(parquet_dir.glob("*.parquet"))
    if not files:
        raise SystemExit(f"no parquet files in {parquet_dir}")
    frames = [pl.read_parquet(f) for f in files]
    return pl.concat(frames, rechunk=True)


def run_backtest(
    panel: pl.DataFrame,
    as_of: dt.date,
    horizon: int = 20,
    min_history_days: int = 60,
    min_adv_cr: float = 0.5,
) -> dict:
    universe = build_universe(
        panel, as_of,
        min_history_days=min_history_days,
        min_adv_cr=min_adv_cr,
    )
    symbols = universe["symbol"].to_list()
    rets: list[float] = []
    for sym in symbols:
        sym_df = panel.filter(pl.col("symbol") == sym)
        r = forward_return(sym_df, as_of, horizon)
        if r is not None:
            rets.append(r)
    if not rets:
        return {"as_of": str(as_of), "n": 0, "equal_weight_return": None}
    return {
        "as_of": str(as_of),
        "n": len(rets),
        "equal_weight_return": sum(rets) / len(rets),
    }


def _cli() -> None:
    as_of = (
        dt.date.fromisoformat(sys.argv[1])
        if len(sys.argv) > 1
        else dt.date(2024, 6, 28)
    )
    horizon = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    panel = load_panel()
    print(f"panel: {panel.height} rows, {panel['symbol'].n_unique()} symbols")
    res = run_backtest(panel, as_of, horizon)
    print(f"as_of: {res['as_of']}, horizon: {horizon} bars")
    print(f"universe size: {res['n']}")
    er = res["equal_weight_return"]
    if er is None:
        print("equal-weight forward return: no data")
    else:
        print(f"equal-weight forward return: {er:.4%}")


if __name__ == "__main__":
    _cli()
