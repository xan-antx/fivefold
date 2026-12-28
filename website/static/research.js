// Developer mode: how an order was made, the Factor Lab, and how the rules did in the past.
import { bars, growthChart } from "/charts.js";
import { esc, icon, lakh, many, pct, rs, tag, tone, when } from "/ui.js";

export const TABS = { decision: ["Five agents", "agents"], lab: ["Factor Lab", "lab"], past: ["Backtest", "past"], unseen: ["Unseen test", "unseen"] };
const LINES = { nifty: ["Nifty 50", "var(--nifty)"], buy_and_hold: ["Keeping the ten stocks", "var(--ink)"], strategy: ["Fivefold", "var(--own)"] };
const table = (head, rows) => `<div class="scroller"><table><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`;
let redraw = null;
addEventListener("resize", () => redraw?.());

// Fills `box` with one tab. `get` asks the server, `o` is the order of the chosen stock.
export async function openTab(box, tab, { get, mine, money, o }) {
  redraw = null;
  box.innerHTML = `<div class="ghost" aria-label="Loading"><i class="g2"></i><i class="g3"></i></div>`;
  try {
    if (tab === "lab") return await factorLab(box, get);
    const d = await get(`developer?symbol=${o.stock}&${mine()}`);
    if (!box.isConnected || box.dataset.tab !== tab) return;
    ({ decision, past, unseen })[tab](box, d, o, money);
  } catch (problem) { if (box.isConnected && box.dataset.tab === tab) box.innerHTML = `<p class="problem">${icon("alert")}<span>${esc(problem.message)}</span></p>`; }
}

