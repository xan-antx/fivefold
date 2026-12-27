// Performance: one saved test at a time, so that periods are never mixed. Also V1 next to V2.
import { KEYS, lines, link } from "../charts.js";
import { day, empty, fall, gainMoney, gainPercent, get, html, icon, money, number, onSegment, percent, plural, put, segments, share, tag, term } from "../ui.js";
import { FILLS, openTrade, REASONS } from "../trade.js";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const ratio = (v) => number(v, 2);

const results = (rows, first) => html`<table class="table narrow"><thead><tr><th scope="col">${first}</th><th scope="col">Total return</th><th scope="col">${term("Yearly return")}</th><th scope="col">${term("Maximum drawdown")}</th><th scope="col">${term("Calmar")}</th></tr></thead>
  <tbody>${rows.map((r, n) => html`<tr class="${n ? "" : "ours"}"><th scope="row">${r.name === "Same stocks, same cash share" ? term("Same cash share", r.name) : r.name}</th><td data-label="Total return">${gainPercent(r.total_return)}</td>
    <td data-label="Yearly return">${gainPercent(r.yearly_return)}</td><td data-label="Maximum drawdown">${fall(r.max_drawdown)}</td><td data-label="Calmar">${ratio(r.calmar)}</td></tr>`)}</tbody></table>`;

const cell = (c, target) => c == null ? html`<td class="none">·</td>` : html`<td class="heat ${c.level > 0 ? "up" : c.level < 0 ? "down" : ""}" style="--level:${Math.abs(c.level)}">${number(c.value * 100, 1, true)}${c.value >= target ? html`<i title="Reached the monthly target"></i>` : ""}</td>`;
function monthTable(d) {   // on a phone the table turns on its side
  const wide = html`<table class="months wide"><thead><tr><th scope="col">Year</th>${MONTHS.map((m) => html`<th scope="col">${m}</th>`)}<th scope="col">Year total</th></tr></thead>
    <tbody>${d.months.map((y) => html`<tr><th scope="row">${y.year}</th>${y.months.map((c) => cell(c, d.month_target))}${cell(y.total, 9)}</tr>`)}</tbody></table>`;
  const tall = html`<table class="months tall"><thead><tr><th scope="col"><span class="sr">Month</span></th>${d.months.map((y) => html`<th scope="col">${y.year}</th>`)}</tr></thead>
    <tbody>${MONTHS.map((m, n) => html`<tr><th scope="row">${m}</th>${d.months.map((y) => cell(y.months[n], d.month_target))}</tr>`)}<tr><th scope="row">Total</th>${d.months.map((y) => cell(y.total, 9))}</tr></tbody></table>`;
  return html`${wide}${tall}`;
}

function yearTable(d) {
  const reach = Math.max(d.year_target, ...d.years.map((y) => Math.abs(y.strategy))) * 1.08, half = d.years.some((y) => y.strategy < 0);
  const at = (v) => half ? 50 + v / reach * 50 : v / reach * 100;
  return html`<table class="table stack years"><thead><tr><th scope="col">Year</th><th scope="col">Profit or loss</th><th scope="col">Return</th><th scope="col" class="text">Against the ${percent(d.year_target, 0)} target</th><th scope="col">Stocks held</th><th scope="col">Nifty 50</th></tr></thead>
    <tbody>${d.years.map((y) => html`<tr><th scope="row">${y.year}</th><td data-label="Profit or loss">${gainMoney(y.profit)}</td><td data-label="Return">${gainPercent(y.strategy)}</td>
      <td class="text" data-label="Against ${percent(d.year_target, 0)}"><span class="reach"><span class="reach-bar" aria-hidden="true"><i class="${y.strategy < 0 ? "minus" : ""}" style="left:${Math.min(at(0), at(y.strategy))}%;width:${Math.abs(at(y.strategy) - at(0))}%"></i><b style="left:${at(d.year_target)}%"></b></span>${y.target_hit ? "Reached" : "Missed"}</span></td>
      <td data-label="Stocks held">${gainPercent(y.buy_and_hold)}</td><td data-label="Nifty 50">${gainPercent(y.nifty)}</td></tr>`)}</tbody></table>`;
}

