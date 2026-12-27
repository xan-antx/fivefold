// Trust Centre: the honest result first, then what was checked, then what the strategy could not show.
import { day, fall, gainPercent, get, html, icon, number, passed, percent, plural, put, share, tag, term, word } from "../ui.js";

const check = (title, ok, sentence, more) => html`<li class="proof"><details><summary><span class="proof-word">${passed(ok)}</span><span class="proof-text"><b>${title}</b><span>${sentence}</span></span>${icon("chevron-right")}</summary><div class="proof-more">${more}</div></details></li>`;
const finding = (title, item, more) => html`<li class="proof"><details><summary><span class="proof-word">${word(item.word)}</span><span class="proof-text"><b>${title}</b><span>${item.sentence}</span></span>${icon("chevron-right")}</summary><div class="proof-more">${more}</div></details></li>`;

const factorTable = (f) => html`<p class="note">Each factor is removed once and the test runs again. If the ${term("Calmar")} ratio drops without it, it helped. A gain under ${number(f.cutoff, 2)} counts as weak.</p>
  <table class="table stack"><thead><tr><th scope="col">Factor</th><th scope="col">Calmar without it</th><th scope="col">What it added</th><th scope="col">Return without it</th><th scope="col">Verdict</th></tr></thead><tbody>
  <tr class="ours"><th scope="row">All five factors</th><td data-label="Calmar">${number(f.normal.calmar, 2)}</td><td></td><td data-label="Return">${gainPercent(f.normal.total_return)}</td><td></td></tr>
  ${f.rows.map((r) => html`<tr><th scope="row">${r.name}</th><td data-label="Calmar without it">${number(r.calmar, 2)}</td><td data-label="What it added">${number(r.calmar_change, 2, true)}</td><td data-label="Return without it">${gainPercent(r.total_return)}</td><td data-label="Verdict">${word(r.word)}</td></tr>`)}</tbody></table>`;

const histogram = (h, title) => html`<figure class="histogram"><svg viewBox="0 0 400 110" preserveAspectRatio="none" role="img" aria-label="${title}: Fivefold made ${percent(h.ours)}, random strategies made between ${percent(h.low)} and ${percent(h.high)}">
  ${h.bars.map((b, n) => html`<rect x="${n * 10 + 1}" y="${100 - b.height * 96}" width="8" height="${b.height * 96}"><title>${percent(b.from, 0)} to ${percent(b.to, 0)}: ${plural(b.count, "strategy").replace("strategys", "strategies")}</title></rect>`)}
  <line x1="0" x2="400" y1="100" y2="100"/></svg><span class="histogram-mark" style="left:${h.place * 100}%"><b>Fivefold ${percent(h.ours)}</b></span>
  <figcaption><span>${percent(h.low, 0)}</span><span>Total return of random strategies</span><span>${percent(h.high, 0)}</span></figcaption></figure>`;
const luckBlock = (l) => html`<p class="note">Random strategies trade as often as we do, for about as long, with the same limits and costs. The percentage is how many of them we beat.</p>
  ${l.rows.map((r) => html`<section class="luck"><h3>${r.name}</h3>${histogram(r.histogram, r.name)}<dl class="lines">
    <div><dt>Beat on ${term("Calmar")}</dt><dd>${share(r.percentile.calmar, 1)} ${word(r.word)}</dd></div><div><dt>Beat on total return</dt><dd>${share(r.percentile.total_return, 1)}</dd></div><div><dt>Beat on maximum drawdown</dt><dd>${share(r.percentile.max_drawdown, 1)}</dd></div></dl></section>`)}`;

const costTable = (c) => html`<table class="table stack"><thead><tr><th scope="col">Test, 2016-2023</th><th scope="col">Total return</th><th scope="col">${term("Maximum drawdown")}</th><th scope="col">${term("Calmar")}</th><th scope="col">Trades</th></tr></thead><tbody>
  ${c.rows.map((r) => html`<tr><th scope="row">${r.name}</th><td data-label="Total return">${gainPercent(r.total_return)}</td><td data-label="Maximum drawdown">${fall(r.max_drawdown)}</td><td data-label="Calmar">${number(r.calmar, 2)}</td><td data-label="Trades">${number(r.trades)}</td></tr>`)}</tbody></table>`;

