// Fivefold website. The server decides every order. This file only draws it, and remembers the person's money and shares in the browser.
const $ = (id) => document.getElementById(id), main = $("main"), ask = $("ask");
const esc = (text) => String(text ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const rs = (n, digits = 0) => `${n < 0 ? "−" : ""}₹${Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
const pct = (n, digits = 2) => `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n * 100).toFixed(digits)}%`;
const tone = (n) => (n > 0 ? "up" : n < 0 ? "down" : "");
const when = (day) => new Date(`${day}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const many = (n) => `${n.toLocaleString("en-IN")} share${n === 1 ? "" : "s"}`;

// What the person told us. It stays in this browser.
const me = Object.assign({ money: 100000, holdings: {}, booked: {} }, JSON.parse(localStorage.getItem("fivefold") ?? "{}"));
const save = () => localStorage.setItem("fivefold", JSON.stringify(me));
const mine = () => `money=${me.money}&hold=${Object.entries(me.holdings).map(([s, h]) => `${s}:${h.shares}:${h.paid}:${h.since ?? ""}`).join(",")}&booked=${Object.entries(me.booked).map((x) => x.join(":")).join(",")}`;  // booked: profit or loss of sold shares, by month
let day, chosen, range = 125;

async function get(path) {
  const reply = await fetch(`/api/${path}`), body = await reply.json();
  if (!reply.ok) throw new Error(body.error);
  return body;
}

async function loadDay() {
  day = await get(`today?${mine()}`);
  const m = day.market;
  $("market").innerHTML = `<span>Nifty 50<b>${m.nifty.toLocaleString("en-IN")}</b><span class="${tone(m.nifty_change)}">${pct(m.nifty_change)}</span></span>`;
  $("until").textContent = `Prices at close, ${when(day.until)}`;
  $("amount").value = me.money.toLocaleString("en-IN");
}

// The order box ------------------------------------------------------------------------------------
function headline(o) {
  if (o.action === "BUY") return [`Buy ${many(o.shares)}`, `at about ${rs(o.price, 2)} = ${rs(o.cost)}`];
  if (o.action === "SELL") return [`Sell ${many(o.shares)}`, `of your ${o.held}, at about ${rs(o.price, 2)}`];
  if (o.action === "HOLD") return ["Hold", `Keep your ${many(o.held)}`];
  return ["Wait", o.buy_above ? "Do not buy it now" : "Not enough money for one share"];
}

function ticket(o) {
  const [big, small] = headline(o), rows = [];
  if (o.held) rows.push(["You own", many(o.held), o.bought_at ? `Bought at ${rs(o.bought_at, 2)}` : ""], ["Your profit or loss", `<span class="${tone(o.profit)}">${rs(o.profit)}</span>`, pct(o.profit_share)]);
  if (o.stop && o.shares_after) rows.push(["Stop loss", `<span class="down">${rs(o.stop, 2)}</span>`, ""], ["Target", `<span class="up">${rs(o.target, 2)}</span>`, "A good price to take your profit."]);
  if (o.hold_till && o.shares_after) rows.push(["Hold till", `about ${when(o.hold_till)}`, `Or until the stop loss or target is reached. In the past this took ${o.hold_weeks[0]} to ${o.hold_weeks[1]} weeks.`]);
  if (o.buy_above) rows.push(["Buy only above", rs(o.buy_above, 2), "Wait until a week ends above this price."]);
  return `<div class="act ${o.action}"><span class="for">${esc(o.name)}</span>${big}<small>${small}</small></div><p>${esc(o.why)}</p>
    ${o.could_lose !== undefined ? `<div class="outcomes"><div class="lose">Loss if it falls to the stop loss<b>${rs(o.could_lose)}</b></div><div class="make">Profit if it reaches the target<b>${rs(o.could_make)}</b></div></div><p>${esc(o.after_stop)}</p>` : ""}
    <dl class="rows">${rows.map(([name, value, note]) => `<div><dt>${name}</dt><dd>${value}</dd>${note ? `<p>${note}</p>` : ""}</div>`).join("")}</dl>
    ${o.past?.tries ? `<p class="small soft">With the same distances, the target came before the stop loss in ${Math.round(o.past.target_first * 100)} of 100 past tries.</p>` : ""}
    ${o.action === "BUY" ? `<button class="main-button buy" data-do="bought">I bought this</button>` : ""}${o.action === "SELL" ? `<button class="main-button sell" data-do="sold">I sold this</button>` : ""}
    ${o.held ? `<button class="link" data-do="edit">Change what I own</button>` : o.action !== "BUY" ? `<button class="link" data-do="edit">I already own this</button>` : ""}`;
}

