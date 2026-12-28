// Fivefold website. The server decides every order. This file only draws it, and remembers the person's money and shares in the browser.
// ui.js has the small helpers, charts.js the charts, research.js Developer mode and the Factor Lab.
import { $, calm, esc, icon, lakh, many, mark, pct, rs, tag, toast, tone, when } from "/ui.js";
import { levels, priceChart, spark } from "/charts.js";
import { TABS, openTab } from "/research.js";

const main = $("main"), ask = $("ask");

// What the person told us. It stays in this browser.
const me = Object.assign({ money: 100000, holdings: {}, booked: {} }, JSON.parse(localStorage.getItem("fivefold") ?? "{}"));
const save = () => localStorage.setItem("fivefold", JSON.stringify(me));
const mine = () => `money=${me.money}&hold=${Object.entries(me.holdings).map(([s, h]) => `${s}:${h.shares}:${h.paid}:${h.since ?? ""}`).join(",")}&booked=${Object.entries(me.booked).map((x) => x.join(":")).join(",")}`;  // booked: profit or loss of sold shares, by month
let day, chosen, shown, visit = 0, developer = localStorage.getItem("developer") === "on";
const chart = { range: 125, kind: "candles", hide: new Set() };  // the choices for the big chart
const list = { action: "", words: "", sort: "order", range: 63, view: localStorage.getItem("view") ?? "cards", pick: null };  // the choices on Today
const orderOf = (code) => day.orders.find((o) => o.stock === code);
const narrow = () => matchMedia("(max-width: 940px)").matches;

// Answers are kept until the money or the shares change, so the same thing is not asked twice.
let answers = new Map();
async function get(path) {
  if (answers.has(path)) return answers.get(path);
  const mineToo = answers, reply = await fetch(`/api/${path}`), body = await reply.json();
  if (!reply.ok) throw new Error(body.error);
  mineToo.set(path, body);
  return body;
}

async function loadDay() {
  answers = new Map();
  day = await get(`today?${mine()}`);
  const m = day.market;
  $("market").innerHTML = `<span>Nifty 50 <b>${m.nifty.toLocaleString("en-IN")}</b> <span class="${tone(m.nifty_change)}">${pct(m.nifty_change)}</span></span><span class="closed" data-tip="Prices are from the last market close, not live.">${icon("clock", 14)}Close, ${when(day.until)}</span>`;
  $("until").textContent = `Prices at close, ${when(day.until)}`;
  $("amount").value = me.money.toLocaleString("en-IN");
}

const alarm = () => (day.limits.stop_buying ? `<div class="alarm" role="alert">${icon("alert", 22)}<div><b>Stop buying.</b><p>${esc(day.limits.stop_buying)}</p></div></div>` : "");
const problemBox = (text) => `<div class="page"><p class="problem">${icon("alert")}<span>${esc(text)}</span></p></div>`;

// The order box ------------------------------------------------------------------------------------
function headline(o) {
  if (o.action === "BUY") return [`Buy ${many(o.shares)}`, `at about ${rs(o.price, 2)} = ${rs(o.cost)}`];
  if (o.action === "SELL") return [`Sell ${many(o.shares)}`, `of your ${o.held}, at about ${rs(o.price, 2)}`];
  if (o.action === "HOLD") return ["Hold", `Keep your ${many(o.held)}`];
  return ["Wait", o.buy_above ? "Do not buy it now" : day.limits.stop_buying ? "Safety limit reached" : "Not enough money for one share"];
}

// What the person can lose and make. Only about half is sold at the stop loss, so this is always said next to it.
const outcomes = (o) => (o.could_lose === undefined ? "" : `<div class="outcomes"><div class="lose"><small>Loss if it falls to the stop loss</small><b>${rs(o.could_lose)}</b></div><div class="make"><small>Profit if it reaches the target</small><b>${rs(o.could_make)}</b></div></div><p class="after">${esc(o.after_stop)}</p>`);

function ticket(o) {
  const [big, small] = headline(o), rows = [];
  if (o.held) rows.push(["You own", many(o.held), o.bought_at ? `Bought at ${rs(o.bought_at, 2)}` : ""], ["Your profit or loss", `<span class="${tone(o.profit)}">${rs(o.profit)}</span>`, pct(o.profit_share)]);
  if (o.stop && o.shares_after) rows.push(["Stop loss", `<span class="down">${rs(o.stop, 2)}</span>`, ""], ["Target", `<span class="up">${rs(o.target, 2)}</span>`, "A good price to take your profit."]);
  if (o.hold_till && o.shares_after) rows.push(["Hold till", `about ${when(o.hold_till)}`, `Or until the stop loss or target is reached. In the past this took ${o.hold_weeks[0]} to ${o.hold_weeks[1]} weeks.`]);
  if (o.buy_above) rows.push(["Buy only above", rs(o.buy_above, 2), "Wait until a week ends above this price."]);
  return `<div class="act ${o.action}"><span class="act-icon">${icon(o.action, 22)}</span><div><b>${big}</b><small>${small}</small></div></div><p class="why">${esc(o.why)}</p>
    ${outcomes(o)}
    <dl class="rows">${rows.map(([name, value, note]) => `<div><dt>${name}</dt><dd>${value}</dd>${note ? `<p>${note}</p>` : ""}</div>`).join("")}</dl>
    ${o.past?.tries ? `<p class="note">With the same distances, the target came before the stop loss in ${Math.round(o.past.target_first * 100)} of 100 past tries.</p>` : ""}
    <div class="ticket-buttons">${o.action === "BUY" ? `<button class="button main-button buy" data-do="bought">${icon("check")}I bought this</button>` : ""}${o.action === "SELL" ? `<button class="button main-button sell" data-do="sold">${icon("check")}I sold this</button>` : ""}
    ${o.held ? `<button class="button ghosted" data-do="edit">${icon("edit", 16)}Change what I own</button>` : o.action !== "BUY" ? `<button class="button ghosted" data-do="edit">I already own this</button>` : ""}</div>`;
}

// Today ----------------------------------------------------------------------------------------------
const WORDS = { BUY: "to buy", SELL: "to sell", HOLD: "to hold", WAIT: "to wait for" };
const SORTS = { order: ["Order of the day", () => 0], name: ["Name", (a, b) => a.name.localeCompare(b.name)], price: ["Price, highest first", (a, b) => b.price - a.price], up: ["Day, best first", (a, b) => b.day_change - a.day_change], down: ["Day, worst first", (a, b) => a.day_change - b.day_change] };
const visible = () => day.orders.filter((o) => (!list.action || o.action === list.action) && `${o.name} ${o.stock} ${o.stock === "SBIN" ? "SBI" : ""}`.toLowerCase().includes(list.words.trim().toLowerCase())).sort(SORTS[list.sort][1]);

