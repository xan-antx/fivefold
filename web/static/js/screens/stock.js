// One stock: candles with our trades and stop, the five factors explained, and the risk numbers.
import { ohlc, prices, tradeView } from "../charts.js";
import { chip, day, gainMoney, gainPercent, get, html, icon, money, number, onSegment, percent, plural, put, segments, share, tag, term, voteBar, voteText } from "../ui.js";
import { openTrade, REASONS } from "../trade.js";
import { ladder, levels } from "./today.js";

const RANGES = [["66", "3M"], ["130", "6M"], ["250", "1Y"], ["750", "3Y"], ["0", "All"]];
const UNITS = { points: (v) => `${number(v * 100, 1, true)} points`, ratio: (v) => `${number(v, 2)} times normal`, percent: (v) => `rank ${share(v)}`, z: (v) => `z ${number(v, 1, true)}`, percent_signed: (v) => percent(v) };
const MARKS = { points: (v) => number(v * 100, 0, true), ratio: (v) => number(v, 2), percent: (v) => share(v), z: (v) => number(v), percent_signed: () => "average" };

const factor = (f) => html`<li class="factor">
  <div class="factor-vote">${voteBar(f.vote)}<b class="num">${voteText(f.vote)}</b></div>
  <div><h3>${f.name} <small>${f.job}</small></h3><p>${f.reason}</p><p class="note">${f.what} ${f.weakness}</p></div>
  <div class="factor-gauge"><p class="num">${f.gauge.value == null ? "missing" : UNITS[f.gauge.unit](f.gauge.value)}</p>
    <div class="track" aria-hidden="true">${f.gauge.marks.map((m) => html`<i style="left:${m.place * 100}%"><em>${MARKS[f.gauge.unit](m.value)}</em></i>`)}${f.gauge.place == null ? "" : html`<b style="left:${f.gauge.place * 100}%"></b>`}</div></div>
</li>`;

const riskPanel = (r, card) => html`<aside class="panel risk" aria-labelledby="risk-title"><h2 id="risk-title">Risk</h2>
  ${card.entry == null ? html`<p class="note">No position, so there is no entry, stop or target. These are the limits a buy would meet.</p>`
    : html`${levels(card)}${ladder(card)}<dl class="lines">
      ${card.open_profit == null ? "" : html`<div><dt>Result so far, before costs</dt><dd>${gainMoney(card.open_profit)}</dd></div>`}
      <div><dt>If sold at the stop, before costs</dt><dd>${gainMoney(card.loss_at_stop)}</dd></div></dl>`}
  <h3>How big can a buy be?</h3>
  <dl class="lines">
    <div><dt>${term("ATR", "Usual daily range")}</dt><dd>${money(r.atr, 2)} <small>${share(r.atr_share, 1)}</small></dd></div>
    <div><dt>Stop distance, ${number(r.stop_atr)} times that</dt><dd>${money(r.width, 2)}</dd></div>
    <div><dt>Risk ${share(r.risk_share)} of the account</dt><dd>${money(r.risk_money)}</dd></div>
    <div class="${r.binding === "risk" ? "binds" : ""}"><dt>Shares the risk rule allows</dt><dd>${number(r.by_risk)}</dd></div>
    <div class="${r.binding === "weight" ? "binds" : ""}"><dt>Shares the ${share(r.max_weight)} limit allows</dt><dd>${number(r.by_weight)}</dd></div>
  </dl><p class="note">The smaller number wins. A gap overnight can still lose more than planned.</p></aside>`;

