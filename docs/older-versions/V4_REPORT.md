# V4 and the X-ray

**This describes an older version. The app now uses the final rules: see `FINAL_RULES.md` and the first part of `BACKTEST_REPORT.md`.**

Read this first.

## 1. The answer in five lines

1. V4 has all six changes. It is much better than V3: ₹10 lakh from 2010 becomes **₹41.3 lakh**, against ₹18.3 lakh for V3.
2. It still earns less than holding the same ten stocks (₹96.5 lakh) and less than the Nifty 50 (₹48.7 lakh).
3. Its largest fall was smaller than holding in all three periods. That is what it does well.
4. It passed 4 of the 9 checks written down first. So it is not proven, and it was not tuned afterwards.
5. The X-ray is ready: one data file for each of the ten stocks, in `reports/xray/`.

## 2. Results, after costs, without interest on cash

| Period | V4 | V4 largest fall | Held | Held largest fall | Same cash share | V3 |
| --- | --- | --- | --- | --- | --- | --- |
| 2010-2015 | +44.7% | 16.7% | +115.3% | 17.2% | +86.6% | +3.1% |
| 2016-2023 | +159.9% | 19.6% | +282.3% | 34.1% | +211.7% | +79.5% |
| 2024-2026 | +9.9% | 12.7% | +17.3% | 18.8% | +11.5% | -1.1% |

| Check, written down first | 2010-2015 | 2016-2023 | 2024-2026 |
| --- | --- | --- | --- |
| Earns at least 80% of holding | no | no | no |
| Smaller largest fall than holding | yes | yes | yes |
| Better Calmar than the same cash share | no | yes | no |

**Important:** the six changes came from studying these same years. So even the good numbers do not prove V4. The stocks were chosen today, which flatters V4 and holding.

## 3. What each new rule did

Return of V4 when one rule is switched off:

| | 2010-2015 | 2016-2023 | 2024-2026 | Meaning |
| --- | --- | --- | --- | --- |
| **V4, all rules** | +44.7% | +159.9% | +9.9% | |
| Without the half sale | +101.6% | +288.4% | +13.6% | **It costs the most.** But without it the largest fall in 2016-2023 is 33.3%, not 19.6% |
| Without the Fear rule | +41.6% | +154.6% | +9.3% | Turning Fear around helped a little, all three times |
| Without the dip rule | +44.2% | +153.6% | +9.8% | Helped a little |
| Without the Delivery rule | +46.8% | +163.4% | +10.3% | Delivery hurt a little, all three times |

- Most of the gain over V3 comes from one idea: **own the stocks by default**. On average 67% to 75% of the money is invested.
- The signals add almost nothing. 1,000 copies of V4 with its signals moved to random dates did about as well: V4 beat 60%, 46% and 54% of them on Calmar.

**The real choice is yours, and it is about risk, not skill.** With the half sale you give up a large part of the return for smaller falls. Without it, V4 is nearly the same as holding.

## 4. Checks on the program

- The leak test passed for 30 dates, with the future cut off and with it scrambled.
- The account of every day was rebuilt from the list of buys and sales. It matched.
- V1, V2 and V3 did not change.

## 5. What V4 gives up

It has no limit for the whole account any more. Its worst month was -9.1%, and 14 of 204 months were below -4%. The old plan promised a -4% month limit and a -12% account limit. **If the hackathon asks for a loss limit, check this before you submit.**

## 6. The X-ray

Each file has seven parts: the answer in one line, levels, the plan with "what proves it wrong", why it moved, company numbers and news of today, the track record, and an honest line. The website shows them: run `python run.py app`.

What I found today, with data until 24 December 2026:

- The model would **add** SBIN and BHARTIARTL, and keep the other eight.
- **No stock shows a strong edge.** Seven say "no clear edge" and three say "weak".
- News is information only. It never votes. A headline is shown only if it names the company, because Yahoo mixed State Bank of India with a Japanese company called SBI. SBIN and ITC have no headlines today for that reason.

Update the files, and write the next dated prediction, each evening after 7 PM:

```powershell
.venv\Scripts\python run.py xray
```

## 7. What you must do

1. **Submit before 7:00 PM IST today.** Nothing was pushed. The work is on the branch `v4`.
2. **Open the website** with `python run.py app` and click through every page.
3. **Check the loss-limit question** in section 5.
4. **Learn `DEFENSE_GUIDE.md`, section 0,** and record the video with `DEMO_SCRIPT.md`.