function todayPage() {
  const count = (a) => day.orders.filter((o) => o.action === a).length, m = day.market;
  if (list.action && !count(list.action)) list.action = "";
  main.innerHTML = `<div class="page today">${alarm()}
    <div class="today-head"><div><h1>Today's decisions</h1><p>For the next market day. Prices at close, ${when(day.until)}.<span class="only-small"> Nifty 50: ${m.nifty.toLocaleString("en-IN")} <span class="${tone(m.nifty_change)}">${pct(m.nifty_change)}</span></span></p></div>
      <div class="counts" role="group" aria-label="Show only">${Object.keys(WORDS).map((a) => `<button type="button" class="count ${a}" data-action="${a}" aria-pressed="false" ${count(a) ? "" : "disabled"}>${icon(a, 18)}<b>${count(a)}</b><span>${WORDS[a]}</span></button>`).join("")}
      <div class="split-bar" aria-hidden="true">${Object.keys(WORDS).filter(count).map((a) => `<i class="${a}" style="flex:${count(a)}"></i>`).join("")}</div></div></div>
    <div class="controls"><label class="search">${icon("search", 16)}<input id="search" type="search" placeholder="Find a stock" aria-label="Find a stock by name or code" value="${esc(list.words)}" autocomplete="off"></label>
      <label class="sort"><span>Sort</span><select id="sort">${Object.entries(SORTS).map(([k, [name]]) => `<option value="${k}" ${k === list.sort ? "selected" : ""}>${name}</option>`).join("")}</select></label>
      <button type="button" class="reset" data-reset hidden>${icon("close", 14)}Show all ten</button>
      <div class="segments" role="group" aria-label="View"><button type="button" data-view="cards">${icon("split", 16)}Explore</button><button type="button" data-view="table">${icon("list", 16)}Table</button></div></div>
    <div id="stocks"></div></div>`;
  drawStocks();
}

function drawStocks() {
  const rows = visible(), box = $("stocks");
  document.querySelectorAll("[data-action]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.action === list.action)));
  document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === list.view)));
  main.querySelector("[data-reset]").hidden = !(list.action || list.words || list.sort !== "order");
  shown = null;
  if (!rows.length) { box.innerHTML = `<div class="empty small-empty"><h2>No stock found</h2><p>Fivefold follows ten stocks. Try another name or show all ten.</p><button type="button" class="button ghosted" data-reset>Show all ten</button></div>`; return; }
  if (list.view === "table") { box.innerHTML = ordersTable(rows); return; }
  if (!rows.some((o) => o.stock === list.pick)) list.pick = rows[0].stock;  // the first one in the list, not a best one
  box.innerHTML = `<div class="explorer"><ul class="stock-list" aria-label="Stocks">${rows.map((o) => `<li class="stock-row ${o.action}" data-row="${o.stock}"><button type="button" data-pick="${o.stock}">${mark(o.stock)}<span class="who"><b>${esc(o.name)}</b><small>${o.stock}</small></span>${spark(o.line, o.line.at(-1) >= o.line[0])}<span class="cost"><b>${rs(o.price, 2)}</b><small class="${tone(o.day_change)}">${pct(o.day_change)}</small></span><span class="what">${tag(o.action)}<small>${o.shares ? many(o.shares) : o.held ? `you own ${o.held}` : ""}</small></span></button><a href="#/stock/${o.stock}" data-open="${o.stock}" aria-label="Full analysis of ${esc(o.name)}">${icon("next", 16)}</a></li>`).join("")}</ul>
    <section class="preview" id="preview" aria-label="Chosen stock"></section></div>`;
  if (!narrow()) drawPreview();
}

async function drawPreview() {
  const o = orderOf(list.pick), box = $("preview"), [big, small] = headline(o), levelsNow = levels(o);
  document.querySelectorAll("[data-row]").forEach((row) => { const on = row.dataset.row === o.stock; row.classList.toggle("on", on); row.querySelector("button").setAttribute("aria-pressed", String(on)); });
  box.innerHTML = `<div class="preview-in"><div class="preview-head">${mark(o.stock, "big")}<div><h2>${esc(o.name)}</h2><p>NSE: ${o.stock}</p></div><div class="preview-price"><b>${rs(o.price, 2)}</b><span class="${tone(o.day_change)}">${pct(o.day_change)}</span></div></div>
    <div class="preview-act">${tag(o.action)}<b>${o.action === "WAIT" || o.action === "HOLD" ? small : big}</b>${o.shares ? `<span>${small}</span>` : ""}</div>
    <div class="mini-tools"><div class="segments tiny" role="group" aria-label="Time shown">${RANGES.map(([n, t]) => `<button type="button" data-mini="${n}" aria-pressed="${n === list.range}">${t}</button>`).join("")}</div><span>Closing price</span></div>
    <div class="chart mini" id="mini"></div>
    ${levelsNow}
    ${o.could_lose === undefined ? "" : `${outcomes(o)}`}
    <p class="why">${esc(o.why)}${o.hold_till && o.shares_after ? ` Hold till about <b>${when(o.hold_till)}</b>, or until the stop loss or target is reached.` : ""}</p>
    <div class="preview-links"><a class="button main-button" href="#/stock/${o.stock}">View full analysis${icon("arrow", 16)}</a><a class="button ghosted" href="#/developer/decision/${o.stock}">${icon("agents", 17)}See how Fivefold decided</a></div></div>`;
  shown = null;
  try {
    const s = await get(`stock?symbol=${o.stock}`);
    if (list.pick !== o.stock || !$("mini")) return;
    shown = () => $("mini") && priceChart($("mini"), s, o, { range: list.range, kind: "line", small: true });
    shown();
  } catch (problem) { if (list.pick === o.stock && $("mini")) $("mini").innerHTML = `<p class="problem">${icon("alert")}<span>${esc(problem.message)}</span></p>`; }
}

