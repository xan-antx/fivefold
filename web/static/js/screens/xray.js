// The X-ray of one stock, in the seven parts of reports/xray/README.md.
import { fillView, ohlc, prices } from "../charts.js";
import { chip, day, edge, gainPercent, get, html, icon, money, number, onSegment, percent, plural, put, segments, share, term } from "../ui.js";

const RANGES = [["66", "3M"], ["130", "6M"], ["0", "1Y"]];
const place = (bar) => bar >= 0 ? `left:50%;width:${bar * 50}%` : `left:${50 + bar * 50}%;width:${-bar * 50}%`;
const NUMBERS = { "market value in rupees": (v) => `₹${number(v / 1e12, 1)} lakh crore`, "price to earnings": (v) => number(v, 1), "price to book": (v) => number(v, 1),
  "return on equity": (v) => share(v, 1), "revenue growth": (v) => percent(v), "earnings growth": (v) => percent(v), "profit margin": (v) => share(v, 1) };

const plan = (d) => html`<aside class="panel plan" aria-labelledby="plan-title"><h2 id="plan-title">The plan</h2>
  <dl class="levels"><div><dt>${term("Place", "Place now")}</dt><dd>${share(d.plan.place_now, 1)}</dd></div><div><dt>Place wanted</dt><dd>${share(d.plan.place_wanted, 1)}</dd></div>
    <div><dt>Held now, shares</dt><dd>${number(d.shares_now)}</dd></div><div><dt>For a new ₹10 lakh</dt><dd>${number(d.plan.shares_for_a_new_10_lakh_account)}</dd></div></dl>
  <ul class="reasons">${d.plan.reasons.map((r) => html`<li>${r}</li>`)}</ul>
  <div class="proves"><p class="label">${term("What proves it wrong")}</p><p class="proves-price">${money(d.plan.what_proves_it_wrong, 2)}</p><p>${d.plan.what_proves_it_wrong_in_words}</p></div></aside>`;

const ladder = (d) => html`<section aria-labelledby="levels-title"><h2 id="levels-title">Levels</h2><ol class="rungs">${d.ladder.map((l) => html`<li class="${l.kind}">
    <span>${l.kind === "resistance" ? term("Resistance", l.name[0].toUpperCase() + l.name.slice(1)) : l.kind === "support" ? term("Support", l.name[0].toUpperCase() + l.name.slice(1)) : l.name}</span><b class="num">${money(l.price, 2)}</b><span class="num">${l.kind === "close" ? "" : percent(l.distance)}</span></li>`)}</ol>
  <p class="note">It usually moves ${money(d.levels.usual_daily_move_rupees, 2)} in a day, or ${share(d.levels.usual_daily_move, 1)}.</p></section>`;

export const recordBlock = (p) => html`<div class="record"><div class="record-head"><h3>${p.name === "one month" ? "One month later" : "Three months later"}</h3>${edge(p.confidence)}</div>
  ${p.average == null ? html`<p class="note">${p.in_words}</p>` : html`
  <dl class="record-facts"><div><dt>${term("Similar weeks")}</dt><dd>${number(p.similar_weeks)}</dd></div><div><dt>It rose in</dt><dd>${share(p.rose)}</dd><dd class="note">ordinary ${share(p.ordinary_week_rose)}</dd></div>
    <div><dt>Average</dt><dd>${gainPercent(p.average)}</dd><dd class="note">ordinary ${percent(p.ordinary_week_average)}</dd></div></dl>
  <div class="span" aria-hidden="true"><i class="span-range" style="left:${p.marks.worst * 100}%;width:${(p.marks.best - p.marks.worst) * 100}%"></i><i class="span-zero" style="left:${p.marks.zero * 100}%"></i><i class="span-ordinary" style="left:${p.marks.ordinary * 100}%"></i><b style="left:${p.marks.average * 100}%"></b></div>
  <p class="span-ends"><span>worst ${gainPercent(p.worst)}</span><span>best ${gainPercent(p.best)}</span></p><p class="note">${p.in_words}</p>`}</div>`;

const moved = (d) => html`<section aria-labelledby="moved-title"><h2 id="moved-title">Why it moved</h2>
  <table class="table narrow versus-nifty"><thead><tr><th scope="col">Return over</th><th scope="col">${d.company}</th><th scope="col">Nifty 50</th><th scope="col" class="text"><span class="sr">Picture</span></th></tr></thead><tbody>
  ${d.returns.map((r) => html`<tr><th scope="row" class="nowrap">${r.name[0].toUpperCase() + r.name.slice(1)}</th><td>${gainPercent(r.stock)}</td><td>${gainPercent(r.nifty)}</td><td aria-hidden="true"><span class="twin"><i style="${place(r.bars.stock ?? 0)}"></i><i class="nifty" style="${place(r.bars.nifty ?? 0)}"></i></span></td></tr>`)}</tbody></table>
  <h3 class="sub">The three largest moves in 60 sessions</h3><ul class="moves">${d.moves.map((m) => html`<li><p><b>${gainPercent(m.move)}</b><span>${day(m.date)}</span></p><p>${m.in_words}</p></li>`)}</ul></section>`;

