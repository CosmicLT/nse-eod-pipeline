"""NSE trading calendar tests."""
import datetime as dt

import polars as pl

from nse_eod_pipeline.calendar import (
    filter_trading_days,
    is_trading_day,
    trading_days,
)


def test_weekend_is_not_trading_day():
    # 2023-12-31 was a Sunday — the exact spurious bar from the live fetch
    assert not is_trading_day(dt.date(2023, 12, 31))
    # 2024-01-06 was a Saturday
    assert not is_trading_day(dt.date(2024, 1, 6))


def test_holiday_is_not_trading_day():
    # Republic Day 2024 was a Friday — closed
    assert not is_trading_day(dt.date(2024, 1, 26))
    # Holi 2024 was a Monday — closed
    assert not is_trading_day(dt.date(2024, 3, 25))


def test_normal_weekday_is_trading_day():
    # 2024-01-02 Tuesday, not a holiday
    assert is_trading_day(dt.date(2024, 1, 2))
    # 2024-01-03 Wednesday
    assert is_trading_day(dt.date(2024, 1, 3))


def test_trading_days_skips_weekends_and_holidays():
    days = trading_days(dt.date(2024, 1, 25), dt.date(2024, 1, 29))
    # 25 Thu ok, 26 Fri holiday, 27 Sat, 28 Sun, 29 Mon ok
    assert days == [dt.date(2024, 1, 25), dt.date(2024, 1, 29)]


def _frame(dates: list[dt.date]) -> pl.DataFrame:
    n = len(dates)
    return pl.DataFrame(
        {
            "date": dates,
            "close": [100.0] * n,
        }
    ).with_columns(
        pl.col("date").cast(pl.Date),
        pl.col("close").cast(pl.Float32),
    )


def test_filter_drops_spurious_sunday_bar():
    """The 2023-12-31 yfinance quirk: Sunday bar must be dropped."""
    df = _frame([
        dt.date(2023, 12, 29),  # Friday — keep
        dt.date(2023, 12, 31),  # Sunday — drop
        dt.date(2024, 1, 2),    # Tuesday — keep
    ])
    out = filter_trading_days(df)
    kept = out["date"].to_list()
    assert kept == [dt.date(2023, 12, 29), dt.date(2024, 1, 2)]


def test_filter_drops_holiday_bar():
    df = _frame([
        dt.date(2024, 1, 25),  # Thu — keep
        dt.date(2024, 1, 26),  # Fri Republic Day — drop
        dt.date(2024, 1, 29),  # Mon — keep
    ])
    out = filter_trading_days(df)
    kept = out["date"].to_list()
    assert kept == [dt.date(2024, 1, 25), dt.date(2024, 1, 29)]


def test_filter_preserves_trading_day_rows():
    df = _frame([dt.date(2024, 1, 2), dt.date(2024, 1, 3)])
    out = filter_trading_days(df)
    assert out.height == 2