const ordersTable = (rows) => `<div class="scroller sheet"><table class="orders"><thead><tr><th>Stock</th><th>Order</th><th>Price</th><th>Last 30 days</th><th>Stop loss</th><th>Target</th><th>Hold till</th><th>Loss if it falls to the stop loss</th><th>Profit at the target</th></tr></thead><tbody>
  ${rows.map((o) => `<tr data-open="${o.stock}"><td><a href="#/stock/${o.stock}">${mark(o.stock)}<b>${esc(o.name)}</b></a></td>
    <td data-label="Order">${tag(o.action)}<small>${o.shares ? many(o.shares) : o.held ? `you own ${o.held}` : ""}</small></td>
    <td data-label="Price">${rs(o.price, 2)}<small class="${tone(o.day_change)}">${pct(o.day_change)}</small></td><td class="hide">${spark(o.line, o.line.at(-1) >= o.line[0])}</td>
    ${o.stop && o.shares_after ? `<td data-label="Stop loss" class="down">${rs(o.stop, 2)}</td><td data-label="Target" class="up">${rs(o.target, 2)}</td><td data-label="Hold till">${when(o.hold_till)}</td><td data-label="Loss if it falls to the stop loss">${rs(o.could_lose)}<small>then sell ${o.sell_at_stop} of ${o.shares_after}</small></td><td data-label="Profit at the target">${rs(o.could_make)}</td>`
    : `<td colspan="5" class="row-note">${o.buy_above ? `Buy only if a week ends above ${rs(o.buy_above, 2)}` : esc(o.why)}</td>`}</tr>`).join("")}</tbody></table></div><p class="note">At the stop loss you sell about half. The shares you keep can still lose more.</p>`;

// One stock --------------------------------------------------------------------------------------------
const RANGES = [[22, "1M"], [63, "3M"], [125, "6M"], [250, "1Y"]];
const NUMBERS = { "market value in rupees": ["Company value", (n) => `₹${(n / 1e12).toFixed(2)} lakh crore`], "price to earnings": ["Price to earnings (P/E)", (n) => n.toFixed(1)], "price to book": ["Price to book (P/B)", (n) => n.toFixed(1)],
  "return on equity": ["Return on equity", (n) => pct(n, 1)], "revenue growth": ["Sales growth", (n) => pct(n, 1)], "earnings growth": ["Profit growth", (n) => pct(n, 1)], "profit margin": ["Profit margin", (n) => pct(n, 1)] };

async function stockPage(code) {
  const o = orderOf(code), turn = visit;
  if (!o) return todayPage();
  chosen = list.pick = code;
  const s = await get(`stock?symbol=${code}`);
  if (turn !== visit) return;
  const at = day.orders.indexOf(o), next = day.orders[(at + 1) % day.orders.length], numbers = Object.entries(s.numbers).filter(([k, n]) => NUMBERS[k] && n !== null);
  const points = (items, kind, name) => (items.length ? `<div class="${kind}"><h3>${name}<span>${items.length}</span></h3><ul>${items.map((x) => `<li>${icon(kind === "good" ? "check" : "alert", 17)}<div><b>${esc(x.title)}</b><span>${esc(x.text)}</span></div></li>`).join("")}</ul></div>` : "");
  const line = (name, label) => `<button type="button" class="line-toggle" data-line="${name}" aria-pressed="${!chart.hide.has(name)}"><i class="${name}"></i>${label}</button>`;
  main.innerHTML = `<div class="page stock"><div class="crumbs"><a href="#/">${icon("back", 15)}All stocks</a><a href="#/stock/${next.stock}">Next: ${esc(next.name)}${icon("next", 15)}</a><button type="button" class="dev" data-dev aria-pressed="${developer}">${icon("code", 16)}Developer mode<i></i></button></div>${alarm()}
    <div class="quote">${mark(o.stock, "big")}<div><h1>${esc(o.name)}</h1><p>NSE: ${o.stock}. ${esc(s.about)}</p></div><div class="quote-price"><b>${rs(o.price, 2)}</b><span class="${tone(o.day_change)}">${pct(o.day_change)} on the day</span></div></div>
    <div class="deal"><section class="panel chart-panel" aria-label="Price chart"><div class="tools"><div class="segments" role="group" aria-label="Time shown">${RANGES.map(([n, t]) => `<button type="button" data-range="${n}" aria-pressed="${n === chart.range}">${t}</button>`).join("")}</div>
        <div class="segments" role="group" aria-label="Chart type">${[["candles", "Candles"], ["line", "Line"]].map(([k, t]) => `<button type="button" data-kind="${k}" aria-pressed="${k === chart.kind}">${t}</button>`).join("")}</div>
        <div class="line-toggles">${line("ema20", `EMA 20: ${rs(s.ema20.at(-1), 2)}`)}${line("ema50", `EMA 50: ${rs(s.ema50.at(-1), 2)}`)}${line("volume", "Volume")}</div></div><div class="chart" id="chart"></div></section>
      ${levels(o) ? `<section class="panel level-panel" aria-label="Price levels">${levels(o)}</section>` : ""}
      <aside class="panel ticket" aria-label="Your order">${ticket(o)}</aside></div>
    <section class="block" id="developer"></section>
    <section class="block"><div class="block-head"><h2>Why this decision?</h2><p>The order follows the price rules. Company numbers and news are for your information.</p></div><div class="points">${points(s.good, "good", "Good")}${points(s.watch, "watch", "Watch out for")}</div></section>
    <section class="block pair"><div><h2>Returns</h2><table><thead><tr><th>Over</th><th>${esc(o.name)}</th><th>Nifty 50</th></tr></thead><tbody>${Object.entries(s.returns).map(([name, r]) => `<tr><td>${name[0].toUpperCase() + name.slice(1)}</td><td class="${tone(r.stock)}">${pct(r.stock, 1)}</td><td class="${tone(r.nifty)}">${pct(r.nifty, 1)}</td></tr>`).join("")}</tbody></table>
        <h3 class="year-title">Lowest and highest in one year</h3><div class="yearbar"><span>${rs(s.year_low, 2)}</span><div><i style="left:${((o.price - s.year_low) / (s.year_high - s.year_low)) * 100}%"></i></div><span>${rs(s.year_high, 2)}</span></div></div>
      <div><h2>Company numbers</h2><table><tbody>${numbers.map(([k, n]) => `<tr><td>${NUMBERS[k][0]}</td><td><b>${NUMBERS[k][1](n)}</b></td></tr>`).join("") || `<tr><td>Not available now</td></tr>`}</tbody></table>${s.numbers_from ? `<p class="note">Yahoo Finance, ${when(s.numbers_from)}</p>` : ""}</div></section>
    ${s.news.length ? `<section class="block"><h2>News</h2><ul class="news">${s.news.map((x) => `<li><a href="${esc(/^https?:/.test(x.link) ? x.link : "#")}" target="_blank" rel="noopener">${esc(x.title)}${icon("out", 14)}</a><span>${esc(x.publisher)}, ${when(String(x.published).slice(0, 10))}</span></li>`).join("")}</ul></section>` : ""}</div>`;
  let trades = [];
  shown = () => $("chart") && priceChart($("chart"), s, o, { ...chart, trades });
  shown();
  const box = $("developer");
  if (!developer) {
    box.innerHTML = `<button type="button" class="teaser" data-dev><span class="teaser-icons">${["Trend", "Dip", "Strength", "Delivery", "Volatility"].map((name) => `<i>${icon(name, 19)}</i>`).join("")}</span><span class="teaser-text"><b>See how Fivefold decided</b><small>Five fixed rules, one vote each. Then the stop loss and your limits.</small></span>${icon("arrow", 20)}</button>`;
    return;
  }
  workspace(box, "decision", o, false);
  try { const d = await get(`developer?symbol=${code}&${mine()}`); if (turn === visit) { trades = d.stock.trades; shown?.(); } } catch { /* the workspace below shows the problem */ }
}