// The five agents and the sum they make ---------------------------------------------------------------
const MORE = {
  Trend: "Long trends often last for months.", Dip: "Buying a small fall in a rising trend is cheaper than buying after a rise. This agent never votes against a stock.",
  Strength: "Strong stocks often stay strong for some months.", Delivery: "Our own factor. NSE publishes how many shares really reached buyers' accounts. A price rise means more when buyers keep the shares instead of selling the same day.",
  Volatility: "Nervous markets were often good times to buy. This agent never votes against a stock.",
};
function decision(box, d, o, money) {
  const a = d.agents, votes = a.steps.filter((x) => x.add), sign = (n) => (n > 0 ? "+1" : n < 0 ? "−1" : "0"), side = (n) => (n > 0 ? "yes" : n < 0 ? "no" : "none"), word = (x) => x.name.replace(" agent", "");
  const added = `${a.start}%${votes.map((x) => ` ${x.add > 0 ? "+" : "−"} ${Math.abs(x.add)}%`).join("")}`, sum = votes.length || a.halved ? `${a.halved && votes.length ? `(${added})` : added}${a.halved ? ` × ${a.half}` : ""} =` : "No votes, so it stays at";
  const result = a.action === "WAIT" ? `You own none. ${esc(a.why)} So the order is: wait.` : a.held ? `You own ${a.held}. So the order is: ${a.action.toLowerCase()}${a.order_shares ? ` ${many(a.order_shares)}` : ""}.` : `You own none. So the order is: buy ${many(a.order_shares)}.${a.order_shares < a.shares ? " That is fewer, because one trade may not lose more than 1% of your capital at the stop loss." : ""}`;
  box.innerHTML = `<div class="tab-head"><h2>How this order was made: 5 agents, one vote each</h2><p>Every stock starts with ${a.start}% of the capital. Each vote adds or takes away 1%. The agents are fixed rules, not AI, so the same prices always give the same order. Decided on ${when(a.decided_on)}.</p></div>
    <div class="fold-map"><svg class="wires" aria-hidden="true"></svg>
      <ol class="signals">${a.steps.map((x, i) => `<li><button type="button" class="signal ${side(x.add)}" data-agent="${i}" aria-pressed="false"><span class="signal-icon">${icon(word(x), 20)}</span><span class="signal-text"><b>${x.name}${word(x) === "Delivery" ? `<em>Our own factor</em>` : ""}</b><small>${esc(x.sees)}</small></span><span class="vote" aria-label="Vote ${sign(x.add)}">${sign(x.add)}</span></button></li>`).join("")}</ol>
      <div class="verdict"><small>Size for ${esc(o.name)}</small><p class="share">${a.share}%<span>of your capital</span></p><p class="sum">${sum} <b>${a.share}%</b></p><div class="verdict-order">${tag(a.action)}<span>${a.order_shares ? many(a.order_shares) : a.held ? `Keep ${many(a.held)}` : "Buy nothing now"}</span></div></div></div>
    <div class="agent-detail" aria-live="polite"></div>
    <h3 class="chain-title">From the votes to the order</h3>
    <ol class="chain"><li><small>Money for this stock</small><b>${rs(a.rupees)}</b><span>${a.share}% of ${rs(money)}</span></li><li><small>Shares</small><b>${many(a.shares)}</b><span>${rs(a.rupees)} ÷ ${rs(a.price, 2)}</span></li>
      <li class="${a.halved ? "bad" : "ok"}"><small>Stop loss check</small><b>${a.stopped ? "Only half" : a.safety ? "Safety limit" : "Full amount"}</b><span>The price is ${a.stopped ? "below" : "above"} ${rs(a.stop, 2)}, so ${a.stopped ? "only half is allowed" : "the full amount is allowed"}.${a.safety ? ` A safety limit is reached${a.stopped ? " too" : ", so only half is allowed"}.` : ""}</span></li><li class="last"><small>Your order</small><b>${a.action[0]}${a.action.slice(1).toLowerCase()}${a.order_shares ? ` ${a.order_shares}` : ""}</b><span>${result}</span></li></ol>
    <p class="note">The votes only change how much you own. They are not a chance of success. Buy, sell, hold or wait comes from the stop loss, the safety limits and what you own already.</p>
    <h3>${esc(o.name)} in the backtest</h3><div class="pair"><div>${table(["Years", "Buys", "Sales", "Profit, Fivefold", "Keeping ₹1 lakh of it"], d.stock.periods.map((p) => `<tr><td>${p.period}</td><td>${p.buys}</td><td>${p.sales}</td><td class="${tone(p.profit)}">${rs(p.profit)}</td><td class="${tone(p.keeping)}">${rs(p.keeping)}</td></tr>`))}</div>
      <div>${table(["Last trades", "Trade", "Shares", "Price"], d.stock.trades.slice(-6).reverse().map((t) => `<tr><td>${when(t.date)}</td><td class="${t.side === "buy" ? "up" : "down"}">${t.side === "buy" ? "Buy" : t.stopped ? "Sell half, stop loss" : "Sell some"}</td><td>${t.shares}</td><td>${rs(t.price, 2)}</td></tr>`))}<p class="note">For a test account of ₹10 lakh. With Developer mode on, the arrows on the stock's chart are these trades.</p></div></div>`;
  const map = box.querySelector(".fold-map"), buttons = [...box.querySelectorAll("[data-agent]")];
  function wires() {  // one line from each agent to the decision. A line without a vote is thin and grey.
    if (!map.isConnected) return;
    const at = map.getBoundingClientRect(), end = map.querySelector(".verdict").getBoundingClientRect(), flat = end.top > buttons[4].getBoundingClientRect().bottom, svg = map.querySelector(".wires");
    svg.setAttribute("viewBox", `0 0 ${at.width} ${at.height}`);
    svg.innerHTML = flat ? "" : buttons.map((b, i) => {
      const from = b.getBoundingClientRect(), x = from.right - at.left, y = from.top + from.height / 2 - at.top, x2 = end.left - at.left - 8, y2 = end.top + end.height / 2 - at.top + (i - 2) * 13, bend = (x2 - x) / 2;
      return `<path class="wire ${side(a.steps[i].add)} ${b.getAttribute("aria-pressed") === "true" ? "picked" : ""}" pathLength="1" d="M${x} ${y}C${x + bend} ${y} ${x2 - bend} ${y2} ${x2} ${y2}"/><circle class="${side(a.steps[i].add)}" cx="${x2}" cy="${y2}" r="4"/>`;
    }).join("");
  }
  function pick(i) {
    const x = a.steps[i], name = word(x);
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    box.querySelector(".agent-detail").innerHTML = `<div class="signal-icon ${side(x.add)}">${icon(name, 22)}</div><div><h3>${esc(x.looks_at)}</h3><p>${MORE[name]}</p></div><dl><div><dt>It sees</dt><dd>${esc(x.sees)}</dd></div><div><dt>It says</dt><dd><b class="${tone(x.add)}">${x.add > 0 ? "+" : x.add < 0 ? "−" : ""}${Math.abs(x.add)}%</b> ${esc(x.says)}</dd></div></dl>`;
    wires();
  }
  buttons.forEach((b, i) => { b.onclick = b.onfocus = () => pick(i); });
  pick(Math.max(0, a.steps.findIndex((x) => x.add)));
  map.classList.add("enter"); setTimeout(() => map.classList.remove("enter"), 900);
  redraw = wires;
}

