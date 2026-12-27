# Fivefold

Fivefold gives one clear card for each of ten large NSE stocks: buy, hold, sell or stay out, with the entry, the stop, the size and the reason in plain words. Five simple factors vote +1, 0 or -1.

It also tests that exact rule on ten years of old prices. **The honest result: the rule is not good enough to trade.** This is a learning project, not investment advice.

There are two versions. **V1** decided every day. **V2** decides once a week, lets three factors choose the stock, and lets the other two set the size. V2 was designed using 2016-2023 only, but V1's 2024-2026 result was already known at that time.

## Results

Each period starts with ₹10,00,000. All trading costs are included. Idle cash earns nothing in this table.

| January 2024 to 24 Dec 2026 | Total return | Maximum drawdown | Calmar |
| --- | --- | --- | --- |
| **V2 on ten new stocks: the main test, run once** | **-2.0%** | **-9.4%** | **-0.07** |
| Those ten stocks, held | +26.1% | -16.9% | 0.48 |
| V2 on the original ten: a second look, not unseen | +9.8% | -9.3% | 0.34 |
| V1 on the original ten: unseen, run once | +4.9% | -9.6% | 0.17 |
| Original ten stocks, held | +17.3% | -18.8% | 0.29 |
| Nifty 50 | +16.4% | -15.8% | 0.33 |

*Maximum drawdown* is the largest fall from a peak. *Calmar* is yearly return divided by maximum drawdown. Everything else, with and without interest on idle cash, is in [BACKTEST_REPORT.md](BACKTEST_REPORT.md), and as CSV and JSON files in [reports/](reports/README.md).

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

`all` works offline from the saved data. `app` starts the website. Open http://localhost:8600 in a browser. It works without the internet.

## Commands

| Command | What it does |
| --- | --- |
| `python run.py pull` | Downloads all raw data again (about 10 minutes the first time) |
| `python run.py check` | Looks for errors in the saved data |
| `python run.py test` | Runs the automatic tests |
| `python run.py backtest` | Runs V1 on development and validation |
| `python run.py proofs` | Runs the six proofs for V1 on 2016-2023 |
| `python run.py v2` | Compares V1 with the three V2 versions and applies the acceptance rule |
| `python run.py v2-proofs` | Runs the six proofs for V2 |
| `python run.py v2-pull` | Downloads the ten new stocks again (about 4 minutes) |
| `python run.py v2-final` | The fresh V2 test. It has been run and refuses to run again |
| `python run.py final` | The unseen V1 test. It has been run and refuses to run again |
| `python run.py report` | Writes `BACKTEST_REPORT.md` and `reports/` |
| `python run.py today` | Downloads fresh data to `data/live` and prints the latest V2 cards |
| `python run.py app` | Starts the website at http://localhost:8600 |
| `python run.py all` | check, test, both versions' backtests and proofs, report |

## The website

| Screen | What it shows |
| --- | --- |
| Today | What to do at the next open, the market mood, and one card per stock |
| Stocks | Candles with our trades and stop, the five votes explained, and the risk numbers |
| Time Machine | Any past day with the future not loaded. Step, play, then reveal. Losing trades answer "What went wrong?" |
| Performance | One test at a time: growth, falls, months, years against the target, and a searchable trade log. Also V1 next to V2 |
| Factor Lab | Switch factors off or move a limit, on 2016-2023 only. An experiment, never saved |
| Trust Centre | The honest result, the checks that pass or fail, and what the strategy could not show |

The switch at the top changes between V2 and V1. Python does every calculation. The JavaScript only draws. The cards use the saved data up to 24 December 2026, not live prices. For fresh cards, use `python run.py today`.

A new version needs one entry in `web/site.yaml`, which lists the versions and their result folders. The screens stay the same.

The site uses [TradingView Lightweight Charts](https://www.tradingview.com/) (Apache 2.0), Lucide icons (ISC), and the fonts Geist and Schibsted Grotesk (OFL). All are stored in `web/static/` with their licences.

## How it works

1. **Data.** Prices from Yahoo Finance, delivery data from NSE, page views from Wikipedia.
2. **Five factors.** Trend with volume, relative strength, delivery conviction, market fear, crowd panic.
3. **Decision (V2).** Once a week, add the first three votes. Buy at +1 or more, sell at -1 or less. The last two votes make a new buy full size, half size or zero.
4. **Risk.** At most 5 stocks, 20% of the money in each, and a planned loss of 1% per trade. A stop follows the price up.
5. **Trades.** Decide after the close, trade at the next open, pay realistic costs.

The V1 settings are in `config.yaml`, with a frozen copy in `config_frozen.yaml`. V2 is `config_v2_frozen.yaml`.

## Folders

| Place | What is inside |
| --- | --- |
| `src/fivefold/` | The code, one job per file |
| `web/` | The website: a small Flask server, and plain HTML, CSS and JavaScript |
| `design-system/` | Colours, type and layout rules of the website |
| `tests/` | Automatic tests with hand-worked numbers |
| `data/raw/` | Saved data, with sources and SHA-256 in `manifest.json` and our repairs in `corrections.csv` |
| `data/fresh/` | The same for the ten new stocks |
| `data/rates/`, `data/calendar/` | RBI repo rate history with its source, and the last trading day of each week |
| `results/` | Every number used in the reports. V2 is in `results/v2/` |
| `reports/` | All V1 and V2 results as plain CSV and JSON files |
| `tools/` | The three stop settings we tried, the V1 diagnosis, and the real examples used in the guides |

## Telegram (optional, off by default)

`python run.py today` can also send the cards. Set `FIVEFOLD_TELEGRAM` to `dry-run` to see how many messages would be sent, or to `send` to really send them. The token and chat id come from `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Never put them in a file here.

## Limits

- The fresh test uses new stocks but the same market period as V1's test.
- All stocks were chosen today, so they all survived (*survivorship bias*). Holding the same stocks has the same bias, so compare against that.
- Slippage is a fixed 0.05%. Real fills can be worse. Taxes on profit are not included.
- Yahoo misses three real trading sessions (2015-11-11, 2019-02-13, 2019-03-29), 19 India VIX values and 8 Nifty values.
- The Wikipedia pages are in English and read worldwide, so foreign news can trigger the panic vote.
- Nothing here places real orders.