// The candle chart ----------------------------------------------------------------------------------
function drawChart(box, s, o, trades = []) {
  const W = box.clientWidth, H = box.clientHeight, axis = 66, foot = 24, from = Math.max(0, s.days.length - range), n = s.days.length - from;
  const lines = o.stop ? [["Target", o.target, "var(--up)"], ["Stop", o.stop, "var(--down)"]] : o.buy_above ? [["Buy above", o.buy_above, "var(--wait)"]] : [];
  const room = o.stop ? Math.min(150, W * 0.2) : 24, inside = W - axis - room, step = inside / n;
  const seen = [...s.high.slice(from), ...s.low.slice(from), ...lines.map((l) => l[1])], span = Math.max(...seen) - Math.min(...seen), low = Math.min(...seen) - span * 0.06, high = Math.max(...seen) + span * 0.06;
  const bars = H * 0.13, X = (i) => (i - from + 0.5) * step, Y = (v) => 8 + (1 - (v - low) / (high - low)) * (H - foot - bars - 8), most = Math.max(...s.volume.slice(from));
  const unit = 10 ** Math.floor(Math.log10((high - low) / 5)), gap = [1, 2, 5, 10].map((k) => k * unit).find((k) => (high - low) / k <= 7);
  let svg = "", labels = "";
  for (let v = Math.ceil(low / gap) * gap; v < high; v += gap) {
    svg += `<line x1="0" x2="${W - axis}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/>`;
    if (![...lines.map((l) => l[1]), o.price].some((p) => Math.abs(Y(p) - Y(v)) < 16)) labels += `<text x="${W - axis + 8}" y="${Y(v) + 4}">${v.toLocaleString("en-IN")}</text>`;
  }
  if (o.stop) {
    const x = inside + 4, w = room - 8;  // green is the way to the target, red is the way to the stop loss
    svg += `<rect x="${x}" width="${w}" y="${Y(o.target)}" height="${Y(o.price) - Y(o.target)}" fill="var(--up)" opacity=".16"/><rect x="${x}" width="${w}" y="${Y(o.price)}" height="${Y(o.stop) - Y(o.price)}" fill="var(--down)" opacity=".16"/>`;
  }
  let month = "", lastLabel = -80;
  for (let i = from; i < s.days.length; i++) {
    const x = X(i), up = s.close[i] >= s.open[i], color = up ? "var(--up)" : "var(--down)", top = Y(Math.max(s.open[i], s.close[i])), tall = Math.max(1, Math.abs(Y(s.open[i]) - Y(s.close[i]))), wide = Math.max(1, step * 0.68);
    svg += `<path d="M${x.toFixed(1)} ${Y(s.high[i]).toFixed(1)}V${Y(s.low[i]).toFixed(1)}" stroke="${color}"/><rect x="${(x - wide / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${wide.toFixed(1)}" height="${tall.toFixed(1)}" fill="${color}"/>`;
    const v = (s.volume[i] / most) * bars * 0.9;
    svg += `<rect x="${(x - wide / 2).toFixed(1)}" y="${(H - foot - v).toFixed(1)}" width="${wide.toFixed(1)}" height="${v.toFixed(1)}" fill="${color}" opacity=".28"/>`;
    const label = new Date(`${s.days[i]}T00:00:00`).toLocaleDateString("en-GB", { month: "short", year: "2-digit" });
    if (label !== month && x - lastLabel > 72 && x < inside - 30) { labels += `<text x="${x}" y="${H - 6}">${label}</text>`; lastLabel = x; }
    month = label;
  }
  for (const [name, color] of [["ema20", "var(--ema20)"], ["ema50", "var(--ema50)"]]) svg += `<path d="${s[name].slice(from).map((v, i) => `${i ? "L" : "M"}${X(i + from).toFixed(1)} ${Math.min(H - foot, Math.max(0, Y(v))).toFixed(1)}`).join("")}" fill="none" stroke="${color}" stroke-width="1.75"/>`;
  for (const t of trades) {
    const i = s.days.indexOf(t.date);
    if (i < from) continue;
    const buy = t.side === "buy", y = buy ? Y(s.low[i]) + 9 : Y(s.high[i]) - 9, d = buy ? 7 : -7;
    svg += `<path d="M${X(i)} ${y - d * 0.4}l5 ${d}h-10z" fill="${buy ? "var(--up)" : "var(--down)"}" stroke="var(--bg)"><title>${when(t.date)}: ${buy ? "bought" : "sold"} at ${t.price}</title></path>`;
  }
  const own = o.held && o.bought_at > low && o.bought_at < high ? [["You paid", o.bought_at, "var(--hold)"]] : [];
  for (const [name, value, color] of [...lines, ...own]) labels += `<line x1="0" x2="${W - axis}" y1="${Y(value)}" y2="${Y(value)}" stroke="${color}" stroke-width="1.5" stroke-dasharray="6 4"/><text x="6" y="${Y(value) - 6}" style="fill:${color};font-weight:700;paint-order:stroke;stroke:var(--bg);stroke-width:4px">${name}</text>${price(value, color)}`;
  function price(value, color) { return `<rect x="${W - axis}" y="${Y(value) - 10}" width="${axis}" height="20" rx="3" fill="${color}"/><text x="${W - axis + 6}" y="${Y(value) + 4}" style="fill:var(--bg);font-weight:700">${value.toLocaleString("en-IN", { maximumFractionDigits: value < 10000 ? 1 : 0 })}</text>`; }
  box.innerHTML = `<svg role="img" aria-label="Daily prices of ${esc(s.name)}">${svg}${labels}<line x1="0" x2="${W - axis}" y1="${Y(o.price)}" y2="${Y(o.price)}" stroke="var(--ink)" stroke-dasharray="2 3"/>${price(o.price, "var(--ink)")}<line id="cross" y1="0" y2="${H - foot}" stroke="var(--soft)" stroke-dasharray="3 3" visibility="hidden"/></svg>`;
  const cross = box.querySelector("#cross"), out = $("reading");
  box.onpointermove = (e) => {
    const i = Math.min(s.days.length - 1, Math.max(from, Math.floor((e.clientX - box.getBoundingClientRect().left) / step) + from));
    cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
    out.textContent = `${when(s.days[i])}   Open ${s.open[i]}  High ${s.high[i]}  Low ${s.low[i]}  Close ${s.close[i]}`;
  };
  box.onpointerleave = () => { cross.setAttribute("visibility", "hidden"); out.textContent = ""; };
}

// Pages ---------------------------------------------------------------------------------------------
let shown, developer = localStorage.getItem("developer") === "on";

function spark(values, up) {
  const low = Math.min(...values), high = Math.max(...values);
  return `<svg class="spark" viewBox="0 0 90 28" width="90" height="28" aria-hidden="true"><path d="${values.map((v, i) => `${i ? "L" : "M"}${((i / (values.length - 1)) * 88 + 1).toFixed(1)} ${(26 - ((v - low) / (high - low || 1)) * 24).toFixed(1)}`).join("")}" fill="none" stroke="${up ? "var(--up)" : "var(--down)"}" stroke-width="1.5"/></svg>`;
}