// Developer mode, inside a stock page or as its own page. On its own page each tab has its own address.
function workspace(box, tab, o, alone) {
  box.innerHTML = `<div class="workspace"><div class="workspace-bar"><div class="tabs" role="tablist" aria-label="Developer mode">${Object.entries(TABS).map(([k, [name, picture]]) => `<button type="button" role="tab" id="tab-${k}" data-tab="${k}" aria-controls="panel">${icon(picture, 17)}${name}</button>`).join("")}</div>
      ${alone ? `<label class="which"><span>Stock</span><select id="which">${day.orders.map((x) => `<option value="${x.stock}" ${x === o ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></label>` : ""}</div><div class="tab-panel" id="panel" role="tabpanel" tabindex="-1"></div></div>`;
  const panel = box.querySelector("#panel"), tabs = [...box.querySelectorAll("[data-tab]")];
  function open(name) {
    panel.dataset.tab = name; panel.setAttribute("aria-labelledby", `tab-${name}`);
    tabs.forEach((b) => { const on = b.dataset.tab === name; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; if (on) b.parentElement.scrollLeft = b.offsetLeft - 60; });
    if (alone) { box.querySelector(".which").hidden = name !== "decision"; history.replaceState(null, "", `#/developer/${name}/${o.stock}`); paintMenu(); }
    openTab(panel, name, { get, mine, money: me.money, o });
  }
  tabs.forEach((b, i) => {
    b.onclick = () => open(b.dataset.tab);
    b.onkeydown = (e) => { const to = { ArrowRight: i + 1, ArrowLeft: i - 1 + tabs.length, Home: 0, End: tabs.length - 1 }[e.key]; if (to !== undefined) { e.preventDefault(); tabs[to % tabs.length].focus(); open(tabs[to % tabs.length].dataset.tab); } };
  });
  if (alone) box.querySelector("#which").onchange = (e) => { location.hash = `#/developer/decision/${e.target.value}`; };
  open(tab);
}

function developerPage(tab, code) {
  const o = orderOf(code) ?? orderOf(list.pick) ?? day.orders[0];
  list.pick = o.stock;
  main.innerHTML = `<div class="page research"><div class="research-head"><span class="research-tag">${icon("code", 15)}Developer mode</span><h1>Look inside Fivefold</h1><p>How an order is made, and what these rules did in the past, good and bad.</p></div><div id="developer"></div></div>`;
  workspace($("developer"), TABS[tab] ? tab : "decision", o, true);
}

// My stocks --------------------------------------------------------------------------------------------
// The safety limit and the profit target of this person
function limitsBox() {
  const sold = Math.round(Object.values(me.booked).reduce((a, b) => a + b, 0)), l = day.limits, lost = Math.max(0, -l.profit_share), full = Math.min(1, lost / l.largest_loss), share = l.month_profit / l.month_target_rupees, done = Math.max(0, Math.min(1, share)), reached = l.month_profit >= l.month_target_rupees;
  return `<div class="limits"><section class="panel"><div class="limit-head">${icon("shield", 20)}<h2>Safety limit</h2><span class="status ${l.stop_buying ? "bad" : "fine"}">${l.stop_buying ? "Stop buying" : "Inside the limit"}</span></div>
      <p class="limit-big">${l.profit < 0 ? `You are down <b class="down">${rs(-l.profit)}</b>` : "You are not losing money now"}<span>${Math.round((lost / l.largest_loss) * 100)}% of the limit used</span></p>
      <div class="gauge" role="meter" aria-label="Part of the safety limit used" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(full * 100)}"><i class="${full >= 1 ? "bad" : full >= 0.5 ? "warn" : "fine"}" style="width:${full * 100}%"></i></div><div class="gauge-ends"><span>₹0</span><span>Limit: ${rs(l.largest_loss_rupees)} loss</span></div>
      <p class="note">At a total loss of <b>${rs(l.largest_loss_rupees)}</b> (${Math.round(l.largest_loss * 100)}% of your capital), stop buying. Each holding is then cut to half of its normal size.${sold ? ` Sold shares: ${rs(sold)}. <button type="button" class="link" data-again>Start counting again</button>` : ""}</p></section>
    <section class="panel"><div class="limit-head">${icon("goal", 20)}<h2>Target for this month</h2>${reached ? `<span class="status fine">Reached!</span>` : ""}</div>
      <p class="limit-big">You are at <b class="${tone(l.month_profit)}">${rs(l.month_profit)}</b> of ${rs(l.month_target_rupees)}<span>${pct(share, 0).replace("+", "")} of the target</span></p>
      <div class="gauge goal" role="meter" aria-label="Part of the target reached" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(done * 100)}"><i class="fine" style="width:${done * 100}%"></i></div><div class="gauge-ends"><span>${l.month_profit < 0 ? "Below zero this month" : "₹0"}</span><span>${reached ? `${rs(l.month_profit - l.month_target_rupees)} above` : `${rs(l.month_target_rupees - l.month_profit)} to go`}</span></div>
      <p class="note">The target is ${(l.month_target * 100).toFixed(1)}% of your capital. A target is a goal, not a promise.</p></section></div>`;
}

