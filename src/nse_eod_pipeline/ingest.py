"""NSE EOD daily data ingestion via yfinance.

Canonical schema deliberately uses Float32 for prices and UInt64 for volume
to keep in-memory footprint half that of float64 — critical for a 16 GB box.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl
import yfinance as yf

from nse_eod_pipeline.calendar import filter_trading_days

SCHEMA: dict[str, pl.DataType] = {
    "date": pl.Date,
    "symbol": pl.Categorical,
    "open": pl.Float32,
    "high": pl.Float32,
    "low": pl.Float32,
    "close": pl.Float32,
    "adj_close": pl.Float32,
    "volume": pl.UInt64,
}

COLUMNS: list[str] = list(SCHEMA)


def _nse_ticker(symbol: str) -> str:
    """Map 'RELIANCE' -> 'RELIANCE.NS'. Idempotent on already-suffixed input."""
    return symbol if symbol.endswith(".NS") else f"{symbol}.NS"


def fetch_daily(symbol: str, start: dt.date, end: dt.date) -> pl.DataFrame:
    """Fetch one NSE symbol's daily bars for [start, end) and return a
    canonical-schema Polars DataFrame. Empty result -> empty frame with schema.
    """
    ticker = _nse_ticker(symbol)
    t = yf.Ticker(ticker)
    pdf = t.history(
        start=start.isoformat(),
        end=end.isoformat(),
        auto_adjust=False,
        actions=False,
    )
    if pdf.empty:
        return pl.DataFrame(schema=SCHEMA)

    pdf = pdf.reset_index()
    pdf.columns = [str(c).lower().replace(" ", "_") for c in pdf.columns]
    # yfinance returns tz-aware Asia/Kolkata timestamps. Casting tz-aware
    # datetime to pl.Date goes through UTC and shifts IST dates back one
    # day (Mon -> Sun). Strip tz so the local date is preserved.
    if getattr(pdf["date"].dt, "tz", None) is not None:
        pdf["date"] = pdf["date"].dt.tz_localize(None)

    df = pl.from_pandas(pdf)
    df = (
        df.with_columns(
            pl.col("date").cast(pl.Date),
            pl.lit(symbol).cast(pl.Categorical).alias("symbol"),
            pl.col("open").cast(pl.Float32),
            pl.col("high").cast(pl.Float32),
            pl.col("low").cast(pl.Float32),
            pl.col("close").cast(pl.Float32),
            pl.col("adj_close").cast(pl.Float32),
            pl.col("volume").fill_null(0).cast(pl.UInt64),
        )
        .select(COLUMNS)
    )
    df = filter_trading_days(df)
    return df


def write_parquet(df: pl.DataFrame, path: Path) -> Path:
    """Write canonical frame to zstd-compressed Parquet, creating parents."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(path, compression="zstd")
    return path


def _cli() -> None:
    sym = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE"
    out_dir = Path("/mnt/d/work/data/parquet")
    df = fetch_daily(sym, dt.date(2024, 1, 1), dt.date(2025, 1, 1))
    out = write_parquet(df, out_dir / f"{sym}.parquet")
    print(f"{sym}: shape={df.shape} wrote={out}")


if __name__ == "__main__":
    _cli()