function todayPage() {
  const count = (a) => day.orders.filter((o) => o.action === a).length, say = [["BUY", "to buy"], ["SELL", "to sell"], ["HOLD", "to hold"], ["WAIT", "to wait for"]].filter(([a]) => count(a)).map(([a, t]) => `${count(a)} ${t}`);
  main.className = "scroll";
  main.innerHTML = `<div class="page wide">${day.limits.stop_buying ? `<p class="problem alarm"><b>Stop buying.</b> ${esc(day.limits.stop_buying)}</p>` : ""}<h1>Today: ${say.join(", ")}</h1><p class="soft">Orders for the next market day. Open a stock to see why. At the stop loss you sell about half. The shares you keep can still lose more.</p>
    <div class="scroller"><table class="orders"><thead><tr><th>Stock</th><th>Order</th><th>Price</th><th>Last 30 days</th><th>Stop loss</th><th>Target</th><th>Hold till</th><th>Loss if it falls to the stop loss</th><th>Profit at the target</th></tr></thead><tbody>
    ${day.orders.map((o) => `<tr data-open="${o.stock}"><td><a href="#/stock/${o.stock}"><b>${esc(o.name)}</b></a></td>
      <td data-label="Order"><span class="tag ${o.action}">${o.action}</span><small>${o.shares ? many(o.shares) : o.held ? `you own ${o.held}` : "&nbsp;"}</small></td>
      <td data-label="Price">${rs(o.price, 2)}<small class="${tone(o.day_change)}">${pct(o.day_change)}</small></td><td class="hide">${spark(o.line, o.line.at(-1) >= o.line[0])}</td>
      ${o.stop && o.shares_after ? `<td data-label="Stop loss" class="down">${rs(o.stop, 2)}</td><td data-label="Target" class="up">${rs(o.target, 2)}</td><td data-label="Hold till">${when(o.hold_till)}</td><td data-label="Loss if it falls to the stop loss">${rs(o.could_lose)}<small>then sell ${o.sell_at_stop} of ${o.shares_after}</small></td><td data-label="Profit at the target">${rs(o.could_make)}</td>`
      : `<td colspan="5" class="note">${o.buy_above ? `Buy only if a week ends above ${rs(o.buy_above, 2)}` : esc(o.why)}</td>`}</tr>`).join("")}</tbody></table></div></div>`;
}

const VERDICT = { BUY: "Why this is good to buy", SELL: "Why to sell some", HOLD: "Why to hold", WAIT: "Why to wait" };
const NUMBERS = { "market value in rupees": ["Company value", (n) => `₹${(n / 1e12).toFixed(2)} lakh crore`], "price to earnings": ["Price to earnings (P/E)", (n) => n.toFixed(1)], "price to book": ["Price to book (P/B)", (n) => n.toFixed(1)],
  "return on equity": ["Return on equity", (n) => pct(n, 1)], "revenue growth": ["Sales growth", (n) => pct(n, 1)], "earnings growth": ["Profit growth", (n) => pct(n, 1)], "profit margin": ["Profit margin", (n) => pct(n, 1)] };

async function stockPage(code) {
  const o = day.orders.find((x) => x.stock === code);
  if (!o) return todayPage();
  chosen = code;
  const s = await get(`stock?symbol=${code}`);
  if (chosen !== code) return;
  const at = day.orders.indexOf(o), next = day.orders[(at + 1) % day.orders.length], list = (items, mark, name) => (items.length ? `<div class="${mark}"><h3>${name}</h3><ul>${items.map((x) => `<li><b>${esc(x.title)}</b><span>${esc(x.text)}</span></li>`).join("")}</ul></div>` : "");
  main.className = "scroll";
  main.innerHTML = `<div class="page wide stock"><div class="crumbs"><a href="#/">All stocks</a><a href="#/stock/${next.stock}">Next: ${esc(next.name)}</a><button class="dev" data-dev aria-pressed="${developer}">Developer mode</button></div>
    <div class="quote"><h1>${esc(o.name)}</h1><span class="soft small">NSE: ${o.stock}</span><span class="price">${rs(o.price, 2)}</span><span class="${tone(o.day_change)}">${pct(o.day_change)} on the day</span></div><p class="soft">${esc(s.about)}</p>
    <div class="deal"><section><div class="tools">${[[22, "1M"], [63, "3M"], [125, "6M"], [250, "1Y"]].map(([n, t]) => `<button data-range="${n}" aria-pressed="${n === range}">${t}</button>`).join("")}<span class="legend"><i style="background:var(--ema20)"></i>EMA 20: ${rs(s.ema20.at(-1), 2)}<i style="background:var(--ema50)"></i>EMA 50: ${rs(s.ema50.at(-1), 2)}</span></div><output id="reading"></output><div class="chart" id="chart"></div></section>
      <aside class="ticket" aria-label="Your order">${ticket(o)}</aside></div>
    <div id="developer"></div>
    <section class="block"><h2>${VERDICT[o.action]}</h2><div class="points">${list(s.good, "good", "Good")}${list(s.watch, "watch", "Watch out for")}</div><p class="small soft">The order follows the price rules. Company numbers and news are for your information.</p></section>
    <section class="block pair"><div><h2>Returns</h2><table><thead><tr><th>Over</th><th>${esc(o.name)}</th><th>Nifty 50</th></tr></thead><tbody>${Object.entries(s.returns).map(([name, r]) => `<tr><td>${name[0].toUpperCase() + name.slice(1)}</td><td class="${tone(r.stock)}">${pct(r.stock, 1)}</td><td class="${tone(r.nifty)}">${pct(r.nifty, 1)}</td></tr>`).join("")}</tbody></table>
        <h2 style="margin-top:32px">Lowest and highest in one year</h2><div class="yearbar"><span>${rs(s.year_low, 2)}</span><div><i style="left:${((o.price - s.year_low) / (s.year_high - s.year_low)) * 100}%"></i></div><span>${rs(s.year_high, 2)}</span></div></div>
      <div><h2>Company numbers</h2><table><tbody>${Object.entries(s.numbers).filter(([k, n]) => NUMBERS[k] && n !== null).map(([k, n]) => `<tr><td>${NUMBERS[k][0]}</td><td><b>${NUMBERS[k][1](n)}</b></td></tr>`).join("") || `<tr><td>Not available now</td></tr>`}</tbody></table>${s.numbers_from ? `<p class="small soft">Yahoo Finance, ${when(s.numbers_from)}</p>` : ""}</div></section>
    ${s.news.length ? `<section class="block"><h2>News</h2><ul class="news">${s.news.map((x) => `<li><a href="${esc(/^https?:/.test(x.link) ? x.link : "#")}" target="_blank" rel="noopener">${esc(x.title)}</a><span class="soft small">${esc(x.publisher)}, ${when(String(x.published).slice(0, 10))}</span></li>`).join("")}</ul></section>` : ""}</div>`;
  let trades = [];
  shown = () => $("chart") && drawChart($("chart"), s, o, trades);
  shown();
  if (!developer) return;
  $("developer").innerHTML = `<section class="lab"><p class="soft">Loading the agents and the backtest…</p></section>`;
  try {
    const d = await get(`developer?symbol=${code}&${mine()}`);
    if (chosen !== code || !$("developer")) return;
    trades = d.stock.trades;
    shown();
    developerPanel(o, d);
  } catch (problem) { if ($("developer")) $("developer").innerHTML = `<p class="problem">${esc(problem.message)}</p>`; }
}

