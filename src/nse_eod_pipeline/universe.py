"""Point-in-time universe builder.

Survivorship bias: if your universe is "today's Nifty 200", you have
already thrown out the companies that failed. Every strategy looks
better than reality. True fix needs authoritative constituent history
(NSE, paid vendor) -- yfinance cannot provide delisted symbols.

This module builds the point-in-time filter infrastructure. The
remaining bias is documented in docs/universe_limitations.md.
"""
from __future__ import annotations

import datetime as dt

import polars as pl


def is_eligible(
    symbol_df: pl.DataFrame,
    as_of: dt.date,
    min_history_days: int = 60,
    min_adv_cr: float = 1.0,
    adv_window: int = 20,
) -> bool:
    """Is one symbol's history eligible for a backtest at as_of?

    A symbol is eligible iff it has:
      1. at least min_history_days bars on or before as_of
      2. a bar exactly on as_of (it traded that day)
      3. trailing adv_window-day avg turnover >= min_adv_cr (crores)
    """
    hist = symbol_df.filter(pl.col("date") <= as_of)
    if hist.height < min_history_days:
        return False
    if hist["date"].max() != as_of:
        return False
    tail = hist.sort("date").tail(adv_window)
    if tail.height == 0:
        return False
    adv_rupees = float(
        (tail["close"].cast(pl.Float64) * tail["volume"].cast(pl.Float64)).mean()
    )
    return adv_rupees / 1e7 >= min_adv_cr


def build_universe(
    panel: pl.DataFrame,
    as_of: dt.date,
    min_history_days: int = 60,
    min_adv_cr: float = 1.0,
    adv_window: int = 20,
) -> pl.DataFrame:
    """Symbols in panel eligible for a backtest at as_of.

    panel is long-form: one row per (date, symbol). Output is a single-column
    DataFrame with Categorical symbol. Per-symbol loop for clarity; the
    lazy/vectorised version is a Phase-2 optimisation.
    """
    symbols: list[str] = []
    for key, group in panel.partition_by("symbol", as_dict=True).items():
        sym = key[0] if isinstance(key, tuple) else key
        if is_eligible(group, as_of, min_history_days, min_adv_cr, adv_window):
            symbols.append(sym)
    return pl.DataFrame(
        {"symbol": pl.Series(symbols, dtype=pl.Categorical)},
    )