const stat = (name, value, note) => html`<div><dt>${name}</dt><dd>${value}</dd><dd class="note">${note}</dd></div>`;

// The two kinds of log: whole trades (V1 to V3), or every single buy and sale (V4).
const LOGS = {
  votes: { title: "Trade log", word: "trade", first: "entry_date", kind: "trade", endings: REASONS, any: "Any ending", ending: "exit_reason",
    choices: [["all", "All"], ["won", "Made money"], ["lost", "Lost money"]], test: (t, id) => (t.profit > 0) === (id === "won"),
    words: (t) => [t.stock, t.company, t.entry_date, t.exit_date, day(t.entry_date), day(t.exit_date)], more: (t) => t.profit < 0 ? "What went wrong?" : "Details",
    columns: [["company", "Stock", "text"], ["entry_date", "Bought"], ["exit_date", "Sold"], ["exit_reason", "Why it ended", "text"], ["sessions_held", "Sessions"], ["return", "Return"], ["profit", "Profit after costs"]],
    cells: (t) => html`<th scope="row">${t.company}</th><td data-label="Bought">${day(t.entry_date)}</td><td data-label="${t.exit_reason === "open at end" ? "Valued" : "Sold"}">${day(t.exit_date)}</td><td class="text" data-label="Why it ended">${REASONS[t.exit_reason]}</td>
      <td data-label="Sessions">${number(t.sessions_held)}</td><td data-label="Return">${gainPercent(t.return)}</td><td data-label="Profit">${gainMoney(t.profit)}</td>` },
  places: { title: "Every buy and sale", word: "order", first: "date", kind: "fill", endings: FILLS, any: "Any reason", ending: "reason",
    choices: [["all", "All"], ["buy", "Buys"], ["sell", "Sales"]], test: (t, id) => t.side === id,
    words: (t) => [t.stock, t.company, t.date, day(t.date)], more: (t) => t.reason.startsWith("level broken") ? "Did it help?" : "Details",
    columns: [["company", "Stock", "text"], ["date", "Date"], ["side", "Side"], ["reason", "Why", "text"], ["shares", "Shares"], ["price", "Price"], ["value", "Value"]],
    cells: (t) => html`<th scope="row">${t.company}</th><td data-label="On">${day(t.date)}</td><td data-label="Side">${t.side === "buy" ? "Bought" : "Sold"}</td><td class="text" data-label="Why">${FILLS[t.reason]}</td>
      <td data-label="Shares">${number(t.shares)}</td><td data-label="Price">${money(t.price, 2)}</td><td data-label="Value">${money(t.value)}</td>` },
};