function minePage() {
  const own = day.orders.filter((o) => o.held), sum = (f) => own.reduce((t, o) => t + f(o), 0), paid = sum((o) => o.held * o.bought_at), now = sum((o) => o.held * o.price), risk = sum((o) => (o.stop ? o.held * (o.price - o.stop) : 0));
  const open = sum((o) => (o.stop ? o.held : 0)), stay = sum((o) => (o.stop ? Math.floor(o.held / 2) : 0)), free = Math.max(0, me.money - paid);  // at a stop loss about half is sold
  const parts = [...own.map((o, i) => [o.name, o.held * o.bought_at, `own-${i % 5}`, o.stock]), ["Not invested", free, "free", "Not invested"]].filter((p) => p[1] > 0), all = parts.reduce((t, p) => t + p[1], 0), share = (n) => `${((n / all) * 100).toFixed(1)}%`;
  const add = `<button type="button" class="button main-button" data-do="add">${icon("plus")}Add holding</button>`;
  if (!own.length) {
    main.innerHTML = `<div class="page mine">${alarm()}<div class="page-head"><h1>My stocks</h1></div>${Object.keys(me.booked).length ? limitsBox() : ""}
      <div class="empty"><svg viewBox="0 0 260 96" width="260" height="96" aria-hidden="true"><path d="M8 82h244" stroke="var(--edge)"/>${[0, 1, 2, 3, 4].map((i) => `<rect x="${26 + i * 44}" y="${[52, 38, 46, 26, 14][i]}" width="30" height="${[30, 44, 36, 56, 68][i]}" rx="4" fill="none" stroke="var(--edge)" stroke-dasharray="4 4"/>`).join("")}</svg>
        <h2>You have not added any shares yet</h2><p>Buy something from Today and press “I bought this”, or add shares you already own. Then you see your profit, your safety limit and your target here.</p><div class="empty-buttons">${add}<a class="button ghosted" href="#/">See today's orders</a></div></div></div>`;
    return;
  }
  main.innerHTML = `<div class="page mine">${alarm()}<div class="page-head"><h1>My stocks</h1>${add}</div>
    <section class="panel worth"><div class="worth-top"><div class="worth-main"><small>Value now</small><p><b>${rs(now)}</b><span class="${tone(now - paid)}">${rs(now - paid)} <small>${pct(now / paid - 1)}</small></span></p><small>Profit or loss on what you own, against the ${rs(paid)} you paid</small></div>
        <dl><div><dt><label for="capital">Total capital</label></dt><dd class="edit">₹<input id="capital" inputmode="numeric" autocomplete="off" value="${me.money.toLocaleString("en-IN")}">${icon("edit", 15)}</dd></div><div><dt>Not invested</dt><dd>${rs(free)}</dd></div><div><dt>Loss if all fall to the stop loss</dt><dd class="down">${rs(-risk)}</dd></div></dl></div>
      <div class="split-money" role="img" aria-label="Where your money is: ${esc(parts.map((p) => `${p[0]} ${rs(p[1])}`).join(", "))}">${parts.map(([name, n, color, short]) => `<i class="${color}" style="flex:${n}" data-part="${esc(short)}" data-tip="${esc(name)}: ${rs(n)}, ${share(n)}">${n / all > 0.09 ? `<span>${esc(short)}</span>` : ""}</i>`).join("")}</div>
      <ul class="split-legend">${parts.map(([name, n, color, short]) => `<li data-part="${esc(short)}"><i class="${color}"></i>${esc(name)}<b>${rs(n)}</b><span>${share(n)}</span></li>`).join("")}</ul><p class="note">Shares are counted at the price you paid.${stay ? ` If all fall to the stop loss, you then sell ${open - stay} of ${many(open)}. The other ${stay} can still lose more.` : ""}</p></section>
    ${limitsBox()}
    <h2 class="holdings-title">Holdings</h2><div class="scroller sheet"><table class="own"><thead><tr><th>Stock</th><th>Shares</th><th>You paid</th><th>Price now</th><th>Profit or loss</th><th>Stop loss</th><th>Target</th><th>Hold till</th><th>Today</th><th><span class="hidden-text">Change</span></th></tr></thead><tbody>${own.map((o) => `<tr><td><a href="#/stock/${o.stock}">${mark(o.stock)}<b>${esc(o.name)}</b></a></td><td data-label="Shares">${o.held}</td><td data-label="You paid">${rs(o.bought_at, 2)}</td><td data-label="Price now">${rs(o.price, 2)}</td><td data-label="Profit or loss" class="${tone(o.profit)}">${rs(o.profit)}<small>${pct(o.profit_share)}</small></td><td data-label="Stop loss">${o.stop ? rs(o.stop, 2) : "Already hit"}</td><td data-label="Target">${o.target ? rs(o.target, 2) : "–"}</td><td data-label="Hold till">${o.hold_till ? when(o.hold_till) : "–"}</td><td data-label="Today">${tag(o.action)}${o.shares ? `<small>${many(o.shares)}</small>` : ""}</td><td class="row-buttons">${o.action === "SELL" ? `<button type="button" class="button tiny-button" data-do="sold" data-for="${o.stock}">I sold this</button>` : o.action === "BUY" ? `<button type="button" class="button tiny-button" data-do="bought" data-for="${o.stock}">I bought this</button>` : ""}<button type="button" class="icon-button" data-do="edit" data-for="${o.stock}" aria-label="Change what I own: ${esc(o.name)}">${icon("edit", 16)}</button></td></tr>`).join("")}</tbody></table></div></div>`;
}

