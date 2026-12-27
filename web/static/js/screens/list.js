// Today for V4: the X-ray list. One row per stock: what to do, how much, what proves it wrong, and the past.
import { chip, day, edge, gainPercent, get, html, icon, longDay, money, number, put, share, term } from "../ui.js";

export const placeBar = (bars, now, wanted) => html`<div class="place"><p class="place-text"><b>${share(now, 1)}</b>${icon("chevron-right")}<b>${share(wanted, 1)}</b></p>
  <div class="place-bar" aria-hidden="true"><i style="width:${bars.now * 100}%"></i><b style="left:${bars.wanted * 100}%"></b></div></div>`;

const row = (c) => html`<li class="xrow panel">
  <div class="xrow-action">${chip(c.action)}</div>
  <div class="xrow-name"><h3><a href="/stock/${c.stock}" data-link>${c.company}</a></h3><p><span class="num">${money(c.close, 2)}</span> ${gainPercent(c.day_change)} <small>day</small></p></div>
  <div><p class="label">${term("Place", "Place in the account")}, now to wanted</p>${placeBar(c.bars, c.place_now, c.place_wanted)}</div>
  <div><p class="label">${term("What proves it wrong")}</p><p><b class="num">${money(c.what_proves_it_wrong, 2)}</b> <small>${c.level_broken ? "broken, half held" : `${share(-c.to_level, 1)} below`}</small></p></div>
  <div><p class="label">After ${number(c.similar_weeks)} ${term("Similar weeks", "similar weeks")}</p><p>${gainPercent(c.average)} <small>a month, ordinary ${gainPercent(c.ordinary)}</small></p><p class="xrow-edge">${edge(c.confidence)}</p></div>
  ${icon("chevron-right")}</li>`;

const group = (title, note, cards) => cards.length ? html`<section class="section"><div class="section-head"><h2>${title}</h2><p class="note">${note}</p></div><ul class="xrows">${cards.map(row)}</ul></section>` : "";

export async function render(main, { version, still }) {
  const d = await get("today", { version });
  if (!still()) return;
  const m = d.mood, h = d.honest;
  put(main, html`<div>
    <header class="head">
      <p class="data-date">${icon("calendar-days")}After the close of <b>${longDay(d.date)}</b><span>Made ${day(d.made_at.slice(0, 10))}, not live</span></p>
      <h1>${d.headline}</h1>
      <p class="lede">Fivefold is an X-ray for ten large NSE stocks: what to do, what would prove it wrong, and how often it worked before.</p>
    </header>
    <section class="mood panel" aria-labelledby="mood-title">
      <div class="mood-word"><h2 id="mood-title">Market mood</h2><p class="mood-big">${m.word}</p><p class="note">${m.effect}</p></div>
      <div class="mood-row"><p><b>${term("India VIX", "Fear")}</b> <span class="num">rank ${share(m.fear.gauge.value)}</span></p>
        <div class="track" aria-hidden="true">${m.fear.gauge.marks.map((x) => html`<i style="left:${x.place * 100}%"></i>`)}${m.fear.gauge.place == null ? "" : html`<b style="left:${m.fear.gauge.place * 100}%"></b>`}</div><p class="note">${m.fear.reason}</p></div>
      <div class="mood-row"><p><b>Nifty 50</b> <span class="num">${number(m.nifty.close)}</span></p><p class="mood-gap">${gainPercent(m.nifty.gap)}</p><p class="note">from its ${number(m.nifty.days)}-day average. For context only.</p></div>
      <div class="mood-row"><p><b>These rules, 2024-2026</b></p><p class="mood-gap">${gainPercent(h.ours)} <small>held ${gainPercent(h.held)}</small></p>
        <p class="note">Largest fall ${share(h.our_fall, 1)}, held ${share(h.held_fall, 1)}. <a href="/trust" data-link>What this proves</a></p></div>
    </section>
    ${group("Change at the next open", "The model account moves towards the wanted place.", d.cards.filter((c) => c.action !== "KEEP"))}
    ${group("Keep as it is", "No order.", d.cards.filter((c) => c.action === "KEEP"))}
    <p class="note section">Decided after the last close of the week, ${day(d.last_decision_day)}. A place is the share of a model account of ten lakh, started in January 2024. Refresh with “python run.py xray” after 7 PM. A learning project, not investment advice.</p>
  </div>`);
}
