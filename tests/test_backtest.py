"""Backtest demo tests."""
import datetime as dt

import polars as pl

from nse_eod_pipeline.backtest import forward_return, run_backtest


def _make_symbol(symbol: str, start: dt.date, n_days: int,
                 price_start: float = 100.0, price_step: float = 1.0) -> pl.DataFrame:
    """Synthetic daily bars; close rises by price_step each trading day."""
    dates: list[dt.date] = []
    d = start
    while len(dates) < n_days:
        if d.weekday() < 5:
            dates.append(d)
        d += dt.timedelta(days=1)
    closes = [price_start + i * price_step for i in range(n_days)]
    return pl.DataFrame(
        {
            "date": dates,
            "symbol": [symbol] * n_days,
            "open": closes,
            "high": closes,
            "low": closes,
            "close": closes,
            "adj_close": closes,
            "volume": [100_000] * n_days,
        }
    ).with_columns(
        pl.col("date").cast(pl.Date),
        pl.col("symbol").cast(pl.Categorical),
        pl.col("open").cast(pl.Float32),
        pl.col("high").cast(pl.Float32),
        pl.col("low").cast(pl.Float32),
        pl.col("close").cast(pl.Float32),
        pl.col("adj_close").cast(pl.Float32),
        pl.col("volume").cast(pl.UInt64),
    )


def test_forward_return_basic():
    df = _make_symbol("RELIANCE", dt.date(2024, 1, 1), 100,
                      price_start=100.0, price_step=1.0)
    as_of = df["date"][60]
    r = forward_return(df, as_of, horizon=20)
    assert r is not None
    # close at as_of = 100 + 60*1 = 160; close 20 bars later = 180
    # (p1/p0) - 1 = 180/160 - 1 = 0.125
    assert abs(r - 0.125) < 1e-4


def test_forward_return_not_enough_bars():
    df = _make_symbol("RELIANCE", dt.date(2024, 1, 1), 100)
    # as_of near the end: fewer than 20 bars after
    as_of = df["date"][90]
    r = forward_return(df, as_of, horizon=20)
    assert r is None


def test_forward_return_symbol_not_traded_on_as_of():
    df = _make_symbol("RELIANCE", dt.date(2024, 1, 1), 100)
    # pick a date that is not in the data (e.g. a far-future date)
    r = forward_return(df, dt.date(2030, 1, 1), horizon=20)
    assert r is None


def test_run_backtest_universe_and_return():
    # 500 weekdays from 2023-01-02 extends to ~Nov 2024, so as_of
    # 2024-06-28 leaves enough forward bars for horizon=20.
    old = _make_symbol("OLDCO", dt.date(2023, 1, 2), 500,
                       price_start=100.0, price_step=1.0)
    new = _make_symbol("NEWCO", dt.date(2024, 6, 3), 20,
                       price_start=50.0, price_step=0.5)
    panel = pl.concat([old, new], rechunk=True)
    as_of = dt.date(2024, 6, 28)
    res = run_backtest(panel, as_of, horizon=20,
                       min_history_days=60, min_adv_cr=0.0001)
    assert res["as_of"] == "2024-06-28"
    # NEWCO started 2024-06-03 with only ~20 bars -> excluded (too short)
    assert res["n"] == 1
    assert res["equal_weight_return"] is not None


def test_run_backtest_empty_universe():
    panel = _make_symbol("TINY", dt.date(2024, 1, 1), 10)
    res = run_backtest(panel, dt.date(2024, 1, 15),
                       min_history_days=60, min_adv_cr=0.0001)
    assert res["n"] == 0
    assert res["equal_weight_return"] is None