// Telegram ----------------------------------------------------------------------------------------------
const COMMAND = ".venv\\Scripts\\python run.py bot";
const copyLine = (text) => `<span class="copy-line"><code>${esc(text)}</code><button type="button" data-copy="${esc(text)}" aria-label="Copy ${esc(text)}">${icon("copy", 15)}<span>Copy</span></button></span>`;
async function telegramPage() {
  const turn = visit, { text } = await get(`message?${mine()}`), parts = text.split("\n\n");
  if (turn !== visit) return;
  // The bot answers a stock name with the same words as in the message. A stock to wait for has only its reason.
  const answer = (o) => parts.find((part) => part.includes(o.name) && !part.startsWith("⏳")) ?? `⏳ WAIT ${o.name}\n${o.why}`, word = (o) => (o.stock === "SBIN" ? "SBI" : o.stock);
  const steps = [["Create your bot", "plus", `In Telegram, open <b>@BotFather</b>, write the line below and choose a name. You get a secret token.${copyLine("/newbot")}<a class="button ghosted" href="https://t.me/BotFather" target="_blank" rel="noopener">Open @BotFather${icon("out", 14)}</a>`],
    ["Start Fivefold", "play", `On this computer, open PowerShell in the Fivefold folder and write${copyLine(COMMAND)}`],
    ["Paste the token in PowerShell", "key", "Paste the token when it asks, and press Enter. Never type it on this website."],
    ["Get your orders", "chat", `Open your new bot in Telegram and write${copyLine("start")}`]];
  main.innerHTML = `<div class="page telegram"><div class="page-head"><div><h1>The same orders on your phone, every evening</h1><p>Set up your own Telegram bot in four steps.</p></div></div><div class="telegram-grid">
    <div class="phone-side"><div class="phone"><div class="phone-in"><div class="chat-head">${icon("back", 18)}<span class="bot-face"><svg viewBox="7 6 19 20" width="18" height="19" aria-hidden="true"><path d="M8 7h5v18H8zM14.500 7H25l-3.200 5.200h-7.300zM14.500 13.700h7l-3 5h-4z"/></svg></span><div><b>Fivefold bot</b><small>Preview, not connected</small></div></div><div class="chat" id="chat" tabindex="0" aria-label="The message of today"></div></div></div>
      <div class="try"><p>Try what you can write to the bot</p><div>${[["today", "today"], ...day.orders.map((o) => [word(o), o.stock])].map(([name, key]) => `<button type="button" data-say="${key}" aria-pressed="false">${name}</button>`).join("")}</div></div></div>
    <div class="setup"><div class="schedule">${icon("clock", 24)}<div><b>7:30 PM on market days</b><p>The bot sends this message. You can also write a stock name to it, such as SBI, and it answers with the order.</p></div></div><h2>Set up Telegram</h2>
      <ol class="steps">${steps.map(([name, picture, words]) => `<li><span class="step-icon">${icon(picture, 18)}</span><div><h3>${name}</h3><div>${words}</div></div></li>`).join("")}</ol>
      <div class="secret">${icon("shield", 20)}<p><b>Keep the token secret.</b> This website never asks for it. The bot works while the PowerShell window is open.</p></div></div></div></div>`;
  function say(key) {
    const o = orderOf(key), chat = $("chat"), long = !o && parts.length > 3;
    main.querySelectorAll("[data-say]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.say === key)));
    chat.innerHTML = `<div class="bubble me">${o ? word(o) : "today"}</div><div class="bubble">${esc(o ? answer(o) : long ? parts.slice(0, 2).join("\n\n") : text)}${long ? `<button type="button" class="more">Show the full message</button>` : ""}</div>`;
    chat.scrollTop = 0;
    if (long) chat.querySelector(".more").onclick = () => { chat.lastElementChild.textContent = text; chat.focus(); };
  }
  main.querySelectorAll("[data-say]").forEach((b) => { b.onclick = () => say(b.dataset.say); });
  say("today");
}

// How it works ------------------------------------------------------------------------------------------
async function howPage() {
  const turn = visit, d = await get("past"), u = d.unseen, tests = [...d.periods, u];
  if (turn !== visit) return;
  const smaller = tests.filter((p) => p.strategy.max_drawdown < p.buy_and_hold.max_drawdown).length, most = Math.max(...tests.map((p) => p.buy_and_hold.max_drawdown));
  const steps = [["Market data", "database", "Prices, the Nifty 50, and NSE's delivery files. After the last close, never live."], ["Five agents", "agents", "Trend, Dip, Strength, Delivery and Volatility each give one vote."], ["Size", "mine", "Each stock starts with 9% of your capital. Each vote adds or takes away 1%."], ["Safety", "shield", "The stop loss is checked. One trade may lose at most about 1%."], ["Your order", "today", "Buy, sell, hold or wait, with shares, stop loss and target."]];
  const more = (title, words, open = "") => `<details ${open}><summary>${title}${icon("next", 16)}</summary><div>${words}</div></details>`;
  const fall = (n, kind) => `<td><span class="fall ${kind}"><i style="width:${(n / most) * 64}px"></i>${pct(-n, 0)}</span></td>`;
  main.innerHTML = `<div class="page how"><div class="page-head"><div><h1>How it works</h1><p>Fivefold follows ten large Indian stocks with fixed rules. The aim is steady profits and smaller falls.</p></div><a class="button ghosted" href="#/developer/decision">${icon("agents", 17)}See the votes of today</a></div>
    <ol class="flow">${steps.map(([name, picture, words]) => `<li><span class="flow-icon">${icon(picture, 21)}</span><h2>${name}</h2><p>${words}</p></li>`).join("")}</ol>
    <div class="how-grid"><section><h2>The rules in short</h2>
      ${more("How an order is made", `<p>Fivefold follows ten large Indian stocks. Each one starts with 9% of your capital. Five agents then vote: Trend, Dip, Strength, Delivery and Volatility. Each vote adds or takes away 1%. Open a stock and press Developer mode to see every vote.</p>`, "open")}
      ${more("How you get out", `<p>The stop loss is about four normal days of movement below the highest price since buying. It only moves up. If the price touches it, you sell half. You buy again when a week ends above it.</p><p>The target is twice as far away as the stop loss. It is a suggestion for taking profit. The results on this page do not sell at the target.</p>`)}
      ${more("Your safety limits", `<p>If a stock falls to its stop loss, one trade loses at most about 1% of your capital. The half you keep can still lose more. If your total loss reaches 12% of your capital, stop buying. Each holding is then cut to half of its normal size. Shares you sold still count. The goal for a month is +1.5%.</p>`)}</section>
      <section class="know"><h2>${icon("alert", 20)}Please know</h2><p>We finished the rules after looking at your ten stocks since 2010, and we chose these stocks today. So the future can be worse. No one can promise a profit. A price can also open below your stop loss, and then you lose more than shown.</p>
        <p>Prices are from the last market close, not live. Check the price with your broker before you order. Your capital and shares are saved only in this browser.</p></section></div>
    <section class="block"><div class="block-head"><h2>What it did in the past</h2><p>The largest fall was smaller in ${smaller} of ${tests.length} tests. They earned less in ${tests.filter((p) => p.strategy.total_return < p.buy_and_hold.total_return).length} of ${tests.length}.</p></div><div class="scroller sheet"><table class="tests"><thead><tr><th>Test</th><th>Fivefold</th><th>Largest fall</th><th>Just keeping the stocks</th><th>Largest fall</th></tr></thead><tbody>${[...d.periods.map((p) => [`Your ten stocks, ${p.period}`, p]), ["Unseen: ten other stocks, 2024-2026", u]].map(([name, p]) => `<tr><td>${name}</td><td><b>${pct(p.strategy.total_return, 0)}</b></td>${fall(p.strategy.max_drawdown, "own")}<td><b>${pct(p.buy_and_hold.total_return, 0)}</b></td>${fall(p.buy_and_hold.max_drawdown, "")}</tr>`).join("")}</tbody></table></div>
      <p class="how-sum">₹10 lakh in 2010 became <b>${lakh(d.final.strategy)}</b> with these rules, and <b>${lakh(d.final.buy_and_hold)}</b> by just keeping the same ten stocks. The rules earned less. The largest fall was ${Math.round(-d.largest_fall.strategy * 100)}%, against ${Math.round(-d.largest_fall.buy_and_hold * 100)}%. All costs are included.</p></section></div>`;
}

// Adding and changing shares ------------------------------------------------------------------------
const today = () => new Date().toLocaleDateString("en-CA");  // like 2026-12-28
function askShares(o, kind) {
  const held = me.holdings[o?.stock], title = { bought: "I bought", sold: "I sold", edit: "What I own", add: "Add holding" }[kind];
  const help = { bought: "Write down what you really paid. The website places no order.", sold: "Write down the price you got. The profit or loss counts for this month.", edit: "Correct the shares, price or date. Zero shares removes the stock.", add: "Shares you already own. They are saved only in this browser." }[kind];
  const shares = kind === "edit" ? held?.shares ?? "" : kind === "add" ? "" : o.shares, paid = kind === "edit" ? held?.paid ?? "" : kind === "add" ? "" : o.price;
  const field = (name, label, input, before = "") => `<label class="field"><span>${label}</span><span class="input">${before}${input}</span><small id="wrong-${name}" class="wrong"></small></label>`;
  ask.innerHTML = `<form novalidate><div class="ask-head">${o ? mark(o.stock) : `<span class="mark">${icon("plus")}</span>`}<div><h2 id="ask-title">${title}${o ? `: ${esc(o.name)}` : ""}</h2><p>${help}</p></div><button type="button" class="icon-button" data-close aria-label="Close">${icon("close")}</button></div>
    ${o ? "" : field("stock", "Stock", `<select name="stock">${[...day.orders].sort((a, b) => a.name.localeCompare(b.name)).map((x) => `<option value="${x.stock}">${esc(x.name)}</option>`).join("")}</select>`)}<p class="already" hidden></p>
    <div class="two">${field("shares", "Shares", `<input name="shares" type="number" inputmode="numeric" min="${kind === "edit" ? 0 : 1}" step="1" ${kind === "sold" ? `max="${held.shares}"` : ""} required value="${shares}">`)}${field("paid", "Price for one share", `<input name="paid" type="number" inputmode="decimal" min="0.05" step="0.05" required value="${paid}">`, "<i>₹</i>")}</div>
    ${kind === "sold" ? "" : field("since", "Bought on", `<input name="since" type="date" required max="${today()}" value="${(kind === "edit" && held?.since) || today()}">`)}
    <div class="ask-buttons"><button type="button" class="button ghosted" data-close>Cancel</button><button class="button main-button ${kind === "bought" ? "buy" : kind === "sold" ? "sell" : ""}">Save</button></div></form>`;
  ask.showModal();
  const form = ask.querySelector("form"), note = ask.querySelector(".already");
  form.querySelector("input").focus();
  ask.querySelectorAll("[data-close]").forEach((b) => { b.onclick = () => ask.close(); });
  function already() {  // bought and added shares are joined with the ones the person has
    const old = me.holdings[o?.stock ?? form.stock.value];
    note.hidden = !old || !["bought", "add"].includes(kind);
    if (old) note.textContent = `You own ${many(old.shares)} at ${rs(old.paid, 2)}. The new ones are added, and the price becomes the average.`;
  }
  const check = (input) => { const bad = !input.validity.valid; input.setAttribute("aria-invalid", String(bad)); input.setAttribute("aria-describedby", `wrong-${input.name}`); $(`wrong-${input.name}`).textContent = bad ? input.validationMessage : ""; return !bad; };
  already();
  form.oninput = (e) => { if (e.target.getAttribute("aria-invalid") === "true") check(e.target); already(); };
  form.onsubmit = async (e) => {
    e.preventDefault();
    const wrong = [...form.querySelectorAll("input")].filter((input) => !check(input));
    if (wrong.length) { wrong[0].focus(); return; }
    const code = o?.stock ?? form.stock.value, n = Number(form.shares.value), at = Number(form.paid.value), old = me.holdings[code] ?? { shares: 0, paid: 0 };
    if (kind === "bought" || kind === "add") me.holdings[code] = { shares: old.shares + n, paid: Number(((old.shares * old.paid + n * at) / (old.shares + n)).toFixed(2)), since: old.shares ? old.since : form.since.value };
    else if (kind === "sold") {
      const month = today().slice(0, 7);
      me.booked[month] = Number(((me.booked[month] ?? 0) + n * (at - old.paid)).toFixed(2));
      me.holdings[code] = { ...old, shares: old.shares - n };
    }
    else me.holdings[code] = { shares: n, paid: at, since: form.since.value };
    if (me.holdings[code].shares <= 0) delete me.holdings[code];
    save(); ask.close(); await again("Saved");
  };
}
ask.addEventListener("pointerdown", (e) => { if (e.target === ask) ask.close(); });  // a press outside the window closes it

// Loads the orders again after the money or the shares changed, and draws the page.
async function again(message) {
  try { await loadDay(); await show(); toast(message); } catch (problem) { main.innerHTML = problemBox(problem.message); }
}

// Clicks and changes --------------------------------------------------------------------------------
document.addEventListener("click", async (e) => {
  const at = (name) => e.target.closest(`[data-${name}]`)?.dataset[name], press = (name) => document.querySelectorAll(`[data-${name}]`).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset[name] === at(name))));
  if (at("open") && !e.target.closest("a")) location.hash = `#/stock/${at("open")}`;
  if (at("pick")) { if (narrow()) location.hash = `#/stock/${at("pick")}`; else if (list.pick !== at("pick")) { list.pick = at("pick"); drawPreview(); } }
  if (at("action")) { list.action = list.action === at("action") ? "" : at("action"); drawStocks(); }
  if (e.target.closest("[data-reset]")) { Object.assign(list, { action: "", words: "", sort: "order" }); $("search").value = ""; $("sort").value = "order"; drawStocks(); }
  if (at("view")) { list.view = at("view"); localStorage.setItem("view", list.view); drawStocks(); }
  if (at("mini")) { list.range = Number(at("mini")); press("mini"); shown?.(); }
  if (at("range")) { chart.range = Number(at("range")); press("range"); shown?.(); }
  if (at("kind")) { chart.kind = at("kind"); press("kind"); shown?.(); }
  if (at("line")) { const name = at("line"); chart.hide.has(name) ? chart.hide.delete(name) : chart.hide.add(name); e.target.closest("[data-line]").setAttribute("aria-pressed", String(!chart.hide.has(name))); shown?.(); }
  if (e.target.closest("[data-dev]")) {
    const was = scrollY;
    developer = !developer; localStorage.setItem("developer", developer ? "on" : "off");
    await stockPage(chosen);
    if (developer) $("developer")?.scrollIntoView({ behavior: calm() ? "auto" : "smooth" }); else { scrollTo(0, was); main.querySelector(".dev")?.focus({ preventScroll: true }); }
  }
  if (e.target.closest("[data-again]")) { me.booked = {}; save(); again("Counting starts again"); }
  if (at("do")) askShares(at("do") === "add" ? null : orderOf(at("for") ?? chosen), at("do"));
  if (at("copy")) {
    const button = e.target.closest("[data-copy]"), label = button.querySelector("span");
    try { await navigator.clipboard.writeText(at("copy")); label.textContent = "Copied"; button.classList.add("done"); } catch { label.textContent = "Select and copy it"; }
    setTimeout(() => { label.textContent = "Copy"; button.classList.remove("done"); }, 1800);
  }
});
document.addEventListener("input", (e) => { if (e.target.id === "search") { list.words = e.target.value; drawStocks(); } });
document.addEventListener("keydown", (e) => {  // arrow keys move through the list of stocks
  const row = e.target.closest?.("[data-pick]"), step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (!row || !step) return;
  const all = [...document.querySelectorAll("[data-pick]")], to = all[all.indexOf(row) + step];
  if (to) { e.preventDefault(); to.focus(); if (!narrow()) { list.pick = to.dataset.pick; drawPreview(); } }
});