// Past results ------------------------------------------------------------------------------------------
const FACTS = [["strategy", "Fivefold", "var(--own)"], ["buy_and_hold", "Keeping the ten stocks", "var(--ink)"], ["nifty", "Nifty 50", "var(--nifty)"]];
const versus = (p, digits) => `<div class="pair tight"><div><h4>Return</h4>${bars(FACTS.map(([k, name, color]) => [name, p[k].total_return, pct(p[k].total_return, digits), color]))}</div><div><h4>Largest fall</h4>${bars(FACTS.map(([k, name, color]) => [name, p[k].max_drawdown, pct(-p[k].max_drawdown, digits), color]))}</div></div>`;

function unseen(box, d) {
  const u = d.all.unseen, checks = Object.entries(u.checks), met = checks.filter((x) => x[1]).length;
  box.innerHTML = `<div class="tab-head"><h2>Unseen test: ten other stocks, run once</h2><p>The rules were frozen first. Then they ran one time on ten stocks that these rules had never seen, from January 2024 to December 2026.</p></div>${versus(u, 1)}
    <div class="checks-box"><div class="met"><b>${met} of ${checks.length}</b><span>checks met. They were written down before the test.</span></div><ul class="checks">${checks.map(([name, ok]) => `<li class="${ok ? "yes" : "no"}">${icon(ok ? "check" : "close", 16)}<b>${ok ? "Yes" : "No"}</b><span>${esc(name[0].toUpperCase() + name.slice(1))}</span></li>`).join("")}</ul></div>
    <p class="note">Run on ${when(u.run_at.slice(0, 10))}, version ${esc(u.commit)}. An older version had already run on these stocks, and the years are the same as in the backtest.</p>`;
}