function tradeLog(section, run, kind, trades) {
  const log = LOGS[kind], state = { text: "", result: "all", reason: "all", key: log.first, down: true, shown: innerWidth < 760 ? 8 : 20 };
  put(section, html`<div class="section-head"><h2>${log.title}</h2><p class="note" id="log-count" role="status"></p></div>
    <div class="filters"><label class="search"><span class="sr">Search by stock or date</span>${icon("search")}<input type="search" id="log-search" placeholder="Search a stock or a date, such as 2025-03"></label>
      ${segments("Show", log.choices, "all")}
      <label class="field"><span class="sr">Reason</span><select id="log-reason"><option value="all">${log.any}</option>${Object.entries(log.endings).map(([id, name]) => html`<option value="${id}">${name}</option>`)}</select></label></div>
    <div id="log-body"></div>`);
  const body = section.querySelector("#log-body");
  function draw() {
    const words = state.text.toLowerCase().split(/\s+/).filter(Boolean);
    const found = trades.filter((t) => (state.result === "all" || log.test(t, state.result)) && (state.reason === "all" || t[log.ending] === state.reason)
      && words.every((w) => log.words(t).join(" ").toLowerCase().includes(w)));
    found.sort((a, b) => (a[state.key] < b[state.key] ? -1 : a[state.key] > b[state.key] ? 1 : a.number - b.number) * (state.down ? -1 : 1));
    section.querySelector("#log-count").textContent = `${number(found.length)} of ${plural(trades.length, log.word)}`;
    if (!found.length) { put(body, empty(`No ${log.word} matches`, `Try another stock, another date, or “${log.any}”.`)); return; }
    put(body, html`<table class="table stack log log-${kind}"><thead><tr>${log.columns.map(([key, name, look]) => html`<th scope="col" class="${look || ""}" aria-sort="${state.key === key ? state.down ? "descending" : "ascending" : "none"}"><button type="button" class="sort" data-key="${key}">${name}${state.key === key ? icon(state.down ? "arrow-down" : "arrow-up") : ""}</button></th>`)}<th scope="col"><span class="sr">Details</span></th></tr></thead>
      <tbody>${found.slice(0, state.shown).map((t) => html`<tr>${log.cells(t)}<td><button type="button" class="link" data-number="${t.number}">${log.more(t)}<span class="sr"> ${t.company}, ${day(t[log.first])}</span></button></td></tr>`)}</tbody></table>
      ${found.length > state.shown ? html`<button type="button" class="button more" data-more>Show ${Math.min(40, found.length - state.shown)} more</button>` : ""}`);
  }
  section.addEventListener("input", (event) => { if (event.target.id === "log-search") { state.text = event.target.value; state.shown = 20; draw(); } });
  section.addEventListener("change", (event) => { if (event.target.id === "log-reason") { state.reason = event.target.value; state.shown = 20; draw(); } });
  onSegment(section.querySelector(".segments"), (id) => { state.result = id; state.shown = 20; draw(); });
  body.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.number) return openTrade(run, button.dataset.number, log.kind);
    if (button.dataset.key) {
      state.down = state.key === button.dataset.key ? !state.down : true;
      state.key = button.dataset.key;
      draw();
      return body.querySelector(`[data-key="${state.key}"]`).focus();
    }
    state.shown += 40;
    draw();
  });
  draw();
}

const tradeStats = (s) => html`${stat("Trades", number(s.trades), `held ${number(s.median_sessions_held, s.median_sessions_held % 1 ? 1 : 0)} sessions, median`)}
  ${stat(term("Win rate"), share(s.win_rate), `average win ${money(s.average_win)}, loss ${money(s.average_loss)}`)}
  ${stat("Costs", money(s.costs), `fees ${money(s.fees)}, slippage ${money(s.slippage)}`)}
  ${stat("Money invested, average", share(s.average_invested), "the rest sat in cash")}
  ${stat("Worst single loss", fall(s.worst_loss_share), `of the account. ${plural(s.trades_losing_over_1pct, "trade")} lost more than 1%`)}`;
const placeStats = (s) => html`${stat("Buys and sales", number(s.fills), `${number(s.levels_broken)} times a level broke and half was sold`)}
  ${stat("Costs", money(s.costs), `fees ${money(s.fees)}, slippage ${money(s.slippage)}`)}
  ${stat("Money invested, average", share(s.average_invested), "the rest sat in cash")}
  ${stat("Worst month", percent(s.worst_month), `best month ${percent(s.best_month)}`)}`;

const legend = (series, time, values, format) => html`<span><b>${time ? day(time) : "Last day"}</b></span>${series.map((s) => html`<span><i class="key ${KEYS[s.id]}"></i>${s.name} <b>${values[s.id] == null ? "n/a" : format(values[s.id])}</b></span>`)}`;

