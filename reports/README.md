# Results as plain files

Written by `python run.py report` from `results/`. Do not edit by hand. Returns, drawdowns and rates are shares: 0.05 means 5%. Money is in rupees. Each run starts with ₹10,00,000.

Start with `final_results.csv`: the final rules, which the app uses. For older versions see `results.csv`. There the column `run` links all files, the main V2 result is `v2_fresh_test`, and V3 runs start with `v3_`.

| File | What is inside |
| --- | --- |
| `final_results.csv` | The final rules on the ten stocks of the app and on the ten unseen stocks, next to holding and the Nifty |
| `final_factor_test.csv` | Each factor switched off once, no stop loss, no overall limit, higher costs |
| `final_monthly_returns.csv`, `final_daily_values.csv`, `final_trades.csv` | Returns by month, account value by day, and every buy and sale |
| `summary.json` | Which version was accepted and why, the leak test, the record of the fresh test, and the name of every run |
| `results.csv` | Every run and every comparison, with and without interest on idle cash |
| `daily_values.csv` | Account value on each day, for the strategy and each comparison |
| `monthly_returns.csv`, `yearly_returns.csv` | Returns by month and by year |
| `trades.csv` | Every trade of every run |
| `luck_test.csv` | Share of 1,000 random strategies that we beat |
| `factor_removal.csv`, `cost_stress.csv`, `refused_trades.csv` | Proofs on 2016-2023, for V1, V2 and V3 |
| `trade_log_checks.csv`, `data_checks.csv` | Quality checks |
| `swing_by_weekday_and_stock.csv` | How much V2, V3 and the other candidates change with the weekday of the decision, and with one stock left out |
| `v3_choice.json` | The four V3 candidates and the 8 checks |
| `why_v3_failed_2010_2015.json` | Exits, profit by stock, pauses and independent checks for the 2010-2015 test |
| `next_year_range.json` | A rough range for the next 12 months. Not a forecast |
| `xray/` | One X-ray file per stock, see `xray/README.md` |
| `v4_results.csv`, `v4_daily_values.csv`, `v4_every_buy_and_sale.csv`, `v4_summary.json` | V4 on 2010-2015, 2016-2023 and 2024-2026 |
| `every_year_all_versions.csv` | V1, V2, V3, V4, holding and the Nifty, year by year |
| `diagnosis_v1.json` | Why V1 is weak: turnover, costs, cash, exits, profit by factor |
| `examples_and_exits_v2.json` | V2 exits, profit by stock, a winning and a losing trade, and one real card |

Interest means the RBI repo rate minus 1 percentage point. It is not trading skill. "Second look" means the period was already known, so it is not unseen.
