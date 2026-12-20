"""Schema and memory tests for nse_eod_pipeline.ingest — offline."""
import datetime as dt
import numpy as np
import polars as pl

from nse_eod_pipeline.ingest import COLUMNS, SCHEMA, _nse_ticker


def test_schema_types():
    assert SCHEMA["date"] == pl.Date
    assert SCHEMA["symbol"] == pl.Categorical
    assert SCHEMA["open"] == pl.Float32
    assert SCHEMA["close"] == pl.Float32
    assert SCHEMA["adj_close"] == pl.Float32
    assert SCHEMA["volume"] == pl.UInt64


def test_float32_not_float64():
    for col in ("open", "high", "low", "close", "adj_close"):
        assert SCHEMA[col] == pl.Float32, f"{col} must be Float32"


def test_nse_ticker_suffix():
    assert _nse_ticker("RELIANCE") == "RELIANCE.NS"
    assert _nse_ticker("RELIANCE.NS") == "RELIANCE.NS"


def test_canonical_columns_order():
    assert COLUMNS == [
        "date", "symbol", "open", "high", "low", "close",
        "adj_close", "volume",
    ]


def test_synthetic_parquet_roundtrip(tmp_path):
    df = pl.DataFrame(
        {
            "date": [dt.date(2024, 1, 2), dt.date(2024, 1, 3)],
            "symbol": ["RELIANCE", "RELIANCE"],
            "open": [2600.0, 2610.0],
            "high": [2620.0, 2630.0],
            "low": [2590.0, 2605.0],
            "close": [2615.0, 2625.0],
            "adj_close": [2615.0, 2625.0],
            "volume": [1_000_000, 1_200_000],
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
    path = tmp_path / "rel.parquet"
    df.write_parquet(path, compression="zstd")

    back = pl.read_parquet(path)
    assert back.shape == (2, 8)
    assert back.schema["date"] == pl.Date
    assert back.schema["close"] == pl.Float32
    assert back.schema["volume"] == pl.UInt64


def test_float32_halves_price_memory():
    n = 1_000_000
    f32 = pl.DataFrame({"close": pl.Series(np.ones(n, dtype=np.float32))})
    f64 = pl.DataFrame({"close": pl.Series(np.ones(n, dtype=np.float64))})
    assert f32.estimated_size("mb") < f64.estimated_size("mb") * 0.6