async function onePeriod(box, id, still) {
  const d = await get(`performance/${id}`);
  if (!still()) return null;
  const s = d.stats, ours = d.comparison[0], held = d.comparison[1];
  put(box, html`<div class="fade">
    <div class="period"><p class="period-tag">${tag(d.run.tag)}<b>${d.run.group_name}, ${day(d.start)} to ${day(d.end)}</b></p><p class="note">${d.run.note}</p></div>
    <p class="answer">${d.run.version_name} ${ours.total_return < 0 ? "lost" : "made"} ${share(Math.abs(ours.total_return), 1)}. Holding the same stocks ${held.total_return < 0 ? "lost" : "made"} ${share(Math.abs(held.total_return), 1)}.</p>
    ${results(d.comparison, `From ${money(d.capital)}`)}
    ${d.interest.length ? html`<details class="fold"><summary>The same table with interest on idle cash</summary><p class="note">${term("Interest")} is not trading skill, so it never appears in the main numbers.</p>${results(d.interest, "With interest")}</details>` : ""}
    <section class="section"><h2>Growth of ${money(d.capital)}</h2><div class="chart"><div class="chart-top"><p class="legend" id="growth-legend"></p></div>
      <div class="chart-box" id="growth" style="--h:340px" aria-label="Account value over time against two comparisons. Use the arrow keys to read values."></div></div><p class="note">L means lakh: 1L is 1,00,000.</p></section>
    <section class="section"><h2>${term("Drawdown", "Drawdown")}: how far below the peak</h2><div class="chart"><div class="chart-top"><p class="legend" id="fall-legend"></p></div>
      <div class="chart-box" id="fall" style="--h:220px" aria-label="Drawdown over time against two comparisons. Use the arrow keys to read values."></div></div></section>
    <section class="section"><div class="section-head"><h2>Every month, in percent</h2><p class="note heat-note"><i></i> reached the ${percent(d.month_target)} monthly target</p></div>${monthTable(d)}</section>
    <section class="section"><h2>Every year against the target</h2>${yearTable(d)}</section>
    <section class="section"><h2>Trading and costs</h2><dl class="stats">
      ${d.kind === "places" ? placeStats(s) : tradeStats(s)}
      ${d.targets.map((t) => stat(html`${t.name}, ${percent(t.goal, t.goal * 100 % 1 ? 1 : 0)}`, `${t.hit} of ${t.of}`, t.goal > 0 ? "goal, not a promise" : "a limit, not a guarantee"))}</dl></section>
    <section class="section" id="log"></section>
    <p class="note section">Source: ${d.run.file}${d.record.run_at ? html`. Run once at ${d.record.run_at.replace("T", " ").slice(0, 16)} IST from commit ${d.record.commit.slice(0, 7)}` : ""}.</p></div>`);
  const growth = lines(document.getElementById("growth"), d.series, "growth", (time, v) => put(document.getElementById("growth-legend"), legend(d.series, time, v, (x) => money(x))));
  const falls = lines(document.getElementById("fall"), d.series, "fall", (time, v) => put(document.getElementById("fall-legend"), legend(d.series, time, v, (x) => percent(x))));
  link(growth, falls);
  tradeLog(document.getElementById("log"), id, d.kind, d.kind === "places" ? d.fills : d.trades);
  return () => { growth.remove(); falls.remove(); };
}

