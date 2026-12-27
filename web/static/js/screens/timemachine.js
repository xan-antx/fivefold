// Time Machine: go to a past day, decide with only the past, then reveal what happened.
import { fillView, ohlc, prices, tradeView } from "../charts.js";
import { chip, day, gainMoney, gainPercent, get, html, icon, longDay, money, onSegment, percent, plural, problem, put, say, segments, share, term, votes, votesSmall } from "../ui.js";
import { REASONS, tradeFacts, wentWrong } from "../trade.js";
import { ladder, levels } from "./today.js";
import { recordBlock } from "./xray.js";

const HIDDEN_BARS = 34, SPEEDS = [["900", "Slow"], ["350", "Fast"]];
const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// The two kinds of version: whole trades (V1 to V3), or a place for every stock (V4).
const past = (view) => view.trades ? tradeView(view.trades) : fillView(view.fills, view.level_path);

const placePanel = (view, card) => html`<dl class="levels"><div><dt>${term("Place", "Place now")}</dt><dd>${share(card.place_now, 1)}</dd></div><div><dt>Place wanted</dt><dd>${share(card.place_wanted, 1)}</dd></div></dl>
  <div class="proves"><p class="label">${term("What proves it wrong")}</p>${card.level == null ? "" : html`<p class="proves-price">${money(card.level, 2)}</p>`}<p>${card.plan.what_proves_it_wrong_in_words}</p></div>
  <ul class="reasons">${card.plan.reasons.map((r) => html`<li>${r}</li>`)}</ul>
  ${view.record ? html`<div><p class="note">What the past said on that day. Weeks with: ${view.record.looks_like}.</p>${recordBlock(view.record.periods[0])}</div>` : html`<p class="note">The record of similar weeks starts in 2016.</p>`}`;
const tradePanel = (card) => html`${card.entry == null ? html`<p class="verdict-close num">${money(card.close, 2)} <small>last close</small></p>` : html`${levels(card)}${ladder(card)}`}${votes(card.votes)}<p>${card.why}</p>`;

const placeAfter = (next, company) => html`<h2>${next.story.lost ? "It fell" : "It rose"}: ${gainPercent(next.story.main?.stock)} in ${next.story.main?.name}</h2>
  <table class="table narrow after-table"><thead><tr><th scope="col">After this day</th><th scope="col">${company}</th><th scope="col">Nifty 50</th></tr></thead><tbody>${next.results.map((r) =>
    html`<tr><th scope="row">${r.name[0].toUpperCase() + r.name.slice(1)}</th><td>${r.stock == null ? "not known yet" : gainPercent(r.stock)}</td><td>${r.nifty == null ? "not known yet" : gainPercent(r.nifty)}</td></tr>`)}</tbody></table>
  <section class="wrong"><h3>${next.story.lost ? "What went wrong?" : "What happened?"}</h3><ul>${next.story.lines.map((line) => html`<li>${line}</li>`)}</ul></section>`;
const tradeAfter = (next, company) => next.trade ? html`<h2>${next.trade.profit > 0 ? "It made money" : "It lost money"}: ${gainMoney(next.trade.profit)}</h2>
  <p>${plural(next.trade.shares, "share")} of ${company}, held ${plural(next.trade.sessions_held, "session")}. ${REASONS[next.trade.exit_reason]}.</p>${tradeFacts(next.trade)}${wentWrong(next.story)}`
  : html`<h2>No trade in ${company}</h2><p>The rules did not hold it. The price moved ${gainPercent(next.move)} over the next ${plural(next.sessions, "session")}, to ${day(next.until)}.</p>`;

