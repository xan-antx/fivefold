# Fivefold: notes for an AI assistant

Read `BUILD_PROMPT.md` (exact rules), `FIVEFOLD_PLAN.md` (idea) and `PROGRESS.md` (state) first.

- Every setting lives in `config.yaml`. Code never hard-codes a rule number.
- Each value for day t may use only day t and earlier. No `shift(-n)`, centred windows, backfill or whole-history averages.
- `data/raw/` is never edited by hand. Proven errors are repaired through `data/raw/corrections.csv`.
- The strategy is frozen in `config_frozen.yaml`. Do not change rules because of the unseen result.
- `python run.py final` may run once. Never delete `results/unseen/` to run it again.
- Every number in a report must come from a file in `results/`.
- Run `python run.py test` before each commit.
- Keep the code simple enough for a student to explain every line aloud.
