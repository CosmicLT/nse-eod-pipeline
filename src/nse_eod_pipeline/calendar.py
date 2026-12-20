"""NSE trading calendar — which dates are actually tradable.

NSE is closed on weekends and a fixed list of public holidays. The
holiday list changes every year (movable festivals like Holi, Diwali,
Eid). This module carries the fixed list per year; extend as needed.

Source: NSE 2024 holidays (https://www.nseindia.com/resources/exchange-communication-holidays)
"""
from __future__ import annotations

import datetime as dt

# NSE trading holidays by year. Update from NSE's official list each year.
HOLIDAYS: dict[int, set[dt.date]] = {
    2024: {
        dt.date(2024, 1, 22),   # Special holiday (Ram Mandir)
        dt.date(2024, 1, 26),   # Republic Day
        dt.date(2024, 3, 8),    # Maha Shivratri
        dt.date(2024, 3, 25),   # Holi
        dt.date(2024, 3, 29),   # Good Friday
        dt.date(2024, 4, 11),   # Eid-Ul-Fitr
        dt.date(2024, 4, 17),   # Ram Navami
        dt.date(2024, 5, 1),    # Maharashtra Day
        dt.date(2024, 6, 17),   # Bakri Eid
        dt.date(2024, 7, 17),   # Muharram
        dt.date(2024, 8, 15),   # Independence Day
        dt.date(2024, 10, 2),   # Gandhi Jayanti
        dt.date(2024, 11, 1),   # Diwali Laxmi Puja (special)
        dt.date(2024, 11, 15),  # Guru Nanak Jayanti
        dt.date(2024, 12, 25),  # Christmas
    },
}


def is_trading_day(d: dt.date) -> bool:
    """True iff d is a weekday and not an NSE holiday."""
    if d.weekday() >= 5:  # Sat=5, Sun=6
        return False
    return d not in HOLIDAYS.get(d.year, set())


def trading_days(start: dt.date, end: dt.date) -> list[dt.date]:
    """Every NSE trading day in [start, end] inclusive."""
    days: list[dt.date] = []
    d = start
    while d <= end:
        if is_trading_day(d):
            days.append(d)
        d += dt.timedelta(days=1)
    return days


def filter_trading_days(df, date_col: str = "date"):
    """Drop rows whose date is not an NSE trading day.

    Use on ingested frames to remove weekend / holiday bars emitted
    by yfinance (e.g. the 2023-12-31 RELIANCE quirk).
    """
    import polars as pl

    holidays_flat: set[dt.date] = set()
    for year_set in HOLIDAYS.values():
        holidays_flat |= year_set

    return df.filter(
        (pl.col(date_col).dt.weekday() <= 5)
        & (~pl.col(date_col).is_in(holidays_flat))
    )