// Developer mode: the five agents, the sum they make, and the backtest --------------------------------
const ALL_LINES = { buy_and_hold: ["Keeping the ten stocks", "var(--ink)"], nifty: ["Nifty 50", "var(--nifty)"], strategy: ["Fivefold", "var(--own)"] };
function growthChart(box, d, names = ALL_LINES, main = "strategy", grid = 2500000, about = "Value of 10 lakh since 2010") {
  const W = box.clientWidth, H = 280, right = 74, foot = 24, n = d.dates.length;
  const high = Math.max(...Object.keys(names).flatMap((k) => d.value[k])), X = (i) => (i / (n - 1)) * (W - right), Y = (v) => 8 + (1 - v / high) * (H - foot - 8);
  let out = "", last = -99;
  for (let v = 0; v <= high; v += grid) out += `<line x1="0" x2="${W - right}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="${W - right + 8}" y="${Y(v) + 4}">₹${v / 100000} lakh</text>`;
  d.dates.forEach((x, i) => { const year = x.slice(0, 4); if (i && d.dates[i - 1].slice(0, 4) !== year && X(i) - last > 56) { out += `<text x="${X(i)}" y="${H - 6}">${year}</text>`; last = X(i); } });
  for (const [k, [, color]] of Object.entries(names)) out += `<path d="${d.value[k].map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join("")}" fill="none" stroke="${color}" stroke-width="${k === main ? 2.5 : 1.5}"/>`;
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${about}">${out}</svg><p class="legend">${Object.values(names).reverse().map(([name, color]) => `<span><i style="background:${color}"></i>${name}</span>`).join("")}</p>`;
}