const yearCell = (c, best) => html`<td class="heat ${c.level > 0 ? "up" : c.level < 0 ? "down" : ""}" style="--level:${Math.abs(c.level)}">${number(c.value * 100, 1, true)}${best ? html`<i title="Best of the year"></i>` : ""}</td>`;
async function allVersions(box, still) {
  const d = await get("compare");
  if (!still()) return null;
  const v4 = d.values.find((v) => v.name === "V4").value, held = d.values.find((v) => v.name.includes("held")).value;
  put(box, html`<div class="fade">
    <p class="answer">Over 17 years each version ended higher than the last. None beat simply holding.</p>
    <p class="lede">V4 turned ten lakh into ${money(v4 / 1e5, 1)} lakh since 2010. Holding the same ten stocks made ${money(held / 1e5, 1)} lakh. V4 earned more than holding in ${d.v4_ahead} of ${d.of_years} years.</p>
    <section class="section"><h2>What ₹10 lakh became, January 2010 to December 2026</h2><ul class="grown">${d.values.map((v) => html`<li class="${v.name === "V4" ? "ours" : ""}"><p><b>${v.name}</b><small>${v.note}</small></p><div class="grown-bar" aria-hidden="true"><i style="width:${v.bar * 100}%"></i></div><p class="num">₹${number(v.value / 1e5, 1)} lakh</p></li>`)}</ul>
      <p class="note">After all costs, without interest on cash. V2 to V4 were designed after seeing some of these years, and V4 after all of them. The ten stocks were chosen today, which flatters every line except the Nifty.</p></section>
    <section class="section"><h2>Total return in each period</h2><div class="scroll" tabindex="0" role="region" aria-label="Total return in each period"><table class="table narrow"><thead><tr><th scope="col">Period</th>${d.names.map((n) => html`<th scope="col">${n.replace("Same ten stocks, held", "Held")}</th>`)}</tr></thead><tbody>
      ${d.spans.map((s) => html`<tr><th scope="row" class="nowrap">${s.name}</th>${d.names.map((n) => html`<td>${gainPercent(s.returns[n])}</td>`)}</tr>`)}</tbody></table></div></section>
    <section class="section"><div class="section-head"><h2>Every year, in percent</h2><p class="note heat-note"><i></i> best of the year</p></div><div class="scroll" tabindex="0" role="region" aria-label="Every year"><table class="months years-all"><thead><tr><th scope="col">Year</th>${d.names.map((n) => html`<th scope="col">${n.replace("Same ten stocks, held", "Held").replace("Nifty 50", "Nifty")}</th>`)}</tr></thead><tbody>
      ${d.years.map((y) => html`<tr><th scope="row">${y.year}</th>${y.cells.map((c) => yearCell(c, c.name === y.best))}</tr>`)}</tbody></table></div></section>
    <section class="section"><h2>The one clean test of each version</h2><table class="table narrow"><thead><tr><th scope="col">Test</th><th scope="col">Return</th><th scope="col">Held</th><th scope="col">Largest fall</th></tr></thead><tbody>
      ${d.tests.map((t) => html`<tr><th scope="row">${t.version_name}: ${t.group_name}<small>${t.note}</small></th><td>${gainPercent(t.ours.total_return)}</td><td>${gainPercent(t.held.total_return)}</td><td>${fall(t.ours.max_drawdown)}</td></tr>`)}
      <tr><th scope="row">V4: the future<small>Started on 28 December 2026. Every prediction is saved before the market opens</small></th><td>no result yet</td><td>no result yet</td><td>no result yet</td></tr></tbody></table></section></div>`);
  return null;
}

export async function render(main, { site, info, query, still }) {
  const both = site.versions.length > 1, items = [...info.runs.map((r) => [r.id, r.short]), ...(both ? [["compare", "All versions"]] : [])];
  let active = items.some(([id]) => id === query.get("run")) ? query.get("run") : info.headline_run, clean = null, turn = 0;
  put(main, html`<div><header class="head tool"><h1>Performance</h1><p class="lede">Each test starts again with a new account. The tests are kept apart, because they do not prove the same thing.</p></header>
    ${segments("Test", items, active)}<div id="period" class="period-box"></div></div>`);
  const box = document.getElementById("period");
  async function load(id) {
    const mine = ++turn, current = () => still() && mine === turn;
    box.classList.add("busy");
    const next = id === "compare" ? await allVersions(box, () => { if (current()) clean?.(); return current(); }) : await onePeriod(box, id, () => { if (current()) clean?.(); return current(); });
    if (!current()) return next?.();
    clean = next;
    box.classList.remove("busy");
    history.replaceState(null, "", `/performance?run=${id}`);
    const tabs = main.querySelector(".segments"), tab = tabs.querySelector("[aria-pressed=true]");
    tabs.scrollLeft = tab.offsetLeft - tabs.offsetLeft - 40;   // on a phone the row of tests scrolls
  }
  onSegment(main.querySelector(".segments"), (id) => load(id).catch((error) => { box.classList.remove("busy"); put(box, empty("This test could not be shown", error.message)); }));
  await load(active);
  return () => clean?.();
}
