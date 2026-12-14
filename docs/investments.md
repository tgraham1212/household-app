# Investments

The Investments tab shows how your investment accounts are doing: every holding rolled up
across accounts (Holdings), the return of each account and of all of them against the
S&P 500 (Performance), and every trade sold with an estimate of the tax on it (Trades). The
figures are worked out from what Plaid reads from your brokers and from daily market prices
read from Tiingo. Nothing here can change anything at a broker (`docs/read-only.md`).

- **Code:** `engine/household/sources/tiingo.py` (reading prices from Tiingo),
  `engine/household/calculations/prices.py` (a security's price on a day, Calc 10),
  `tools/set_tiingo_key.py` (adding the Tiingo key)
- **Runs:** prices are read during a refresh you start; every other figure is worked out
  each time a view is opened, on what the profile holds then
- **Tests:** `tests/test_market_prices.py`, `tests/test_secrets.py`

## Where the data comes from

| What | From | When |
|---|---|---|
| Positions: what each account holds, with the broker's price, value and cost | Plaid (`docs/connected-accounts.md`) | Each refresh, kept one record per day |
| Activity: buys, sales, dividends, money put in and taken out | Plaid, 24 months back on the first refresh | Each refresh |
| Daily prices of every symbol held, and of `SPY`, an S&P 500 fund | Tiingo | Each refresh, for the days not yet held |

### Market prices from Tiingo

Tiingo is a free service for end-of-day market prices. The app asks it, one symbol at a
time, for the daily close, the close adjusted for splits and dividends, and the split
factor (Calc 10). Each request is a GET that carries only the symbol, a start date and an
end date, with the app's key in a header. No account, amount or number of shares is sent
(`docs/privacy.md`).

**Adding the key.** Make a free account at Tiingo, copy your key from its API page, then
run this from the project folder:

```
uv run python -m tools.set_tiingo_key
```

Paste the key when asked. It is not shown as you paste it, and it is stored only in Windows
Credential Manager, as `tiingo-key` under the name `HouseholdApp`. Until a key is held, a
refresh says that market prices were not read, and values use your broker's own prices.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above.