function developerPanel(o, d) {
  const a = d.agents, w = d.all, u = w.unseen, lakh = (n) => `₹${(n / 100000).toFixed(1)} lakh`, sign = (n) => `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n)}%`, votes = a.steps.filter((x) => x.add);
  const added = `${a.start}%${votes.map((x) => ` ${x.add > 0 ? "+" : "−"} ${Math.abs(x.add)}%`).join("")}`, sum = votes.length || a.halved ? `${a.halved && votes.length ? `(${added})` : added}${a.halved ? ` × ${a.half}` : ""} = ` : "";
  const result = a.action === "WAIT" ? `You own none. ${esc(a.why)} So the order is: wait.` : a.held ? `You own ${a.held}. So the order is: ${a.action.toLowerCase()}${a.order_shares ? ` ${many(a.order_shares)}` : ""}.` : `You own none. So the order is: buy ${many(a.order_shares)}.${a.order_shares < a.shares ? " That is fewer, because one trade may not lose more than 1% of your capital at the stop loss." : ""}`;
  const row = (name, x) => `<tr><td>${name}</td><td>${pct(x.total_return, 1)}</td><td>${pct(-x.max_drawdown, 1)}</td></tr>`, effects = (rows) => rows.map((x) => `<tr><td>${x.agent}</td>${w.periods.map((p) => `<td class="${tone(x[p.period])}">${pct(x[p.period], 1).replace("%", "")}</td>`).join("")}</tr>`).join("");
  $("developer").innerHTML = `<section class="lab"><h2>How this order was made: 5 agents, one vote each</h2><p class="soft">Every stock starts with ${a.start}% of the capital. Each vote adds or takes away 1%. The agents are fixed rules, not AI, so the same prices always give the same order. Decided on ${when(a.decided_on)}.</p>
    <ol class="agents">${a.steps.map((x) => `<li class="${x.add ? "on" : ""}"><h3>${x.name}</h3><p class="soft small">${esc(x.looks_at)}</p><p>${esc(x.sees)}</p><p class="says"><b>${sign(x.add)}</b> ${esc(x.says)}</p></li>`).join("")}</ol>
    <p>Then the stop loss is checked: the price is ${a.stopped ? "below" : "above"} ${rs(a.stop, 2)}, so ${a.stopped ? "only half is allowed" : "the full amount is allowed"}.${a.safety ? ` A safety limit is reached${a.stopped ? " too" : ", so only half is allowed"}.` : ""}</p>
    <p class="sum"><span>${sum}<b>${a.share}% of your capital</b></span><span>${a.share}% of ${rs(me.money)} = <b>${rs(a.rupees)}</b></span><span>${rs(a.rupees)} ÷ ${rs(a.price, 2)} = <b>${many(a.shares)}</b></span></p><p>${result}</p>
    <h2>Unseen test: ten other stocks, run once</h2><p class="soft">The rules were frozen first. Then they ran one time on ten stocks that these rules had never seen, from January 2024 to December 2026.</p>
    <div class="pair"><div class="scroller"><table><thead><tr><th></th><th>Return</th><th>Largest fall</th></tr></thead><tbody>${row("Fivefold", u.strategy)}${row("Keeping the ten stocks", u.buy_and_hold)}${row("Nifty 50", u.nifty)}</tbody></table></div>
      <div><ul class="checks">${Object.entries(u.checks).map(([name, ok]) => `<li><b class="${ok ? "up" : "down"}">${ok ? "Yes" : "No"}</b> ${esc(name[0].toUpperCase() + name.slice(1))}</li>`).join("")}</ul><p class="small soft">These four checks were written down before the test. Run on ${when(u.run_at.slice(0, 10))}, version ${esc(u.commit)}.</p></div></div>
    <h2>Backtest: ₹10 lakh since January 2010</h2><p class="soft">Your ten stocks, with all taxes and costs (${lakh(w.costs)} in total).</p>
    <dl class="sums"><div><dt>Fivefold</dt><dd>${lakh(w.final.strategy)}</dd></div><div><dt>Keeping the ten stocks</dt><dd>${lakh(w.final.buy_and_hold)}</dd></div><div><dt>Largest fall, Fivefold</dt><dd>${pct(w.largest_fall.strategy, 0)}</dd></div><div><dt>Largest fall, keeping</dt><dd>${pct(w.largest_fall.buy_and_hold, 0)}</dd></div></dl><div id="growth"></div>
    <div class="pair"><div><h3>All ten stocks</h3><div class="scroller"><table><thead><tr><th>Years</th><th>Fivefold</th><th>Keeping</th><th>Fall</th><th>Fall, keeping</th><th>Won</th></tr></thead><tbody>${w.periods.map((p) => `<tr><td>${p.period}</td><td>${pct(p.strategy.total_return, 0)}</td><td>${pct(p.buy_and_hold.total_return, 0)}</td><td>${pct(-p.strategy.max_drawdown, 0)}</td><td>${pct(-p.buy_and_hold.max_drawdown, 0)}</td><td>${Math.round(p.win_rate * 100)}%</td></tr>`).join("")}</tbody></table></div></div>
      <div><h3>Targets and limits</h3><div class="scroller"><table><thead><tr><th>Years</th><th>Months at +1.5%</th><th>Overall limit hit</th><th>Largest planned loss</th></tr></thead><tbody>${w.periods.map((p) => `<tr><td>${p.period}</td><td>${p.target_months} of ${p.months}</td><td>${p.safety === 1 ? "once" : `${p.safety} times`}</td><td>${(p.planned_loss * 100).toFixed(1)}%</td></tr>`).join("")}</tbody></table></div></div></div>
    <div class="pair"><div><h3>Did each agent help? Points of return</h3><div class="scroller"><table><thead><tr><th>Agent</th>${w.periods.map((p) => `<th>${p.period}</th>`).join("")}</tr></thead><tbody>${effects(w.added)}</tbody></table></div><p class="small soft">Measured by switching one agent off. Plus means it helped.</p></div>
      <div><h3>Did the safety rules help? Points</h3><div class="scroller"><table><thead><tr><th>Rule</th>${w.periods.map((p) => `<th>${p.period}</th>`).join("")}</tr></thead><tbody>${effects(w.limits_cost)}</tbody></table></div><p class="small soft">Plus means more return, or a smaller fall. The overall limit did not make the falls smaller. It sold after the fall and missed a part of the recovery.</p></div></div>
    <div id="factor-lab"></div>
    <h2>This stock in the backtest</h2><div class="pair"><div><h3>Only ${esc(o.name)}</h3><div class="scroller"><table><thead><tr><th>Years</th><th>Buys</th><th>Sales</th><th>Profit, Fivefold</th><th>Keeping ₹1 lakh of it</th></tr></thead><tbody>${d.stock.periods.map((p) => `<tr><td>${p.period}</td><td>${p.buys}</td><td>${p.sales}</td><td class="${tone(p.profit)}">${rs(p.profit)}</td><td class="${tone(p.keeping)}">${rs(p.keeping)}</td></tr>`).join("")}</tbody></table></div></div>
      <div><h3>Last trades in ${esc(o.name)}</h3><div class="scroller"><table><thead><tr><th>Date</th><th>Trade</th><th>Shares</th><th>Price</th></tr></thead><tbody>${d.stock.trades.slice(-6).reverse().map((t) => `<tr><td>${when(t.date)}</td><td class="${t.side === "buy" ? "up" : "down"}">${t.side === "buy" ? "Buy" : t.stopped ? "Sell half, stop loss" : "Sell some"}</td><td>${t.shares}</td><td>${rs(t.price, 2)}</td></tr>`).join("")}</tbody></table></div><p class="small soft">For a test account of ₹10 lakh. The arrows on the chart are these trades.</p></div></div>
    <p class="small soft">Checked: hiding all later prices on ${w.future_check.dates} random days changed ${w.future_check.passed ? "no earlier order" : "some orders"}. The rules were finished after studying your ten stocks since 2010, so that backtest is not proof. The unseen test used other stocks, but an older version had already run on them, and the years are the same.</p></section>`;
  growthChart($("growth"), w);
  factorLab($("factor-lab"));
}

