# Data Quirks Observed

Record every empirical surprise found while building the pipeline. This is
the log a future reader (or you, six months from now) will want.

## yfinance / NSE

- **2023-12-31 (Sunday) bar emitted for RELIANCE.NS**
  - Expected: last trading day of 2023 was 2023-12-29 (Friday).
  - Observed: a spurious row dated 2023-12-31 in the raw yfinance output.
  - Prices on the row are plausible (~Rs.1290) but the date is a weekend.
  - Action: point-in-time validation must filter against the NSE trading
    calendar, not just trust the source.
  - Status: FIXED in calendar.py (filter_trading_days). Ingestion now
    drops weekend and holiday bars before writing Parquet.
