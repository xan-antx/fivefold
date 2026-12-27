# Fivefold

Fivefold gives one clear card for each of ten large NSE stocks: buy, hold, sell or stay out, with the entry, the stop, the size and the reason in plain words. Five simple factors vote +1, 0 or -1.

It also tests that exact rule on ten years of old prices. **The honest result: the rule is not good enough to trade.** This is a learning project, not investment advice.

There are four versions. V4 is described below. **V1** decided every day. **V2** decides once a week, lets three factors choose the stock, and lets the other two set the size. **V3** is a steadier V2 for the original ten stocks: a place for each stock, a simpler trend vote, and stops that do not tighten. V2 and V3 were designed using 2016-2023 only, but earlier 2024-2026 results were already known at that time.

## New: V4 and the X-ray

**V4** owns all ten stocks by default, and the factors only make each place bigger or smaller. The **X-ray** writes one file per stock: the answer, levels, a plan with "what proves it wrong", why it moved, today's news, and how similar weeks ended before. See [V4_REPORT.md](V4_REPORT.md).

| After costs | V4 | V4 largest fall | Same ten, held | Held largest fall |
| --- | --- | --- | --- | --- |
| 2010-2015 | +44.7% | 16.7% | +115.3% | 17.2% |
| 2016-2023 | +159.9% | 19.6% | +282.3% | 34.1% |
| 2024-2026 | +9.9% | 12.7% | +17.3% | 18.8% |

V4 was designed after studying all these years, so they do not prove it. It earns less than holding, and falls less.

## Results of V1 to V3

Each period starts with ₹10,00,000. All trading costs are included. Idle cash earns nothing in this table.

| January 2024 to 24 Dec 2026 | Total return | Maximum drawdown | Calmar |
| --- | --- | --- | --- |
| **V2 on ten new stocks: the main test, run once** | **-2.0%** | **-9.4%** | **-0.07** |
| Those ten stocks, held | +26.1% | -16.9% | 0.48 |
| V2 on the original ten: a second look, not unseen | +9.8% | -9.3% | 0.34 |
| V3 on the original ten: already seen period, not a test | -1.1% | -10.9% | -0.03 |
| V1 on the original ten: unseen, run once | +4.9% | -9.6% | 0.17 |
| Original ten stocks, held | +17.3% | -18.8% | 0.29 |
| Nifty 50 | +16.4% | -15.8% | 0.33 |

V2's +9.8% needed luck: with the decision on another weekday, the middle result is +1.8%. The test that continues is the future, in `forward/`.

**V3 was also run once on 2010-2015, years before its design. It failed:**

| January 2010 to December 2015 | Total return | Maximum drawdown | Calmar |
| --- | --- | --- | --- |
| **V3 on the original ten** | **+3.1%** | **-20.4%** | **0.02** |
| Same ten stocks, held | +115.3% | -17.2% | 0.79 |
| Nifty 50 | +52.8% | -27.9% | 0.26 |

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
| `python run.py v3` | Compares V2 with four steadier candidates |
| `python run.py v3-check` | Runs the frozen V3 on all past periods, and its proofs |
| `python run.py old-pull` | Downloads 2008-2015 again (about 4 minutes) |
| `python run.py old-final` | V3 on 2010-2015. It has been run and refuses to run again |
| `python run.py v4` | V4 on all years, with its checks and proofs (about 40 seconds) |
| `python run.py xray` | Fresh X-ray files for the ten stocks, and a dated V4 prediction |
| `python run.py forward` | Writes dated predictions for the next open and scores the forward test |
| `python run.py report` | Writes `BACKTEST_REPORT.md` and `reports/` |
| `python run.py today` | Downloads fresh data to `data/live` and prints the latest V3 cards |
| `python run.py app` | Starts the website at http://localhost:8600 |
| `python run.py all` | check, test, both versions' backtests and proofs, report |

## The website

It opens on **V4 and the X-ray**. The switch at the top shows V3, V2 or V1 instead.

| Screen | What it shows with V4 |
| --- | --- |
| Today | The ten stocks: add, keep or reduce, how much, what proves it wrong, and what happened after similar weeks |
| Stocks | The X-ray of one stock: answer, plan, chart, levels, track record, why it moved, company news (information only), and an honest line |
| Time Machine | Any day since 2010 with the future not loaded. Step, play, then reveal. A fall answers "What went wrong?" |
| Performance | One period at a time, every buy and sale, and all four versions next to holding |
| Factor Lab | Switch a rule off or move a limit, on 2016-2023 only. An experiment, never saved |
| Trust Centre | The honest result, checks that pass or fail, what the rules could not show, and the saved predictions |

Python does every calculation. The JavaScript only draws. Prices are not live: the X-ray shows the day it was made. To refresh it, run `python run.py xray` after 7 PM, then restart `python run.py app`.

A new version needs one entry in `web/site.yaml`, which lists the versions and their result folders. If it works like an older version, the screens stay the same.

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
| `data/fresh/`, `data/old/` | The same for the ten new stocks, and for 2008-2015 |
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