// Factor Lab: try the rules on 2016 to 2023. The choices stay while you move between stocks, and are never saved.
let tried = { off: [], values: {} };
async function factorLab(box) {
  const asked = () => `lab?off=${tried.off.join(",")}${Object.entries(tried.values).map(([k, v]) => `&${k}=${v}`).join("")}`;
  let d, turn = 0, wait;
  try { d = await get(asked()); } catch (problem) { box.innerHTML = `<p class="problem">${esc(problem.message)}</p>`; return; }
  if (!box.isConnected) return;
  box.innerHTML = `<h2>Factor Lab: try the rules yourself</h2><p class="soft">Switch an agent or a safety rule off, or move a slider. All ten stocks are then tested again from 2016 to 2023. <b>This is only an experiment.</b> It never changes your orders. The best-looking setting here only fits the past.</p>
    <div class="trial"><form><fieldset><legend>Use these rules</legend>${d.switches.map((x) => `<label class="check"><input type="checkbox" value="${x.id}" ${tried.off.includes(x.id) ? "" : "checked"}>${esc(x.name)}</label>`).join("")}</fieldset>
      ${d.sliders.map((x) => `<label class="slide"><span>${esc(x.name)}</span><b data-shows="${x.id}"></b><input type="range" name="${x.id}" min="${x.low}" max="${x.high}" step="${x.step}" value="${tried.values[x.id] ?? x.real}"><small class="soft">Real rule: ${x.real}${x.unit}</small></label>`).join("")}
      <button type="button" class="link" data-real>Back to the real rules</button></form><div class="result" aria-live="polite"></div></div><div class="line"></div>`;
  const form = box.querySelector("form"), result = box.querySelector(".result");
  const label = () => d.sliders.forEach((x) => { form.querySelector(`[data-shows="${x.id}"]`).textContent = `${form.elements[x.id].value}${x.unit}`; form.elements.distance.disabled = tried.off.includes("stop"); });
  function draw(r) {
    const row = (name, a, b, show, better) => `<tr><td>${name}</td><td>${show(a)}</td><td><b class="${r.changed && show(a) !== show(b) && better ? (better(a, b) ? "up" : "down") : ""}">${show(b)}</b></td></tr>`, whole = (n) => `${Math.round(n * 100)}%`;
    result.innerHTML = `<p class="big">${r.changed ? `Return ${pct(r.tried.return, 1)} instead of ${pct(r.real.return, 1)}. Largest fall ${pct(-r.tried.fall, 1)} instead of ${pct(-r.real.fall, 1)}.` : `The real rules made ${pct(r.real.return, 1)}`}</p>
      <div class="scroller"><table><thead><tr><th>2016 to 2023</th><th>Real rules</th><th>Your test</th></tr></thead><tbody>${row("Return", r.real.return, r.tried.return, (n) => pct(n, 1), (a, b) => b > a)}${row("Largest fall", r.real.fall, r.tried.fall, (n) => pct(-n, 1), (a, b) => b < a)}${row("Orders", r.real.orders, r.tried.orders, (n) => n.toLocaleString("en-IN"))}${row("Money invested, average", r.real.invested, r.tried.invested, whole)}</tbody></table></div>
      <p class="small soft">All costs are included. Just keeping the ten stocks made ${pct(r.keeping.return, 1)}, with a largest fall of ${pct(-r.keeping.fall, 1)}.</p>`;
    const lines = { real: ["Real rules", "var(--own)"], ...(r.changed ? { tried: ["Your test", "var(--ink)"] } : {}) }, lakh = (n) => `₹${(n / 100000).toFixed(1)} lakh`;
    growthChart(box.querySelector(".line"), r, lines, "real", 1000000, `Value of 10 lakh from 2016 to 2023. Real rules: ${lakh(r.value.real.at(-1))}.${r.changed ? ` Your test: ${lakh(r.value.tried.at(-1))}.` : ""}`);
  }
  async function run() {
    const mine = ++turn;
    result.classList.add("busy");
    try { const r = await get(asked()); if (mine === turn && box.isConnected) draw(r); }
    catch (problem) { if (mine === turn && box.isConnected) result.innerHTML = `<p class="problem">${esc(problem.message)}</p>`; }
    if (mine === turn) result.classList.remove("busy");
  }
  form.addEventListener("submit", (e) => e.preventDefault());
  form.addEventListener("input", () => {
    tried = { off: [...form.querySelectorAll("[type=checkbox]:not(:checked)")].map((x) => x.value), values: Object.fromEntries(d.sliders.map((x) => [x.id, form.elements[x.id].value])) };
    label(); clearTimeout(wait); wait = setTimeout(run, 250);
  });
  form.querySelector("[data-real]").onclick = () => {
    tried = { off: [], values: {} };
    form.querySelectorAll("[type=checkbox]").forEach((x) => { x.checked = true; });
    d.sliders.forEach((x) => { form.elements[x.id].value = x.real; });
    label(); run();
  };
  label(); draw(d);
}
addEventListener("resize", () => shown?.());

// The safety limit and the profit target of this person
function limitsBox() {
  const sold = Math.round(Object.values(me.booked).reduce((a, b) => a + b, 0)), l = day.limits, lost = Math.max(0, -l.profit_share), full = Math.min(1, lost / l.largest_loss), done = Math.max(0, Math.min(1, l.month_profit / l.month_target_rupees));
  return `${l.stop_buying ? `<p class="problem alarm"><b>Stop buying.</b> ${esc(l.stop_buying)}</p>` : ""}<div class="limits"><div><h2>Safety limit</h2><p>${l.profit < 0 ? `You are down ${rs(-l.profit)}.` : "You are not losing money now."} At a total loss of <b>${rs(l.largest_loss_rupees)}</b> (${Math.round(l.largest_loss * 100)}% of your capital), stop buying. Each holding is then cut to half of its normal size.${sold ? ` Sold shares: ${rs(sold)}. <button type="button" class="link" data-again>Start counting again</button>` : ""}</p><div class="bar down-bar"><i style="width:${full * 100}%"></i></div></div>
    <div><h2>Target for this month</h2><p>${l.month_profit >= l.month_target_rupees ? "Reached!" : `You are at <b>${rs(l.month_profit)}</b> of ${rs(l.month_target_rupees)}`} (${(l.month_target * 100).toFixed(1)}% of your capital). A target is a goal, not a promise.</p><div class="bar up-bar"><i style="width:${done * 100}%"></i></div></div></div>`;
}