// The total capital, in the bar and on My stocks
$("money").addEventListener("submit", (e) => { e.preventDefault(); $("amount").blur(); });
$("amount").addEventListener("keydown", (e) => { if (e.key === "Escape") { e.target.value = me.money.toLocaleString("en-IN"); e.target.blur(); } });
document.addEventListener("change", async (e) => {
  if (e.target.id === "sort") { list.sort = e.target.value; drawStocks(); }
  if (!["amount", "capital"].includes(e.target.id)) return;
  const amount = Number(e.target.value.replace(/\D/g, "")), good = amount >= 1000 && amount <= 1e9;
  $("money-help").textContent = good ? "" : "Please enter ₹1,000 to ₹100 crore";
  if (!good) { e.target.value = me.money.toLocaleString("en-IN"); setTimeout(() => { $("money-help").textContent = ""; }, 3500); return; }
  if (amount === me.money) { e.target.value = me.money.toLocaleString("en-IN"); return; }
  me.money = amount; save();
  await again(`Capital saved: ${rs(amount)}`);
});

// The menu and the pages ----------------------------------------------------------------------------
const MENU = [["", [["", "Today", "today"], ["mine", "My stocks", "mine"], ["telegram", "Telegram", "telegram"], ["how", "How it works", "how"]]], ["Developer mode", Object.entries(TABS).map(([k, [name, picture]]) => [`developer/${k}`, name, picture])]];
$("menu").innerHTML = MENU.map(([group, items]) => `<div class="${group ? "inside" : ""}">${group ? `<p>${group}</p>` : ""}${items.map(([to, name, picture]) => `<a href="#/${to}" title="${name}">${icon(picture, 19)}<span>${name}</span></a>`).join("")}</div>`).join("");
const place = () => location.hash.replace(/^#\/?/, "").split("/");
function paintMenu() {
  const [page = "", part] = place(), here = page === "stock" ? "" : page === "developer" ? `developer/${TABS[part] ? part : "decision"}` : page, o = page === "stock" && orderOf(part);
  let name = "Today";
  document.querySelectorAll("#menu a").forEach((a) => { const on = a.getAttribute("href") === `#/${here}`; on ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"); if (on) name = a.textContent; });
  $("where").innerHTML = o ? `<a href="#/">Today</a>${icon("next", 13)}<b>${esc(o.name)}</b>` : page === "developer" ? `<span>Developer mode</span>${icon("next", 13)}<b>${name}</b>` : `<b>${name}</b>`;
  document.title = `${o ? o.name : name} · Fivefold`;
}

async function show() {
  const [page = "", code, more] = place(), turn = ++visit;
  paintMenu(); shown = null; $("tip").hidden = true; scrollTo(0, 0);
  const slow = setTimeout(() => { if (turn === visit) main.innerHTML = `<div class="page ghost" aria-label="Loading"><i class="g1"></i><i class="g2"></i><i class="g3"></i></div>`; }, 160);
  try { await ({ mine: minePage, telegram: telegramPage, how: howPage, stock: () => stockPage(code), developer: () => developerPage(code, more) }[page] ?? todayPage)(); }
  catch (problem) { if (turn === visit) main.innerHTML = problemBox(problem.message); }
  finally { clearTimeout(slow); }
}
let sizing;
addEventListener("resize", () => { cancelAnimationFrame(sizing); sizing = requestAnimationFrame(() => { if ($("preview") && !narrow() && !$("preview").innerHTML) drawPreview(); shown?.(); }); });

// The menu can be made small. The choice is remembered.
function paintFold() {
  const small = document.documentElement.classList.contains("mini");
  $("fold").innerHTML = `${icon("menu", 18)}<span>Smaller menu</span>`; $("fold").setAttribute("aria-label", small ? "Make the menu wide" : "Make the menu small"); $("fold").title = $("fold").getAttribute("aria-label");
}
$("fold").addEventListener("click", () => { localStorage.setItem("menu", document.documentElement.classList.toggle("mini") ? "small" : "wide"); paintFold(); shown?.(); dispatchEvent(new Event("resize")); });
paintFold();

// Dark or light. The first visit follows the computer's own setting.
const theme = () => document.documentElement.dataset.theme;
function paintTheme(name) {
  document.documentElement.dataset.theme = name;
  const button = $("theme"), other = name === "dark" ? "light" : "dark";
  button.setAttribute("aria-label", `Switch to ${other} mode`); button.title = `Switch to ${other} mode`;
  button.innerHTML = icon(name === "dark" ? "sun" : "moon");
}
paintTheme(theme());
$("theme").addEventListener("click", () => { const name = theme() === "dark" ? "light" : "dark"; localStorage.setItem("theme", name); paintTheme(name); });
main.parentElement.querySelector(".money-save").innerHTML = icon("check", 15);
$("amount").insertAdjacentHTML("afterend", icon("edit", 14));

addEventListener("hashchange", show);
sessionStorage.removeItem("second try");
loadDay().then(show).catch((problem) => { main.innerHTML = problemBox(`${problem.message} Please start the site again.`); });
