# X-ray files for the dashboard

Made by `python run.py xray`. One file per stock, plus `index.json` with the short list for the home screen. Run it each evening after 7 PM. Money is in rupees. Shares and returns are parts of one: 0.09 means 9%. `null` means "not known", so show "not available".

| Key | Show it as |
| --- | --- |
| `1_answer` | The big line on top. `action` is ADD, KEEP or REDUCE |
| `2_levels` | A price ladder: `resistance` above the price, `support` below. `distance` is from the last close. Also the usual daily move |
| `3_plan` | The place now and the place wanted, `reasons`, and the box "What proves it wrong". If `level_broken` is true, only half is held |
| `4_why_it_moved` | Returns next to the Nifty, and the three largest moves with `in_words` |
| `5_company_today` | Company numbers and headlines, with source and time. Label it "Information only. It does not vote" |
| `6_track_record` | "When it looked like this before": how many similar weeks, how often it rose, the average, the worst and the best, next to an ordinary week |
| `7_honest_line` | Always show it, at the bottom of the page |
| `chart` | 250 days of close, 50-day average and 200-day average |

`confidence` has four values: `too few cases`, `no clear edge`, `weak`, `noticeable`.

Please keep: the date `uses_data_until`, the honest line, and "A learning project, not investment advice".