function past(box, d) {
  const w = d.all, years = w.periods.map((p) => p.period), effects = (rows) => rows.map((x) => { const most = 0.25; return `<tr><td>${x.agent}</td>${years.map((p) => `<td class="heat ${tone(x[p])}"><i style="opacity:${Math.min(1, 0.12 + Math.abs(x[p]) / most) * 0.42}"></i><span>${pct(x[p], 1).replace("%", "")}</span></td>`).join("")}</tr>`; });
  box.innerHTML = `<div class="tab-head"><h2>Backtest: ₹10 lakh since January 2010</h2><p>Your ten stocks, with all taxes and costs (${lakh(w.costs)} in total). Over all these years the rules earned less than keeping the stocks, and their largest fall was smaller.</p></div>
    <dl class="figures"><div><dt>Fivefold</dt><dd class="own">${lakh(w.final.strategy)}</dd></div><div><dt>Keeping the ten stocks</dt><dd>${lakh(w.final.buy_and_hold)}</dd></div><div><dt>Largest fall, Fivefold</dt><dd>${pct(w.largest_fall.strategy, 0)}</dd></div><div><dt>Largest fall, keeping</dt><dd>${pct(w.largest_fall.buy_and_hold, 0)}</dd></div></dl><div class="growth"></div>
    <div class="pair"><div><h3>All ten stocks</h3>${table(["Years", "Fivefold", "Keeping", "Fall", "Fall, keeping", "Won"], w.periods.map((p) => `<tr><td>${p.period}</td><td>${pct(p.strategy.total_return, 0)}</td><td>${pct(p.buy_and_hold.total_return, 0)}</td><td>${pct(-p.strategy.max_drawdown, 0)}</td><td>${pct(-p.buy_and_hold.max_drawdown, 0)}</td><td>${Math.round(p.win_rate * 100)}%</td></tr>`))}</div>
      <div><h3>Targets and limits</h3>${table(["Years", "Months at +1.5%", "Overall limit hit", "Largest planned loss"], w.periods.map((p) => `<tr><td>${p.period}</td><td>${p.target_months} of ${p.months}</td><td>${p.safety === 1 ? "once" : `${p.safety} times`}</td><td>${(p.planned_loss * 100).toFixed(1)}%</td></tr>`))}</div></div>
    <div class="pair"><div><h3>Did each agent help? Points of return</h3>${table(["Agent", ...years], effects(w.added))}<p class="note">Measured by switching one agent off. Plus means it helped.</p></div>
      <div><h3>Did the safety rules help? Points</h3>${table(["Rule", ...years], effects(w.limits_cost))}<p class="note">Plus means more return, or a smaller fall. The overall limit did not make the falls smaller. It sold after the fall and missed a part of the recovery.</p></div></div>
    <p class="caution">${icon("alert")}<span>Checked: hiding all later prices on ${w.future_check.dates} random days changed ${w.future_check.passed ? "no earlier order" : "some orders"}. The rules were finished after studying your ten stocks since 2010, so that backtest is not proof. The unseen test used other stocks, but an older version had already run on them, and the years are the same.</span></p>`;
  redraw = () => box.querySelector(".growth") && growthChart(box.querySelector(".growth"), w, LINES, { main: "strategy", about: "Value of 10 lakh since 2010." });
  redraw();
}

