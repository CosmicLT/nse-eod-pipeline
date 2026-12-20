"""Point-in-time universe tests — the survivorship-bias invariants."""
import datetime as dt

import polars as pl

from nse_eod_pipeline.universe import build_universe, is_eligible


def _make_symbol(symbol: str, start: dt.date, n_days: int, price: float = 1000.0,
                 volume: int = 100_000) -> pl.DataFrame:
    dates: list[dt.date] = []
    d = start
    while len(dates) < n_days:
        if d.weekday() < 5:
            dates.append(d)
        d += dt.timedelta(days=1)
    return pl.DataFrame(
        {
            "date": dates,
            "symbol": [symbol] * n_days,
            "open": [price] * n_days,
            "high": [price] * n_days,
            "low": [price] * n_days,
            "close": [price] * n_days,
            "adj_close": [price] * n_days,
            "volume": [volume] * n_days,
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


def test_is_eligible_happy_path():
    df = _make_symbol("RELIANCE", dt.date(2024, 1, 1), 100)
    as_of = df["date"].max()
    assert is_eligible(df, as_of, min_history_days=60, min_adv_cr=1.0)


def test_is_eligible_too_short():
    df = _make_symbol("NEWCO", dt.date(2024, 1, 1), 30)
    as_of = df["date"].max()
    assert not is_eligible(df, as_of, min_history_days=60)


def test_is_eligible_not_traded_on_as_of():
    df = _make_symbol("GAPCO", dt.date(2024, 1, 1), 100)
    as_of = df["date"].max() + dt.timedelta(days=5)
    assert not is_eligible(df, as_of, min_history_days=60)


def test_is_eligible_low_liquidity():
    df = _make_symbol("PENNY", dt.date(2024, 1, 1), 100, price=1.0, volume=1_000)
    as_of = df["date"].max()
    assert not is_eligible(df, as_of, min_history_days=60, min_adv_cr=1.0)


def test_build_universe_filters_by_eligibility():
    old = _make_symbol("OLDCO", dt.date(2023, 1, 2), 300)
    new = _make_symbol("NEWCO", dt.date(2024, 1, 1), 30)
    panel = pl.concat([old, new], rechunk=True)
    as_of = old["date"].max()
    u = build_universe(panel, as_of, min_history_days=60, min_adv_cr=0.5)
    syms = set(u["symbol"].to_list())
    assert syms == {"OLDCO"}, f"expected only OLDCO, got {syms}"


def test_no_lookahead_symbol_first_seen_after_as_of_excluded():
    # as_of must be a trading day (is_eligible requires a bar on as_of)
    as_of = dt.date(2024, 6, 28)  # Friday
    old = _make_symbol("OLDCO", dt.date(2023, 1, 2), 450)
    future = _make_symbol("FUTCO", dt.date(2024, 9, 2), 100)
    panel = pl.concat([old, future], rechunk=True)
    u = build_universe(panel, as_of, min_history_days=60, min_adv_cr=0.5)
    syms = set(u["symbol"].to_list())
    assert "FUTCO" not in syms, "FUTCO started after as_of — must not be in universe"
    assert "OLDCO" in syms


def test_build_universe_empty_when_nothing_eligible():
    panel = _make_symbol("TINY", dt.date(2024, 1, 1), 10)
    as_of = panel["date"].max()
    u = build_universe(panel, as_of, min_history_days=60)
    assert u.height == 0
    assert u.schema["symbol"] == pl.Categorical
