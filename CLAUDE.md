# Fivefold: notes for an AI assistant

Read `docs/BUILD_PROMPT.md` (exact rules), `docs/FIVEFOLD_PLAN.md` (idea) and `docs/PROGRESS.md` (state) first.

- Every setting lives in `config.yaml`. Code never hard-codes a rule number.
- Each value for day t may use only day t and earlier. No `shift(-n)`, centred windows, backfill or whole-history averages.
- `data/raw/` is never edited by hand. Proven errors are repaired through `data/raw/corrections.csv`.
- V1 is frozen in `config_frozen.yaml` (tag `v1-final`), V2 (tag `v2-final`) in `config_v2_frozen.yaml`, V3 in `config_v3_frozen.yaml`. Do not change rules because of a 2024-2026 result.
- `python run.py v2-final` has run once, like `final`. Never delete `results/v2/fresh_stocks/` to run it again.
- `python run.py old-final` has run once. Never delete `results/v3/old/` to run it again.
- **The app uses the final rules:** `FINAL_RULES.md`, `config_final.yaml` (frozen) and `final.py`. V4 (`v4.py`, `config_v4_frozen.yaml`) holds the shared engine. `xray.py` writes `reports/xray/`.
- `python run.py unseen-test` has run once. Never delete `results/final/unseen/` to run it again, and never change a rule because of it.
- The only website is `website/`, a simple trading screen for normal people. Plain words only: buy, sell, hold, wait, shares, stop loss, target. No factors, weights or version names. The five agents and the backtest are only shown in Developer mode (`details.py`), and so is the Factor Lab (`lab.py`, 2016-2023 only). They are fixed rules, never call them AI.
- `orders.py` makes every order. The website and `telegram.py` both use it, so they never disagree. Never send a real Telegram message from a test.
- Files in `forward/` are dated predictions. Never edit or delete them.
- `reports/` is written by `python run.py report`. Do not edit it by hand.
- `python run.py final` may run once. Never delete `results/unseen/` to run it again.
- Every number in a report must come from a file in `results/`.
- Run `python run.py test` before each commit.
- Keep the code simple enough for a student to explain every line aloud.
