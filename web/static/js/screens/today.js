// Today: what to do at the next open, the market mood, and one card per stock.
import { chip, colored, day, gainPercent, get, html, icon, longDay, money, number, percent, put, share, tag, term, voteBar, votes, votesSmall, voteText } from "../ui.js";

export const ladder = (card) => html`<div class="ladder" aria-hidden="true">
  <span class="ladder-risk" style="left:${card.levels[0].place * 100}%;width:${(card.levels[1].place - card.levels[0].place) * 100}%"></span>
  ${card.levels.map((l) => html`<i style="left:${l.place * 100}%"></i>`)}<b style="left:${card.close_place * 100}%"></b></div>`;

export const levels = (card) => html`<dl class="levels">
  <div><dt>${term("Entry", card.action === "BUY" ? "Entry, about" : "Entry")}</dt><dd>${money(card.entry, 2)}</dd></div>
  <div><dt>${term("Stop")}</dt><dd>${money(card.stop, 2)}</dd></div>
  <div><dt>${term("Target")}</dt><dd>${money(card.target, 2)}</dd></div>
  <div><dt>Shares</dt><dd>${number(card.shares)}</dd></div>
</dl>`;

const position = (card) => html`<li class="card panel">
  <div class="card-action">${chip(card.action)}</div>
  <h3 class="card-name"><a href="/stock/${card.stock}" data-link>${card.company}</a></h3>
  <p class="card-price"><span class="num">${money(card.close, 2)}</span> ${gainPercent(card.day_change)} <small>day</small>
    ${card.open_return == null ? "" : html`<br>${gainPercent(card.open_return)} <small>since entry</small>`}</p>
  <div class="card-levels">${levels(card)}${ladder(card)}</div>
  <div class="card-votes">${votes(card.votes)}</div>
  <p class="card-why">${card.short}</p>
</li>`;

const watching = (card) => html`<li class="watch">
  <h3><a href="/stock/${card.stock}" data-link>${card.company}</a></h3>
  <p class="num">${money(card.close, 2)}</p><p>${gainPercent(card.day_change)}</p>
  ${votesSmall(card.votes)}<p class="watch-why">${card.short}</p>${icon("chevron-right")}
</li>`;

const reading = { percent: (v) => share(v), z: (v) => number(v, 1, true) };
const gauge = (row) => html`<div class="mood-row">
  <p><b>${row.name === "Fear" ? term("India VIX", "Fear") : row.name}</b> <span class="mood-vote">${voteBar(row.vote)} vote ${voteText(row.vote)}</span></p>
  <div class="track" aria-hidden="true">${row.gauge.marks.map((m) => html`<i style="left:${m.place * 100}%"></i>`)}${row.gauge.place == null ? "" : html`<b style="left:${row.gauge.place * 100}%"></b>`}</div>
  <p class="note">${row.reason}</p></div>`;

export const mood = (m) => html`<section class="mood panel" aria-labelledby="mood-title">
  <div class="mood-word"><h2 id="mood-title">Market mood</h2><p class="mood-big">${m.word}</p><p class="note">${m.effect}</p></div>
  ${m.rows.map(gauge)}
  <div class="mood-row"><p><b>Nifty 50</b> <span class="num">${number(m.nifty.close)}</span></p>
    <p class="mood-gap">${colored(m.nifty.gap, percent(m.nifty.gap))}</p><p class="note">from its ${number(m.nifty.days)}-day average. For context only: it does not vote.</p></div>
</section>`;

export async function render(main, context) {
  if (context.info.kind === "places") return (await import("./list.js")).render(main, context);
  const { version, info, still } = context;
  const d = await get("today", { version });
  if (!still()) return;
  const active = d.cards.filter((c) => c.action !== "STAY OUT"), out = d.cards.filter((c) => c.action === "STAY OUT");
  const a = d.account;
  put(main, html`<div>
    <header class="head">
      <p class="data-date">${icon("calendar-days")}After the close of <b>${longDay(d.date)}</b><span>Saved data, not live</span></p>
      <h1>${d.headline}</h1>
      <p class="lede">Fivefold reads ten large NSE stocks after the close. Simple factors vote, and each stock gets one clear card for the next open.</p>
    </header>
    ${mood(d.mood)}
    ${active.length ? html`<section class="section"><div class="section-head"><h2>${d.count.BUY || d.count.SELL ? "Orders and positions" : "Positions we keep"}</h2>
      <p class="note account">${tag(info.runs.find((r) => r.id === d.run).tag)}Model account ${money(a.equity)}, ${gainPercent(a.return)} since ${day(a.start)}. ${share(a.invested)} invested, ${a.positions} of ${a.most} places used.</p></div>
      <ul class="cards">${active.map(position)}</ul></section>` : ""}
    ${out.length ? html`<section class="section"><div class="section-head"><h2>Staying out</h2><p class="note">${out.length} of ${d.cards.length} stocks. No order.</p></div>
      <ul class="watches">${out.map(watching)}</ul></section>` : ""}
    <p class="note section">Entry, stop and target use prices adjusted for splits and dividends. The model account shows ${info.name} on these stocks since ${day(a.start)}. <a href="/trust" data-link>The test that counts</a> is in the Trust Centre.</p>
  </div>`);
}