export async function render(main, { site, version, info, query, still }) {
  const places = info.kind === "places";
  let group = info.groups.find((g) => g.id === query.get("group")) || info.groups.find((g) => g.stocks.includes(query.get("stock"))) || info.groups[0];
  const shortcuts = Object.fromEntries(await Promise.all(info.groups.map(async (g) => [g.id, await get("moments", { version, group: g.id })])));
  if (!still()) return;
  const first = places ? shortcuts[group.id].at(-2) : shortcuts[group.id][0];
  let date = query.get("date") || first.date, stock = query.get("stock") || first.stock;
  let view = null, chart = null, timer = null, busy = false, speed = 900, revealed = false, request = 0, drawing = null;

  put(main, html`<div>
    <header class="head tool"><h1>Time Machine</h1>
      <p class="lede">Pick a past day. Nothing after it is loaded, so you see only what the rules could see.</p></header>
    <section class="deck panel" aria-label="Choose a day">
      <label class="field"><span>After the close of</span><input type="date" id="date"></label>
      <div class="transport" role="group" aria-label="Move through time">
        <button type="button" class="icon-button" data-step="-5" aria-label="Back one week">${icon("chevrons-left")}</button>
        <button type="button" class="icon-button" data-step="-1" aria-label="Back one trading day">${icon("chevron-left")}</button>
        <button type="button" class="button" id="play"></button>
        <button type="button" class="icon-button" data-step="1" aria-label="Forward one trading day">${icon("chevron-right")}</button>
        <button type="button" class="icon-button" data-step="5" aria-label="Forward one week">${icon("chevrons-right")}</button>
      </div>
      ${segments("Playing speed", SPEEDS, "900")}
      ${info.groups.length > 1 ? html`<label class="field"><span>Stocks</span><select id="group">${info.groups.map((g) => html`<option value="${g.id}" ${g === group ? "selected" : ""}>${g.name}</option>`)}</select></label>` : ""}
      <div class="shortcuts" id="shortcuts" role="group" aria-label="Interesting days"></div>
    </section>
    <div id="stage"></div></div>`);
  const stage = document.getElementById("stage"), input = document.getElementById("date"), play = document.getElementById("play");

  const drawShortcuts = () => put(document.getElementById("shortcuts"), [...info.groups].reverse().flatMap((g) => shortcuts[g.id].map((s) =>
    html`<button type="button" class="link" data-date="${s.date}" data-stock="${s.stock}" data-group="${g.id}">${s.name}</button>`)));
  const drawPlay = () => put(play, timer ? html`${icon("pause")}Pause` : html`${icon("play")}Play`);
  const pause = () => { const playing = !!timer; stop(); if (playing && places) load(); };   // reads the track record again
  const stop = () => {   // also drops a step that is still on its way
    clearInterval(timer);
    if (timer) { request++; busy = false; }
    timer = null;
    drawPlay();
  };

  function drawStage() {   // the frame is drawn once; later steps only change its parts
    put(stage, html`<div class="machine">
      <section class="chart" aria-label="Price until this day">
        <div class="chart-top"><h2 id="machine-stock"></h2><p class="legend" id="legend"></p></div>
        <div class="machine-chart"><div class="chart-box" style="--h:clamp(300px,50vh,440px)" aria-label="Candles up to the chosen day. Use the arrow keys to read each day."></div>
          <div class="future" id="future"><p>${icon("lock")}<span>The future is hidden.<br>It has not been loaded.</span></p><button type="button" class="button main" data-reveal>${icon("eye")}Reveal</button></div></div>
        <div id="after"></div>
      </section>
      <section class="panel verdict" id="verdict" aria-label="Decision"></section>
    </div>
    <section class="section"><div class="section-head"><h2 id="all-title">All ten decisions</h2><p class="note" id="account"></p></div>
      <ul class="picks" id="picks"></ul></section>`);
  }

  const cover = () => {
    const x = chart?.edge(), future = document.getElementById("future");
    if (!future || x == null) return;
    future.style.left = `${x + 6}px`;
    future.style.right = `${chart.axis()}px`;
  };

  function draw() {
    const card = view.cards.find((c) => c.stock === stock), a = view.account;
    if (!document.getElementById("verdict")) drawStage();
    input.value = view.date;
    input.min = view.moves.first;
    input.max = view.moves.last;
    for (const button of main.querySelectorAll("[data-step]")) button.disabled = button.dataset.step < 0 ? !view.moves.back : !view.moves.forward;
    document.getElementById("machine-stock").textContent = card.company;
    document.getElementById("future").hidden = !view.can_reveal;
    put(document.getElementById("after"), "");
    if (chart) chart.draw(view.candles, past(view));
    else {
      chart = prices(stage.querySelector(".chart-box"), { candles: view.candles, view: past(view), futureBars: HIDDEN_BARS, onMove(row, level) {
        put(document.getElementById("legend"), row ? html`<span><b>${day(row[0])}</b></span>${ohlc(row).slice(3).map(([n, v]) => html`<span>${n} <b>${v}</b></span>`)}${level ? html`<span>${places ? "Level" : "Stop"} <b>${money(level, 2)}</b></span>` : ""}` : "");
      } });
      chart.chart.timeScale().subscribeVisibleLogicalRangeChange(() => requestAnimationFrame(cover));
      chart.chart.timeScale().subscribeSizeChange(() => requestAnimationFrame(() => { if (chart?.edge() == null) return; if (!revealed) chart.range(0); cover(); }));
    }
    chart.range(0);
    chart.lines(places || card.entry == null ? [] : [{ name: "Entry", price: card.entry }]);
    requestAnimationFrame(cover);
    put(document.getElementById("verdict"), html`<div class="verdict-top">${chip(card.action)}<p class="note">${longDay(places ? view.decided : view.date)}</p></div>
      ${places ? placePanel(view, card) : tradePanel(card)}
      ${view.can_reveal ? html`<button type="button" class="button main" id="reveal" data-reveal>${icon("eye")}Reveal what happened</button>` : html`<p class="note">This is the last day of its test period, so there is no future to show.</p>`}`);
    put(document.getElementById("account"), html`Model account ${money(a.equity)}, ${gainPercent(a.return)} since ${day(a.start)}. ${share(a.invested)} invested.${places ? " The last column is the wanted place." : ""}`);
    put(document.getElementById("picks"), view.cards.map((c) => html`<li><button type="button" class="pick" data-stock="${c.stock}" aria-pressed="${c.stock === stock}">
      <span class="pick-name">${c.company}</span>${chip(c.action)}<span class="num">${money(c.close, 2)}</span>${places ? html`<span class="pick-place num">${share(c.place_wanted, 1)}</span>` : votesSmall(c.votes)}</button></li>`));
  }

  async function load(step = 0) {
    const mine = ++request;
    busy = true;
    revealed = false;
    cancelAnimationFrame(drawing);
    stage.classList.toggle("busy", !timer && !!view);
    try {
      const next = await get("moment", { version, group: group.id, date, step, stock, record: timer ? 0 : 1 });
      if (mine !== request || !still()) return;
      view = next;
      date = view.date;
      history.replaceState(null, "", `/time-machine?date=${date}&stock=${stock}${group === info.groups[0] ? "" : `&group=${group.id}`}`);
      draw();
      if (!timer) say(`${longDay(date)}. ${view.headline}`);
      if (timer && !view.moves.forward) stop();
    } catch (error) {
      if (mine !== request || !still()) return;
      stop();
      chart?.remove();
      chart = null;
      view = null;
      put(stage, problem(error.message, html`<button type="button" class="button" id="back">Go to a day that works</button>`));
      document.getElementById("back").addEventListener("click", () => { ({ date, stock } = shortcuts[group.id][0]); load(); });
    } finally {
      if (mine === request) { busy = false; stage.classList.remove("busy"); }
    }
  }

  async function reveal() {
    if (revealed) return;
    stop();
    revealed = true;
    const buttons = [...stage.querySelectorAll("[data-reveal]")], mine = request;
    buttons.forEach((button) => { button.disabled = true; });
    try {
      const next = await get("reveal", { version, date, stock, group: group.id });
      if (mine !== request || !still()) return;
      const known = view.candles, later = next.candles.filter(([time]) => time > date);
      let before = past(view), all = before;
      if (places) all = fillView([...view.fills, ...next.fills], [...view.level_path, ...next.level_path.filter(([time]) => time > date)]);
      else if (next.trade) {
        const earlier = view.trades.filter((t) => t.entry_date !== next.trade.entry_date);
        before = tradeView(earlier);
        all = tradeView([...earlier, next.trade]);
      }
      document.getElementById("future").hidden = true;
      const finish = () => {
        chart.draw([...known, ...later], all);
        chart.fit();
        const company = site.names[stock];
        put(document.getElementById("after"), html`<div class="after fade" tabindex="-1">${places ? placeAfter(next, company) : tradeAfter(next, company)}</div>`);
        const after = document.querySelector(".after");
        after.focus({ preventScroll: true });
        after.scrollIntoView({ block: "nearest", behavior: calm() ? "auto" : "smooth" });
        document.getElementById("reveal").hidden = true;
      };
      if (calm()) return finish();
      const started = performance.now(), length = Math.min(1400, 300 + later.length * 14);
      const grow = (now) => {   // the future draws itself, day by day
        if (mine !== request || !still()) return;
        const part = Math.min(1, (now - started) / length);
        if (part === 1) return finish();
        chart.draw([...known, ...later.slice(0, Math.ceil(part * later.length))], before);
        chart.fit();
        drawing = requestAnimationFrame(grow);
      };
      drawing = requestAnimationFrame(grow);
    } catch (error) {
      revealed = false;
      buttons.forEach((button) => { button.disabled = false; });
      put(document.getElementById("after"), problem(error.message, html`<span></span>`));
    }
  }

  main.addEventListener("click", onClick);
  function onClick(event) {
    const button = event.target.closest("button");
    if (!button) return;
    if ("reveal" in button.dataset) reveal();
    else if (button.dataset.step) { stop(); load(Number(button.dataset.step)); }
    else if (button.dataset.date) { stop(); ({ date, stock } = button.dataset); group = info.groups.find((g) => g.id === button.dataset.group); const picker = document.getElementById("group"); if (picker) picker.value = group.id; load(); }
    else if (button.classList.contains("pick")) { stop(); stock = button.dataset.stock; load(); document.getElementById("machine-stock")?.scrollIntoView({ block: "nearest" }); }
    else if (button === play) {
      if (timer) return pause();
      timer = setInterval(() => !busy && load(1), speed);
      drawPlay();
      load(1);
    }
  }
  function onKey(event) {   // left and right arrows step through time
    if (!["ArrowLeft", "ArrowRight"].includes(event.key) || event.target.closest?.("input, select, .chart-box, dialog") || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    stop();
    if (!busy) load(event.key === "ArrowLeft" ? -1 : 1);
  }
  document.addEventListener("keydown", onKey);
  input.addEventListener("change", () => { if (input.value) { stop(); date = input.value; load(); } });
  document.getElementById("group")?.addEventListener("change", (event) => {
    stop();
    group = info.groups.find((g) => g.id === event.target.value);
    ({ date, stock } = shortcuts[group.id][0]);
    load();
  });
  onSegment(main.querySelector(".deck .segments"), (id) => {
    speed = Number(id);
    if (timer) { clearInterval(timer); timer = setInterval(() => !busy && load(1), speed); }
  });
  drawShortcuts();
  drawPlay();
  await load();
  return () => { clearInterval(timer); cancelAnimationFrame(drawing); request++; chart?.remove(); chart = null; document.removeEventListener("keydown", onKey); main.removeEventListener("click", onClick); };
}
