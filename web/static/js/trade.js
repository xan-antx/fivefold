// The sheet that explains one finished trade. Losing trades answer "What went wrong?".
import { fillView, prices, tradeView } from "./charts.js";
import { bones, chip, day, gainMoney, gainPercent, get, html, icon, money, placeTip, plural, problem, put, term, votes } from "./ui.js";

export const REASONS = { "stop": "Stop hit", "sell signal": "Sell signal", "account pause": "Account pause", "open at end": "Still open at the end" };

export const wentWrong = (story) => story.length ? html`<section class="wrong"><h3>What went wrong?</h3><ul>${story.map((line) => html`<li>${line}</li>`)}</ul></section>` : "";

export const tradeFacts = (trade) => html`<dl class="facts">
  <div><dt>Bought</dt><dd class="num">${money(trade.entry_price, 2)}<small>${day(trade.entry_date)}</small></dd></div>
  <div><dt>${trade.exit_reason === "open at end" ? "Last price" : "Sold"}</dt><dd class="num">${money(trade.exit_price, 2)}<small>${day(trade.exit_date)}</small></dd></div>
  <div><dt>${term("Stop", "First stop")}</dt><dd class="num">${money(trade.first_stop, 2)}<small>last ${money(trade.last_stop, 2)}</small></dd></div>
  <div><dt>Result after costs</dt><dd class="num">${gainMoney(trade.profit)}<small>${gainPercent(trade.return)}</small></dd></div>
</dl>`;

// One buy or sale of V4. A half sale also says if it helped.
const fillSheet = (item) => html`<div class="sheet-head"><div><h2 id="sheet-title">${item.company}</h2><p class="note">${FILLS[item.reason]}, ${day(item.date)}.</p></div>
    <button type="button" class="icon-button" data-close aria-label="Close">${icon("x")}</button></div>
  <dl class="facts"><div><dt>${item.side === "buy" ? "Bought" : "Sold"}</dt><dd>${plural(item.shares, "share")}</dd></div><div><dt>Price</dt><dd class="num">${money(item.price, 2)}</dd></div>
    <div><dt>Value</dt><dd class="num">${money(item.value)}</dd></div><div><dt>Costs</dt><dd class="num">${money(item.costs)}</dd></div></dl>
  <div class="chart"><div class="chart-box" style="--h:300px" aria-label="Price of ${item.company} around this day. Use the arrow keys to read values."></div></div>
  ${item.after ? html`<section class="wrong"><h3>Did selling half help?</h3><p>${item.after.sentence}</p></section>` : ""}`;

export const FILLS = { "level broken, half sold": "Level broken, half sold", "place changed": "Place changed", "recovered": "Recovered, bought back", "first purchase": "First purchase" };

export async function openTrade(run, trade, kind = "trade") {
  const sheet = document.getElementById("sheet");
  let chart = null;
  put(sheet, html`<div class="sheet-body">${bones(40, 80, 300)}</div>`);
  sheet.showModal();
  placeTip(sheet);
  sheet.addEventListener("close", () => chart?.remove(), { once: true });
  try {
    const item = await get(`${kind}/${run}/${trade}`);
    if (!sheet.open) return;
    if (kind === "fill") {
      put(sheet, html`<div class="sheet-body fade">${fillSheet(item)}</div>`);
      chart = prices(sheet.querySelector(".chart-box"), { candles: item.candles, view: fillView(item.fills, item.level_path) });
      chart.range(0);
      return sheet.querySelector("[data-close]").focus();
    }
    put(sheet, html`<div class="sheet-body fade">
      <div class="sheet-head"><div><h2 id="sheet-title">${item.company}</h2>
        <p class="note">${plural(item.shares, "share")}, held ${plural(item.sessions_held, "session")}. ${REASONS[item.exit_reason]}. Costs ${money(item.costs)}.</p></div>
        <button type="button" class="icon-button" data-close aria-label="Close">${icon("x")}</button></div>
      ${tradeFacts(item)}
      <div class="chart"><div class="chart-box" style="--h:280px" aria-label="Price of ${item.company} around this trade. Use the arrow keys to read values."></div></div>
      ${wentWrong(item.story)}
      <section><h3>The votes on ${day(item.signal_date)}, when the order was given</h3>${votes(item.votes)}</section>
    </div>`);
    chart = prices(sheet.querySelector(".chart-box"), { candles: item.candles, view: tradeView([item]) });
    chart.range(0);
    sheet.querySelector("[data-close]").focus();
  } catch (error) {
    put(sheet, html`<div class="sheet-body">${problem(error.message, html`<button type="button" class="button" data-close>Close</button>`)}</div>`);
  }
}