// Factor Lab: try the rules on 2016 to 2023. The choices stay while you move between pages, and are never saved.
let tried = { off: [], values: {} };
async function factorLab(box, get) {
  const asked = () => `lab?off=${tried.off.join(",")}${Object.entries(tried.values).map(([k, v]) => `&${k}=${v}`).join("")}`;
  let turn = 0, wait, shown;
  const d = await get(asked());
  if (!box.isConnected || box.dataset.tab !== "lab") return;
  const control = (x) => `<label class="switch"><input type="checkbox" role="switch" value="${x.id}" ${tried.off.includes(x.id) ? "" : "checked"}><span class="switch-icon">${icon(x.id === "stop" ? "shield" : x.id === "overall" ? "alert" : x.name.replace(" agent", ""), 17)}</span><span>${esc(x.name)}</span><i></i></label>`;
  const safety = (x) => ["stop", "overall"].includes(x.id);
  box.innerHTML = `<div class="tab-head"><h2>Factor Lab: try the rules yourself</h2><p>Switch an agent or a safety rule off, or move a slider. All ten stocks are then tested again from 2016 to 2023. <b>This is only an experiment.</b> It never changes your orders. The best-looking setting here only fits the past.</p></div>
    <div class="bench"><form><fieldset><legend>Agents</legend>${d.switches.filter((x) => !safety(x)).map(control).join("")}</fieldset><fieldset><legend>Safety rules</legend>${d.switches.filter(safety).map(control).join("")}</fieldset>
      ${d.sliders.map((x) => `<label class="slide"><span>${esc(x.name)}</span><b data-shows="${x.id}"></b><input type="range" name="${x.id}" min="${x.low}" max="${x.high}" step="${x.step}" value="${tried.values[x.id] ?? x.real}"><small>Real rule: ${x.real}${x.unit}</small></label>`).join("")}
      <button type="button" class="button ghosted" data-real>Back to the real rules</button></form>
      <div class="result"><p class="big" aria-live="polite"></p><div class="duel"></div><div class="growth"></div><p class="note keep"></p></div></div>`;
  const form = box.querySelector("form"), result = box.querySelector(".result");
  const label = () => { d.sliders.forEach((x) => { const field = form.elements[x.id]; form.querySelector(`[data-shows="${x.id}"]`).textContent = `${field.value}${x.unit}`; field.style.setProperty("--fill", `${((field.value - x.low) / (x.high - x.low)) * 100}%`); }); form.elements.distance.disabled = tried.off.includes("stop"); };
  // The rows stay on the page, so the bars slide from the old value to the new one.
  const whole = (n) => `${Math.round(n * 100)}%`, number = (n) => n.toLocaleString("en-IN");
  const ROWS = [["Return", "return", (n) => pct(n, 1), (a, b) => b > a], ["Largest fall", "fall", (n) => pct(-n, 1), (a, b) => b < a], ["Orders", "orders", number], ["Money invested, average", "invested", whole]];
  box.querySelector(".duel").innerHTML = ROWS.map(([name, key]) => `<div class="duel-row" data-key="${key}"><h4>${name}</h4><div class="line-real"><span>Real rules</span><i><b></b></i><strong></strong></div><div class="line-tried"><span>Your test</span><i><b></b></i><strong></strong></div></div>`).join("");
  function draw(r) {
    shown = r;
    result.querySelector(".big").innerHTML = r.changed ? `Return <b>${pct(r.tried.return, 1)}</b> instead of ${pct(r.real.return, 1)}. Largest fall <b>${pct(-r.tried.fall, 1)}</b> instead of ${pct(-r.real.fall, 1)}.` : `The real rules made <b>${pct(r.real.return, 1)}</b>. Switch something off to compare.`;
    for (const [, key, show, better] of ROWS) {
      const row = box.querySelector(`[data-key=${key}]`), a = r.real[key], b = r.tried[key], most = key === "invested" ? 1 : Math.max(Math.abs(a), Math.abs(b), r.keeping[key] ?? 0);
      row.querySelectorAll("i b").forEach((bar, i) => { bar.style.width = `${Math.max(0, [a, b][i] / most) * 100}%`; });
      const [real, test] = row.querySelectorAll("strong");
      real.textContent = show(a); test.textContent = show(b); test.className = r.changed && show(a) !== show(b) && better ? (better(a, b) ? "up" : "down") : "";
    }
    result.classList.toggle("same", !r.changed);
    result.querySelector(".keep").textContent = `All costs are included. Just keeping the ten stocks made ${pct(r.keeping.return, 1)}, with a largest fall of ${pct(-r.keeping.fall, 1)}.`;
    growthChart(result.querySelector(".growth"), r, { ...(r.changed ? { tried: ["Your test", "var(--lab)"] } : {}), real: ["Real rules", "var(--own)"] }, { main: "real", height: 250, about: `Value of 10 lakh from 2016 to 2023. Real rules: ${lakh(r.value.real.at(-1))}.${r.changed ? ` Your test: ${lakh(r.value.tried.at(-1))}.` : ""}` });
  }
  async function run() {
    const mine = ++turn;
    result.classList.add("busy");
    try { const r = await get(asked()); if (mine === turn && box.isConnected) draw(r); }
    catch (problem) { if (mine === turn && box.isConnected) result.querySelector(".big").innerHTML = `<span class="down">${esc(problem.message)}</span>`; }
    if (mine === turn) result.classList.remove("busy");
  }
  form.addEventListener("submit", (e) => e.preventDefault());
  form.addEventListener("input", () => {
    tried = { off: [...form.querySelectorAll("[type=checkbox]:not(:checked)")].map((x) => x.value), values: Object.fromEntries(d.sliders.map((x) => [x.id, form.elements[x.id].value])) };
    label(); clearTimeout(wait); wait = setTimeout(run, 250);
  });
  form.querySelector("[data-real]").onclick = () => {
    clearTimeout(wait); tried = { off: [], values: {} };
    form.querySelectorAll("[type=checkbox]").forEach((x) => { x.checked = true; });
    d.sliders.forEach((x) => { form.elements[x.id].value = x.real; });
    label(); run();
  };
  label(); draw(d);
  redraw = () => result.isConnected && draw(shown);
}