function minePage() {
  const own = day.orders.filter((o) => o.held), sum = (f) => own.reduce((t, o) => t + f(o), 0), paid = sum((o) => o.held * o.bought_at), now = sum((o) => o.held * o.price), risk = sum((o) => (o.stop ? o.held * (o.price - o.stop) : 0));
  const open = sum((o) => (o.stop ? o.held : 0)), stay = sum((o) => (o.stop ? Math.floor(o.held / 2) : 0));  // at a stop loss about half is sold
  main.className = "scroll";
  main.innerHTML = `<div class="page"><div class="top"><h1>My stocks</h1><button class="main-button" style="width:auto" data-do="add">Add shares I own</button></div>
    ${own.length || Object.keys(me.booked).length ? limitsBox() : ""}${own.length ? `<dl class="sums five"><div><dt><label for="capital">Total capital</label></dt><dd class="edit">₹<input id="capital" inputmode="numeric" autocomplete="off" value="${me.money.toLocaleString("en-IN")}"></dd></div><div><dt>Value now</dt><dd>${rs(now)}</dd></div><div><dt>Profit or loss</dt><dd class="${tone(now - paid)}">${rs(now - paid)} <span class="small">${pct(now / paid - 1)}</span></dd></div><div><dt>Loss if all fall to the stop loss</dt><dd class="down">${rs(-risk)}</dd></div><div><dt>Not invested</dt><dd>${rs(Math.max(0, me.money - paid))}</dd></div></dl>${stay ? `<p class="soft small after">If all fall to the stop loss, you then sell ${open - stay} of ${many(open)}. The other ${stay} can still lose more.</p>` : ""}
    <div class="scroller"><table class="own"><thead><tr><th>Stock</th><th>Shares</th><th>You paid</th><th>Price now</th><th>Profit or loss</th><th>Stop loss</th><th>Target</th><th>Hold till</th><th>Today</th></tr></thead><tbody>${own.map((o) => `<tr><td><a href="#/stock/${o.stock}"><b>${esc(o.name)}</b></a></td><td data-label="Shares">${o.held}</td><td data-label="You paid">${rs(o.bought_at, 2)}</td><td data-label="Price now">${rs(o.price, 2)}</td><td data-label="Profit or loss" class="${tone(o.profit)}">${rs(o.profit)}<small>${pct(o.profit_share)}</small></td><td data-label="Stop loss">${o.stop ? rs(o.stop, 2) : "Already hit"}</td><td data-label="Target">${o.target ? rs(o.target, 2) : "–"}</td><td data-label="Hold till">${o.hold_till ? when(o.hold_till) : "–"}</td><td data-label="Today"><span class="tag ${o.action}">${o.action}</span>${o.shares ? `<small>${many(o.shares)}</small>` : ""}</td></tr>`).join("")}</tbody></table></div>`
    : `<div class="empty" style="margin-top:20px"><h2>You have not added any shares yet</h2><p class="soft">Buy something from Today and press “I bought this”, or add shares you already own.</p><a class="main-button" style="text-decoration:none" href="#/">See today's orders</a></div>`}</div>`;
}

async function telegramPage() {
  const { text } = await get(`message?${mine()}`), first = day.orders.find((o) => o.action === "BUY") ?? day.orders[0];
  main.className = "scroll";
  main.innerHTML = `<div class="page split"><div class="phone" aria-label="The message of today"><header>Fivefold bot</header><div class="bubble">${esc(text)}</div><div class="bubble me">${esc(first.name)}</div><div class="bubble">${esc(text.split("\n\n").find((part) => part.includes(first.name) && !part.startsWith("⏳")) ?? first.why)}</div></div>
    <div><h1>The same orders on your phone, every evening</h1><p class="soft" style="margin-top:8px">The bot sends this message at 7:30 PM on market days. You can also write a stock name to it, such as SBI, and it answers with the order.</p>
    <h2 style="margin-top:28px">Switch it on</h2><ol class="steps" style="padding:0;list-style:none"><li>In Telegram, open <b>@BotFather</b>, write <code>/newbot</code> and choose a name. You get a secret token.</li><li>On this computer, open PowerShell in the Fivefold folder and write<br><code>.venv\\Scripts\\python run.py bot</code></li><li>Paste the token when it asks, and press Enter.</li><li>Open your new bot in Telegram and write <code>start</code>.</li></ol>
    <p class="small soft" style="margin-top:20px">Keep the token secret. The bot works while that window is open.</p></div></div>`;
}

async function howPage() {
  const d = await get("past"), lakh = (n) => `₹${(n / 100000).toFixed(1)} lakh`, u = d.unseen, tests = [...d.periods, u];
  const smaller = tests.filter((p) => p.strategy.max_drawdown < p.buy_and_hold.max_drawdown).length;
  main.className = "scroll";
  main.innerHTML = `<div class="page text"><h1>How it works</h1>
    <h2>How an order is made</h2><p>Fivefold follows ten large Indian stocks. Each one starts with 9% of your capital. Five agents then vote: Trend, Dip, Strength, Delivery and Volatility. Each vote adds or takes away 1%. Open a stock and press Developer mode to see every vote.</p>
    <h2>How you get out</h2><p>The stop loss is about four normal days of movement below the highest price since buying. It only moves up. If the price touches it, you sell half. You buy again when a week ends above it.</p>
    <p>The target is twice as far away as the stop loss. It is a suggestion for taking profit. The results below do not sell at the target.</p>
    <h2>Your safety limits</h2><p>If a stock falls to its stop loss, one trade loses at most about 1% of your capital. The half you keep can still lose more. If your total loss reaches 12% of your capital, stop buying. Each holding is then cut to half of its normal size. Shares you sold still count. The goal for a month is +1.5%.</p>
    <h2>What it did in the past</h2><div class="scroller"><table><thead><tr><th>Test</th><th>Fivefold</th><th>Largest fall</th><th>Just keeping the stocks</th><th>Largest fall</th></tr></thead><tbody>${[...d.periods.map((p) => [`Your ten stocks, ${p.period}`, p]), ["Unseen: ten other stocks, 2024-2026", u]].map(([name, p]) => `<tr><td>${name}</td><td>${pct(p.strategy.total_return, 0)}</td><td>${pct(-p.strategy.max_drawdown, 0)}</td><td>${pct(p.buy_and_hold.total_return, 0)}</td><td>${pct(-p.buy_and_hold.max_drawdown, 0)}</td></tr>`).join("")}</tbody></table></div>
    <p>₹10 lakh in 2010 became ${lakh(d.final.strategy)} with these rules, and ${lakh(d.final.buy_and_hold)} by just keeping the same ten stocks. The rules earned less. The largest fall was ${Math.round(-d.largest_fall.strategy * 100)}%, against ${Math.round(-d.largest_fall.buy_and_hold * 100)}%. All costs are included.</p>
    <p>The aim is steady profits and smaller falls. <b>The largest fall was smaller in ${smaller} of ${tests.length} tests.</b></p>
    <h2>Please know</h2><p>We finished the rules after looking at your ten stocks since 2010, and we chose these stocks today. So the future can be worse. No one can promise a profit. A price can also open below your stop loss, and then you lose more than shown.</p>
    <p>Prices are from the last market close, not live. Check the price with your broker before you order. Your capital and shares are saved only in this browser.</p></div>`;
}