const refusedTable = (r) => html`<p class="note">The limits blocked a buy on ${number(r.refused_days)} stock-days. A stock blocked many days in a row counts once here.</p><table class="table stack"><thead><tr><th scope="col">Group</th><th scope="col">Trades</th><th scope="col">Average return</th><th scope="col">${term("Win rate")}</th></tr></thead><tbody>
  ${r.rows.map((row, n) => html`<tr class="${n ? n > 1 ? "inside" : "" : "ours"}"><th scope="row">${row.name}${row.better ? html`<small>did better than our own trades</small>` : ""}</th><td data-label="Trades">${number(row.trades)}</td><td data-label="Average return">${gainPercent(row.average_return, 2)}</td><td data-label="Win rate">${share(row.win_rate)}</td></tr>`)}</tbody></table>`;

const checkList = (c) => html`<ul class="ticks">${c.rows.map((r) => html`<li>${icon(r.status === "pass" ? "check" : "circle-alert")}<span>${r.check} <small>${r.where}${r.status === "pass" ? "" : `: ${r.detail || "failed"}`}</small></span></li>`)}</ul>
  <h3>${plural(c.remarks.length, "remark")} from ${number(c.data_checks)} data checks</h3><p class="note">A remark is something to look at, not a failure. Proven price errors are repaired only through corrections.csv.</p>
  <ul class="ticks remarks">${c.remarks.map((r) => html`<li>${icon("info")}<span>${r.check} <small>${r.detail}</small></span></li>`)}</ul>`;

export async function render(main, { version, info, still }) {
  const d = await get("trust", { version });
  if (!still()) return;
  const r = d.result;
  put(main, html`<div>
    <header class="head tool"><h1>Trust Centre</h1><p class="lede">Two questions, kept apart. Is the test honest? And is the strategy any good?</p></header>
    <section class="verdict-main panel" aria-labelledby="honest"><div><p class="period-tag">${tag(r.tag)}<span class="note">${r.short}</span></p>
      <h2 id="honest" class="answer">${r.sentence}</h2><p>${r.second}</p></div>
      <dl class="versus"><div><dt>${info.name}</dt><dd>${gainPercent(r.ours.total_return)}</dd></div><div><dt>Same stocks, held</dt><dd>${gainPercent(r.held.total_return)}</dd></div><div><dt>Nifty 50</dt><dd>${gainPercent(r.nifty.total_return)}</dd></div></dl></section>
    <section class="section"><div class="section-head"><h2>Is the test honest?</h2><p class="note">Integrity checks pass or fail.</p></div><ul class="proofs">
      ${check("It cannot see the future", d.leak.passed, d.leak.sentence, html`<p class="note">Dates tested: ${d.leak.dates.map((x) => day(x.date)).join(", ")}.</p>`)}
      ${check("The data and the trade log add up", d.checks.passed, d.checks.sentence, checkList(d.checks))}
      ${check("The rules did not change after the freeze", d.frozen.passed, `${d.frozen.file} ${d.frozen.passed ? "still matches" : "does not match"} the fingerprint saved before the final test. Checked just now.`,
        html`<p class="note code">SHA-256 ${d.frozen.sha256}</p>${r.record.run_at ? html`<p class="note">The final test ran once, at ${r.record.run_at.replace("T", " ").slice(0, 16)} IST, from commit ${r.record.commit.slice(0, 7)}.</p>` : ""}`)}
      ${d.tests ? check("The program passes its own tests", d.tests.passed, `Last run: ${d.tests.summary.replace(/ in [\d.]+s/g, "").replace(" + ", " and ")}.`, html`<p class="note">Run them again with “python run.py test”.</p>`) : ""}</ul></section>
    <section class="section"><div class="section-head"><h2>Is the strategy any good?</h2><p class="note">Findings on 2016-2023, plus the final tests for luck.</p></div><ul class="proofs">
      ${finding("Did each factor help?", d.factors, factorTable(d.factors))}
      ${finding("Is it better than luck?", d.luck, luckBlock(d.luck))}
      ${finding("Does it survive higher costs and late trades?", d.costs, costTable(d.costs))}
      ${finding("Did the limits block the right trades?", d.refused, refusedTable(d.refused))}</ul></section>
    <p class="note section">Source: ${d.file}. The words helped, weak and did not help follow fixed levels in web/site.yaml.</p></div>`);
}