export async function render(main, context) {
  if (context.info.kind === "places") return (await import("./xray.js")).render(main, context);
  const { site, version, info, go, still } = context;
  const stock = decodeURIComponent(location.pathname.split("/")[2] || info.groups[0].stocks[0]).toUpperCase();
  const d = await get(`stock/${encodeURIComponent(stock)}`, { version });
  if (!still()) return;
  const card = d.card, groups = info.groups.filter((g) => g.listed);
  const trades = [...d.trades].reverse();
  put(main, html`<div>
    <header class="stock-head">
      <div class="stock-pick"><label class="field"><span>Show another stock</span><select id="pick">${groups.map((g) => html`<optgroup label="${g.name}">${g.stocks.map((s) =>
        html`<option value="${s}" ${s === stock ? "selected" : ""}>${site.names[s]}</option>`)}</optgroup>`)}</select></label></div>
      <div class="stock-title"><h1>${d.company}</h1>${chip(card.action)}</div>
      <p class="stock-price"><span class="big">${money(card.close, 2)}</span> ${gainPercent(card.day_change)} <span class="note">close of ${day(d.date)}, saved data</span></p>
      <p class="lede">${card.why}</p>
    </header>
    <section class="chart section" aria-label="Price chart">
      <div class="chart-top">${segments("Time range", RANGES, "250")}<p class="legend" id="legend"></p></div>
      <div class="chart-box" style="--h:clamp(300px,52vh,480px)" aria-label="Candles for ${d.company}. Use the arrow keys to read each day."></div>
      <p class="legend chart-key"><span class="buy-key">${icon("arrow-up")}Bought</span><span>${icon("arrow-down")}Sold, with the result</span><span><i class="key grey"></i>${term("Stop", "Our stop")}</span><span>Hollow candle: closed higher. Filled: closed lower.</span></p>
    </section>
    <div class="split section">
      <section aria-labelledby="factors-title"><div class="section-head"><h2 id="factors-title">Why: the votes</h2><p class="note">After the close of ${day(d.date)}</p></div>
        <ul class="factors">${d.factors.map(factor)}</ul></section>
      ${riskPanel(d.risk, card)}
    </div>
    <section class="section"><div class="section-head"><h2>Our trades in ${d.company}</h2><p class="note">${info.name}. Each test period starts again with a new account.</p></div>
      ${d.record.length ? html`<div class="records">${d.record.map((r) => html`<div><p>${r.period} ${tag(r.tag)}</p><p class="record-sum">${gainMoney(r.profit)}</p><p class="note">${plural(r.trades, "trade")}, ${r.wins} made money</p></div>`)}</div>
      <table class="table stack" id="log"><thead><tr><th scope="col">Bought</th><th scope="col">Sold</th><th scope="col" class="text">Why it ended</th><th scope="col">Result</th><th scope="col"><span class="sr">Details</span></th></tr></thead><tbody></tbody></table>
      <button type="button" class="button more" id="more">Show more trades</button>` : html`<p class="note">The rules never bought this stock.</p>`}
    </section>
  </div>`);

  document.getElementById("pick").addEventListener("change", (event) => go(`/stock/${event.target.value}`));
  const legend = document.getElementById("legend");
  const chart = prices(main.querySelector(".chart-box"), { candles: d.candles, view: tradeView(d.trades), move: true, onMove(row, stop) {
    put(legend, row ? html`<span><b>${day(row[0])}</b></span>${ohlc(row).map(([name, value]) => html`<span>${name} <b>${value}</b></span>`)}${stop ? html`<span>Stop that day <b>${money(stop, 2)}</b></span>` : ""}` : "");
  } });
  chart.range(250);
  onSegment(main.querySelector(".segments"), (id) => chart.range(Number(id)));

  let shown = 0;
  const body = main.querySelector("#log tbody"), more = document.getElementById("more");
  const addRows = () => {
    body.insertAdjacentHTML("beforeend", trades.slice(shown, shown += 8).map((t) => String(html`<tr>
      <td data-label="Bought">${day(t.entry_date)}</td><td data-label="${t.exit_reason === "open at end" ? "Valued" : "Sold"}">${day(t.exit_date)}</td><td class="text" data-label="Why it ended">${REASONS[t.exit_reason]}</td>
      <td data-label="Result">${gainMoney(t.profit)} <small>${gainPercent(t.return)}</small></td>
      <td><button type="button" class="link" data-run="${t.run}" data-number="${t.number}">${t.profit < 0 ? "What went wrong?" : "Details"}<span class="sr"> Trade of ${day(t.entry_date)}</span></button></td></tr>`)).join(""));
    more.hidden = shown >= trades.length;
  };
  if (body) {
    addRows();
    more.addEventListener("click", addRows);
    body.addEventListener("click", (event) => { const b = event.target.closest("[data-run]"); if (b) openTrade(b.dataset.run, b.dataset.number); });
  }
  return () => chart.remove();
}