// Adding and changing shares ------------------------------------------------------------------------
const today = () => new Date().toLocaleDateString("en-CA");  // like 2026-12-28
function askShares(o, kind) {
  const held = me.holdings[o?.stock], title = { bought: "I bought", sold: "I sold", edit: "What I own", add: "Shares I own" }[kind];
  const shares = kind === "edit" ? held?.shares ?? "" : kind === "add" ? "" : o.shares, paid = kind === "edit" ? held?.paid ?? "" : kind === "add" ? "" : o.price;
  ask.innerHTML = `<form><h2>${title}${o ? `: ${esc(o.name)}` : ""}</h2>${o ? "" : `<label>Stock<select name="stock">${[...day.orders].sort((a, b) => a.name.localeCompare(b.name)).map((x) => `<option value="${x.stock}">${esc(x.name)}</option>`).join("")}</select></label>`}
    <div class="two"><label>Shares<input name="shares" type="number" min="${kind === "edit" ? 0 : 1}" step="1" ${kind === "sold" ? `max="${held.shares}"` : ""} required value="${shares}"></label>${`<label>Price for one share<input name="paid" type="number" min="0.05" step="0.05" required value="${paid}"></label>`}</div>${kind === "sold" ? "" : `<label>Bought on<input name="since" type="date" required max="${today()}" value="${(kind === "edit" && held?.since) || today()}"></label>`}
    <button class="main-button ${kind === "bought" ? "buy" : kind === "sold" ? "sell" : ""}">Save</button><button type="button" class="link" data-close>Cancel</button></form>`;
  ask.showModal();
  ask.querySelector("[data-close]").onclick = () => ask.close();
  ask.querySelector("form").onsubmit = async (e) => {
    e.preventDefault();
    const code = o?.stock ?? e.target.stock.value, n = Number(e.target.shares.value), at = Number(e.target.paid?.value), old = me.holdings[code] ?? { shares: 0, paid: 0 };
    if (kind === "bought" || kind === "add") me.holdings[code] = { shares: old.shares + n, paid: Number(((old.shares * old.paid + n * at) / (old.shares + n)).toFixed(2)), since: old.shares ? old.since : e.target.since.value };
    else if (kind === "sold") {
      const month = today().slice(0, 7);
      me.booked[month] = Number(((me.booked[month] ?? 0) + n * (at - old.paid)).toFixed(2));
      me.holdings[code] = { ...old, shares: old.shares - n };
    }
    else me.holdings[code] = { shares: n, paid: at, since: e.target.since.value };
    if (me.holdings[code].shares <= 0) delete me.holdings[code];
    save(); ask.close(); await loadDay(); show();
  };
}

document.addEventListener("click", (e) => {
  const at = (name) => e.target.closest(`[data-${name}]`)?.dataset[name];
  if (at("open") && !e.target.closest("a")) location.hash = `#/stock/${at("open")}`;
  if (at("range")) { range = Number(at("range")); document.querySelectorAll("[data-range]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.range === String(range))); shown?.(); }
  if (e.target.closest("[data-dev]")) { developer = !developer; localStorage.setItem("developer", developer ? "on" : "off"); stockPage(chosen).then(() => developer && $("developer")?.scrollIntoView({ behavior: "smooth" })); }
  if (e.target.closest("[data-again]")) { me.booked = {}; save(); loadDay().then(show); }
  if (at("do")) askShares(at("do") === "add" ? null : day.orders.find((o) => o.stock === chosen), at("do"));
});
$("money").addEventListener("submit", (e) => { e.preventDefault(); $("amount").blur(); });
document.addEventListener("change", async (e) => {
  if (!["amount", "capital"].includes(e.target.id)) return;
  const amount = Number(e.target.value.replace(/\D/g, ""));
  if (amount >= 1000 && amount <= 1e9) { me.money = amount; save(); }
  await loadDay(); show();
});

async function show() {
  const [page = "", code] = location.hash.replace(/^#\/?/, "").split("/");
  document.querySelectorAll("nav a").forEach((a) => (a.getAttribute("href") === `#/${page === "stock" ? "" : page}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  shown = null; scrollTo(0, 0); main.scrollTop = 0;
  try { await ({ mine: minePage, telegram: telegramPage, how: howPage, stock: () => stockPage(code) }[page] ?? todayPage)(); }
  catch (problem) { main.innerHTML = `<p class="problem">${esc(problem.message)}</p>`; }
}
// Dark or light. The first visit follows the computer's own setting.
const theme = () => document.documentElement.dataset.theme;
function paintTheme(name) {
  document.documentElement.dataset.theme = name;
  const button = $("theme"), other = name === "dark" ? "light" : "dark";
  button.setAttribute("aria-label", `Switch to ${other} mode`); button.title = `Switch to ${other} mode`;
  button.innerHTML = name === "dark" ? '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
    : '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" fill="currentColor"/></svg>';
}
paintTheme(theme());
$("theme").addEventListener("click", () => { const name = theme() === "dark" ? "light" : "dark"; localStorage.setItem("theme", name); paintTheme(name); });

addEventListener("hashchange", show);
loadDay().then(show).catch((problem) => { main.innerHTML = `<p class="problem">${esc(problem.message)} Please start the site again.</p>`; });
