# Fivefold

Fivefold looks at 10 large NSE stocks once a day, after the market closes. Five simple factors each vote +1, 0 or -1. The average vote decides what to buy, hold or sell at the next open. Every card shows the entry, the stop, the size and the reason in plain words.

It also tests that exact rule on ten years of old prices. **The honest result: it lost less in bad times, but it earned far less than simply holding the same stocks.** This is a learning project, not investment advice.

## Results

Each period starts with ₹10,00,000. All trading costs are included.

| Unseen test, Jan 2024 to 24 Dec 2026 | Total return | Maximum drawdown | Calmar |
| --- | --- | --- | --- |
| Fivefold | +4.9% | -9.6% | 0.17 |
| Same 10 stocks, held | +17.3% | -18.8% | 0.29 |
| Nifty 50 | +16.4% | -15.8% | 0.33 |

*Maximum drawdown* is the largest fall from a peak. *Calmar* is yearly return divided by maximum drawdown. The rules were frozen in git before this test, and the test was run once. All periods, months and proofs are in [BACKTEST_REPORT.md](BACKTEST_REPORT.md).

## Setup

You need Python 3.11 or newer.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py all
.venv\Scripts\python run.py app
```

Mac:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py all
.venv/bin/python run.py app
```

`all` works offline from the saved data. The dashboard opens at http://localhost:8501.

## Commands

| Command | What it does |
| --- | --- |
| `python run.py pull` | Downloads all raw data again (about 10 minutes the first time) |
| `python run.py check` | Looks for errors in the saved data |
| `python run.py test` | Runs the automatic tests |
| `python run.py backtest` | Runs development and validation |
| `python run.py proofs` | Runs the six proofs on 2016-2023 |
| `python run.py final` | The unseen test. It has been run and refuses to run again |
| `python run.py report` | Writes `BACKTEST_REPORT.md` |
| `python run.py today` | Downloads fresh data to `data/live` and prints the latest cards |
| `python run.py app` | Opens the dashboard |
| `python run.py all` | check, test, backtest, proofs, report |

## How it works

1. **Data.** Prices from Yahoo Finance, delivery data from NSE, page views from Wikipedia.
2. **Five factors.** Trend with volume, relative strength, delivery conviction, market fear, crowd panic.
3. **Decision.** Buy at a score of +0.4 or more, if the stock's own votes agree. Sell at -0.2 or less.
4. **Risk.** At most 5 stocks, 20% of the money in each, and a planned loss of 1% per trade. A stop follows the price up.
5. **Trades.** Decide after the close, trade at the next open, pay realistic costs.

Every setting is in `config.yaml`. The frozen copy is `config_frozen.yaml`.

## Folders

| Place | What is inside |
| --- | --- |
| `src/fivefold/` | The code, one job per file |
| `tests/` | Automatic tests with hand-worked numbers |
| `data/raw/` | Saved data, with sources and SHA-256 in `manifest.json` and our repairs in `corrections.csv` |
| `results/` | Every number used in the reports |
| `tools/` | The three settings we tried, and the real examples used in the guides |

## Telegram (optional, off by default)

`python run.py today` can also send the cards. Set `FIVEFOLD_TELEGRAM` to `dry-run` to see how many messages would be sent, or to `send` to really send them. The token and chat id come from `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Never put them in a file here.

## Limits

- The 10 stocks were chosen today, so they all survived (*survivorship bias*). Holding the same 10 stocks has the same bias, so compare against that.
- Slippage is a fixed 0.05%. Real fills can be worse. Taxes on profit are not included.
- Yahoo misses three real trading sessions (2015-11-11, 2019-02-13, 2019-03-29), 19 India VIX values and 8 Nifty values.
- The Wikipedia pages are in English and read worldwide, so foreign news can trigger the panic vote.
- Nothing here places real orders.