const company = (c) => c && html`<section aria-labelledby="company-title"><h2 id="company-title">The company today</h2><p class="info-only">${icon("info")}Information only. It does not vote.</p>
  ${c.problem ? html`<p class="note">${c.problem}</p>` : ""}
  <dl class="lines">${Object.entries(c.numbers).map(([name, value]) => html`<div><dt>${name[0].toUpperCase() + name.slice(1)}</dt><dd>${value == null ? "not available" : NUMBERS[name] ? NUMBERS[name](value) : number(value, 2)}</dd></div>`)}</dl>
  <h3 class="sub">Headlines</h3>${c.news.length ? html`<ul class="news">${c.news.map((n) => html`<li><a href="${n.link}" target="_blank" rel="noopener noreferrer">${n.title}</a><small>${n.publisher || "Unknown source"}${n.published ? `, ${day(n.published.slice(0, 10))}` : ""}</small></li>`)}</ul>`
    : html`<p class="note">No headline names this company clearly, so none is shown.</p>`}
  <p class="note">${c.source}, read on ${day(c.fetched_at.slice(0, 10))} at ${c.fetched_at.slice(11, 16)}.</p></section>`;

export async function render(main, { site, version, info, go, still }) {
  const stocks = info.groups[0].stocks, stock = decodeURIComponent(location.pathname.split("/")[2] || "SBIN").toUpperCase();
  const d = await get(`stock/${encodeURIComponent(stock)}`, { version });
  if (!still()) return;
  put(main, html`<div>
    <header class="stock-head">
      <div class="stock-pick"><label class="field"><span>X-ray another stock</span><select id="pick">${stocks.map((s) => html`<option value="${s}" ${s === stock ? "selected" : ""}>${site.names[s]}</option>`)}</select></label></div>
      <div class="stock-title"><h1>${d.company}</h1>${chip(d.action)}</div>
      <p class="stock-price"><span class="big">${money(d.levels.close, 2)}</span> ${gainPercent(d.day_change)} <span class="note">close of ${day(d.date)}, not live</span></p>
    </header>
    <div class="split answer-split"><div><p class="answer">${d.answer}</p><p class="lede">${d.looks}</p>
      <section class="chart" aria-label="Price chart"><div class="chart-top">${segments("Time range", RANGES, "130")}<p class="legend" id="legend"></p></div>
        <div class="chart-box" style="--h:clamp(300px,46vh,420px)" aria-label="Candles for ${d.company}. Use the arrow keys to read each day."></div>
        <p class="legend chart-key"><span><i class="key"></i>50-day average</span><span><i class="key ink"></i>200-day average</span><span><i class="key grey"></i>${term("What proves it wrong")}</span><span class="buy-key">${icon("arrow-up")}Bought</span><span>${icon("arrow-down")}Sold</span></p></section></div>
      ${plan(d)}</div>
    <div class="halves section">${ladder(d)}
      <section aria-labelledby="record-title"><h2 id="record-title">When it looked like this before</h2><p class="note">Weeks since ${d.record.since} with: ${d.record.looks_like}.</p>${d.record.periods.map(recordBlock)}
        <p class="legend span-key"><span><i class="dot"></i>After similar weeks</span><span><i class="tick"></i>After an ordinary week</span><span><i class="tick zero"></i>No change</span></p></section></div>
    <div class="halves section">${moved(d)}${company(d.company_today) || ""}</div>
    <p class="honest section">${icon("info")}<span>${d.honest} <a href="/trust" data-link>See the proof</a>. A learning project, not investment advice.</span></p></div>`);
  document.getElementById("pick").addEventListener("change", (event) => go(`/stock/${event.target.value}`));
  const chart = prices(main.querySelector(".chart-box"), { candles: d.candles, view: fillView(d.fills, d.level_path), averages: d.averages, onMove(row) {
    put(document.getElementById("legend"), row ? html`<span><b>${day(row[0])}</b></span>${ohlc(row).map(([name, value]) => html`<span>${name} <b>${value}</b></span>`)}` : "");
  } });
  chart.range(130);
  onSegment(main.querySelector(".segments"), (id) => chart.range(Number(id)));
  return () => chart.remove();
}
