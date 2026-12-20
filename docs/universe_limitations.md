# Universe Limitations

The point-in-time filter in `universe.py` enforces three invariants:

1. **No lookahead** — a symbol whose first data is after `as_of` cannot
   appear in the universe for `as_of`.
2. **Traded on `as_of`** — the symbol must have a bar on the exact date.
3. **Sufficient history and liquidity** — at least `min_history_days`
   bars, trailing ADV >= `min_adv_cr` crores.

## What this does NOT fix

**Survivorship bias in the symbol list.**

A true survivorship-bias-free universe requires the *historical
constituent list* of an index (e.g. Nifty 200 as it stood on 2020-01-01,
including companies that were later delisted or removed). Free sources
do not provide this:

- **yfinance** only returns currently listed symbols. Delisted names
  return empty or error.
- **NSE public archives** provide daily snapshots but not a clean
  historical constituent series for every index.

So the universe here is *point-in-time eligible* over the symbols that
exist in the source today. A company delisted in 2022 is missing from
the panel entirely — the filter never sees it.

## How to close the gap

1. **Paid constituent history** — NSE Indices / Bloomberg / Refinitiv
   provide historical index membership.
2. **Manual constituent snapshots** — scrape NSE index factsheets
   periodically and store dated snapshots.
3. **Delisted-symbol list** — NSE publishes a delisted companies list;
   ingest it and add those symbols to the panel with their end dates.

The `build_universe` signature is designed so that a constituent-history
source can be passed in as an additional filter without changing the
no-lookahead logic.
