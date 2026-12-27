// Fivefold website. The server decides every order. This file only draws it, and remembers the person's money and shares in the browser.
const $ = (id) => document.getElementById(id), main = $("main"), ask = $("ask");
const esc = (text) => String(text ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const rs = (n, digits = 0) => `${n < 0 ? "−" : ""}₹${Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
const pct = (n, digits = 2) => `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n * 100).toFixed(digits)}%`;
const tone = (n) => (n > 0 ? "up" : n < 0 ? "down" : "");
const when = (day) => new Date(`${day}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const many = (n) => `${n.toLocaleString("en-IN")} share${n === 1 ? "" : "s"}`;

// What the person told us. It stays in this browser.
const me = Object.assign({ money: 100000, holdings: {} }, JSON.parse(localStorage.getItem("fivefold") ?? "{}"));
const save = () => localStorage.setItem("fivefold", JSON.stringify(me));
const mine = () => `money=${me.money}&hold=${Object.entries(me.holdings).map(([s, h]) => `${s}:${h.shares}:${h.paid}`).join(",")}`;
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
  if (o.stop && o.shares_after) rows.push(["Stop loss", `<span class="down">${rs(o.stop, 2)}</span>`, `If it falls to this price, sell ${o.sell_at_stop} of your ${many(o.shares_after)}.`], ["Target", `<span class="up">${rs(o.target, 2)}</span>`, "A good price to take your profit."]);
  if (o.buy_above) rows.push(["Buy only above", rs(o.buy_above, 2), "Wait until a week ends above this price."]);
  return `<div class="act ${o.action}"><span class="for">${esc(o.name)}</span>${big}<small>${small}</small></div><p>${esc(o.why)}</p>
    ${o.could_lose !== undefined ? `<div class="outcomes"><div class="lose">You could lose<b>${rs(o.could_lose)}</b></div><div class="make">You could make<b>${rs(o.could_make)}</b></div></div>` : ""}
    <dl class="rows">${rows.map(([name, value, note]) => `<div><dt>${name}</dt><dd>${value}</dd>${note ? `<p>${note}</p>` : ""}</div>`).join("")}</dl>
    ${o.past?.tries ? `<p class="small soft">With the same distances, the target came before the stop loss in ${Math.round(o.past.target_first * 100)} of 100 past tries.</p>` : ""}
    ${o.action === "BUY" ? `<button class="main-button buy" data-do="bought">I bought this</button>` : ""}${o.action === "SELL" ? `<button class="main-button sell" data-do="sold">I sold this</button>` : ""}
    ${o.held ? `<button class="link" data-do="edit">Change what I own</button>` : o.action !== "BUY" ? `<button class="link" data-do="edit">I already own this</button>` : ""}`;
}

// The candle chart ----------------------------------------------------------------------------------
function drawChart(box, s, o) {
  const W = box.clientWidth, H = box.clientHeight, axis = 66, foot = 24, from = Math.max(0, s.days.length - range), n = s.days.length - from;
  const lines = o.stop ? [["Target", o.target, "#08845c"], ["Stop", o.stop, "#d32f3c"]] : o.buy_above ? [["Buy above", o.buy_above, "#8a5a00"]] : [];
  const room = o.stop ? Math.min(150, W * 0.2) : 24, inside = W - axis - room, step = inside / n;
  const seen = [...s.high.slice(from), ...s.low.slice(from), ...lines.map((l) => l[1])], span = Math.max(...seen) - Math.min(...seen), low = Math.min(...seen) - span * 0.06, high = Math.max(...seen) + span * 0.06;
  const bars = H * 0.13, X = (i) => (i - from + 0.5) * step, Y = (v) => 8 + (1 - (v - low) / (high - low)) * (H - foot - bars - 8), most = Math.max(...s.volume.slice(from));
  const unit = 10 ** Math.floor(Math.log10((high - low) / 5)), gap = [1, 2, 5, 10].map((k) => k * unit).find((k) => (high - low) / k <= 7);
  let svg = "", labels = "";
  for (let v = Math.ceil(low / gap) * gap; v < high; v += gap) {
    svg += `<line x1="0" x2="${W - axis}" y1="${Y(v)}" y2="${Y(v)}" stroke="#eef0f3"/>`;
    if (![...lines.map((l) => l[1]), o.price].some((p) => Math.abs(Y(p) - Y(v)) < 16)) labels += `<text x="${W - axis + 8}" y="${Y(v) + 4}">${v.toLocaleString("en-IN")}</text>`;
  }
  if (o.stop) {
    const x = inside + 4, w = room - 8;  // green is what you could make, red is what you could lose
    svg += `<rect x="${x}" width="${w}" y="${Y(o.target)}" height="${Y(o.price) - Y(o.target)}" fill="#08845c" opacity=".16"/><rect x="${x}" width="${w}" y="${Y(o.price)}" height="${Y(o.stop) - Y(o.price)}" fill="#d32f3c" opacity=".16"/>`;
  }
  let month = "", lastLabel = -80;
  for (let i = from; i < s.days.length; i++) {
    const x = X(i), up = s.close[i] >= s.open[i], color = up ? "#08845c" : "#d32f3c", top = Y(Math.max(s.open[i], s.close[i])), tall = Math.max(1, Math.abs(Y(s.open[i]) - Y(s.close[i]))), wide = Math.max(1, step * 0.68);
    svg += `<path d="M${x.toFixed(1)} ${Y(s.high[i]).toFixed(1)}V${Y(s.low[i]).toFixed(1)}" stroke="${color}"/><rect x="${(x - wide / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${wide.toFixed(1)}" height="${tall.toFixed(1)}" fill="${color}"/>`;
    const v = (s.volume[i] / most) * bars * 0.9;
    svg += `<rect x="${(x - wide / 2).toFixed(1)}" y="${(H - foot - v).toFixed(1)}" width="${wide.toFixed(1)}" height="${v.toFixed(1)}" fill="${color}" opacity=".28"/>`;
    const label = new Date(`${s.days[i]}T00:00:00`).toLocaleDateString("en-GB", { month: "short", year: "2-digit" });
    if (label !== month && x - lastLabel > 72 && x < inside - 30) { labels += `<text x="${x}" y="${H - 6}">${label}</text>`; lastLabel = x; }
    month = label;
  }
  const own = o.held && o.bought_at > low && o.bought_at < high ? [["You paid", o.bought_at, "#2f4b8f"]] : [];
  for (const [name, value, color] of [...lines, ...own]) labels += `<line x1="0" x2="${W - axis}" y1="${Y(value)}" y2="${Y(value)}" stroke="${color}" stroke-width="1.5" stroke-dasharray="6 4"/><text x="6" y="${Y(value) - 6}" style="fill:${color};font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:4px">${name}</text>${price(value, color)}`;
  function price(value, color) { return `<rect x="${W - axis}" y="${Y(value) - 10}" width="${axis}" height="20" rx="3" fill="${color}"/><text x="${W - axis + 6}" y="${Y(value) + 4}" style="fill:#fff;font-weight:700">${value.toLocaleString("en-IN", { maximumFractionDigits: value < 10000 ? 1 : 0 })}</text>`; }
  box.innerHTML = `<svg role="img" aria-label="Daily prices of ${esc(s.name)}">${svg}${labels}<line x1="0" x2="${W - axis}" y1="${Y(o.price)}" y2="${Y(o.price)}" stroke="#131722" stroke-dasharray="2 3"/>${price(o.price, "#131722")}<line id="cross" y1="0" y2="${H - foot}" stroke="#5d6575" stroke-dasharray="3 3" visibility="hidden"/></svg>`;
  const cross = box.querySelector("#cross"), out = $("reading");
  box.onpointermove = (e) => {
    const i = Math.min(s.days.length - 1, Math.max(from, Math.floor((e.clientX - box.getBoundingClientRect().left) / step) + from));
    cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
    out.textContent = `${when(s.days[i])}   Open ${s.open[i]}  High ${s.high[i]}  Low ${s.low[i]}  Close ${s.close[i]}`;
  };
  box.onpointerleave = () => { cross.setAttribute("visibility", "hidden"); out.textContent = ""; };
}

// Pages ---------------------------------------------------------------------------------------------
let shown;
async function deskPage(code) {
  const count = (a) => day.orders.filter((o) => o.action === a).length, say = [["BUY", "to buy"], ["SELL", "to sell"], ["HOLD", "to hold"], ["WAIT", "to wait for"]].filter(([a]) => count(a)).map(([a, t]) => `${count(a)} ${t}`);
  chosen = day.orders.some((o) => o.stock === code) ? code : chosen ?? day.orders[0].stock;
  const o = day.orders.find((x) => x.stock === chosen);
  main.className = "full";
  main.innerHTML = `<div class="desk"><section class="list" aria-label="Orders"><h1>${say.join(", ")}</h1>${day.orders.map((x) => `<button data-stock="${x.stock}" aria-pressed="${x.stock === chosen}">
      <span class="n">${esc(x.name)}</span><span class="p">${x.price.toLocaleString("en-IN", { minimumFractionDigits: 2 })}</span>
      <span><span class="tag ${x.action}">${x.action}</span> <span class="small soft">${x.shares ? many(x.shares) : x.held ? `you own ${x.held}` : ""}</span></span><span class="c ${tone(x.day_change)}">${pct(x.day_change)}</span></button>`).join("")}</section>
    <section class="middle"><div class="quote"><h1>${esc(o.name)}</h1><span class="soft small">NSE: ${o.stock}</span><span class="price">${rs(o.price, 2)}</span><span class="${tone(o.day_change)}">${pct(o.day_change)} on the day</span></div>
      <div class="tools">${[[22, "1M"], [63, "3M"], [125, "6M"], [250, "1Y"]].map(([n, t]) => `<button data-range="${n}" aria-pressed="${n === range}">${t}</button>`).join("")}<output id="reading"></output></div><div class="chart" id="chart"></div><div id="more"></div></section>
    <aside class="ticket" aria-label="Your order">${ticket(o)}</aside></div>`;
  const s = await get(`stock?symbol=${chosen}`);
  if (s.stock !== chosen || !$("chart")) return;
  shown = () => $("chart") && drawChart($("chart"), s, o);
  shown();
  if (s.news.length) $("more").innerHTML = `<ul class="news">${s.news.slice(0, 3).map((x) => `<li><a href="${esc(/^https?:/.test(x.link) ? x.link : "#")}" target="_blank" rel="noopener">${esc(x.title)}</a> <span class="soft small">${esc(x.publisher)}</span></li>`).join("")}</ul>`;
  shown();
}
addEventListener("resize", () => shown?.());

function minePage() {
  const own = day.orders.filter((o) => o.held), sum = (f) => own.reduce((t, o) => t + f(o), 0), paid = sum((o) => o.held * o.bought_at), now = sum((o) => o.held * o.price), risk = sum((o) => (o.stop ? o.held * (o.price - o.stop) : 0));
  main.className = "scroll";
  main.innerHTML = `<div class="page"><div class="top"><h1>My stocks</h1><button class="main-button" style="width:auto" data-do="add">Add shares I own</button></div>
    ${own.length ? `<dl class="sums"><div><dt>Value now</dt><dd>${rs(now)}</dd></div><div><dt>Profit or loss</dt><dd class="${tone(now - paid)}">${rs(now - paid)} <span class="small">${pct(now / paid - 1)}</span></dd></div><div><dt>Lost if all stop losses hit</dt><dd class="down">${rs(-risk)}</dd></div><div><dt>Money not invested</dt><dd>${rs(Math.max(0, me.money - paid))}</dd></div></dl>
    <div class="scroller"><table class="own"><thead><tr><th>Stock</th><th>Shares</th><th>You paid</th><th>Price now</th><th>Profit or loss</th><th>Stop loss</th><th>Target</th><th>Today</th></tr></thead><tbody>${own.map((o) => `<tr><td><a href="#/stock/${o.stock}"><b>${esc(o.name)}</b></a></td><td data-label="Shares">${o.held}</td><td data-label="You paid">${rs(o.bought_at, 2)}</td><td data-label="Price now">${rs(o.price, 2)}</td><td data-label="Profit or loss" class="${tone(o.profit)}">${rs(o.profit)}<small>${pct(o.profit_share)}</small></td><td data-label="Stop loss">${o.stop ? rs(o.stop, 2) : "Already hit"}</td><td data-label="Target">${o.target ? rs(o.target, 2) : "–"}</td><td data-label="Today"><span class="tag ${o.action}">${o.action}</span>${o.shares ? `<small>${many(o.shares)}</small>` : ""}</td></tr>`).join("")}</tbody></table></div>`
    : `<div class="empty" style="margin-top:20px"><h2>You have not added any shares yet</h2><p class="soft">Buy something from Today and press “I bought this”, or add shares you already own.</p><a class="main-button" style="text-decoration:none" href="#/">See today's orders</a></div>`}</div>`;
}

async function telegramPage() {
  const { text } = await get(`message?${mine()}`), first = day.orders.find((o) => o.action === "BUY") ?? day.orders[0];
  main.className = "scroll";
  main.innerHTML = `<div class="page split"><div class="phone" aria-label="The message of today"><header>Fivefold bot</header><div class="bubble">${esc(text)}</div><div class="bubble me">${esc(first.name)}</div><div class="bubble">${esc(text.split("\n\n").find((part) => part.includes(first.name) && !part.startsWith("⏳")) ?? first.why)}</div></div>
    <div><h1>The same orders on your phone, every evening</h1><p class="soft" style="margin-top:8px">The bot sends this message at 7:30 PM on market days. You can also write a stock name to it, such as SBI, and it answers with the order.</p>
    <h2 style="margin-top:28px">Switch it on</h2><ol class="steps" style="padding:0;list-style:none"><li>In Telegram, open <b>@BotFather</b>, write <code>/newbot</code> and choose a name. You get a secret token.</li><li>On this computer, open PowerShell in the Fivefold folder and write<br><code>$env:TELEGRAM_BOT_TOKEN = "your token"</code></li><li>Then write<br><code>.venv\\Scripts\\python run.py bot</code></li><li>Open your new bot in Telegram and write <code>start</code>.</li></ol>
    <p class="small soft" style="margin-top:20px">Keep the token secret. The bot works while that window is open.</p></div></div>`;
}

async function howPage() {
  const d = await get("past"), lakh = (n) => `₹${(n / 100000).toFixed(1)} lakh`;
  main.className = "scroll";
  main.innerHTML = `<div class="page text"><h1>How it works</h1>
    <h2>The rules</h2><p>Fivefold follows ten large Indian stocks. Your money is split between them, about 9% in each. You get a buy order when a stock is above its stop loss and you own too little of it.</p>
    <p>The stop loss is about four normal days of movement below the highest price since buying. It only moves up. If the price touches it, you sell half. You buy again when a week ends above it.</p>
    <p>The target is twice as far away as the stop loss. It is a suggestion for taking profit. The results below do not sell at the target.</p>
    <h2>What it did in the past</h2><div class="scroller"><table><thead><tr><th>Years</th><th>Fivefold</th><th>Largest fall</th><th>Just keeping the ten stocks</th><th>Largest fall</th></tr></thead><tbody>${d.periods.map((p) => `<tr><td>${p.period}</td><td>${pct(p.strategy.total_return, 0)}</td><td>${pct(-p.strategy.max_drawdown, 0)}</td><td>${pct(p.buy_and_hold.total_return, 0)}</td><td>${pct(-p.buy_and_hold.max_drawdown, 0)}</td></tr>`).join("")}</tbody></table></div>
    <p>₹10 lakh in 2010 became ${lakh(d.value.V4)} with these rules, and ${lakh(d.value["Same ten stocks, held"])} by just keeping the same ten stocks. The rules fell less, but also earned less. All costs are included.</p>
    <h2>Please know</h2><p>We finished the rules after looking at these same years, and we chose the ten stocks today. So the future can be worse. No one can promise a profit. A price can also open below your stop loss, and then you lose more than shown.</p>
    <p>Prices are from the last market close, not live. Check the price with your broker before you order. Your money and shares are saved only in this browser.</p></div>`;
}

// Adding and changing shares ------------------------------------------------------------------------
function askShares(o, kind) {
  const held = me.holdings[o?.stock], title = { bought: "I bought", sold: "I sold", edit: "What I own", add: "Shares I own" }[kind];
  const shares = kind === "edit" ? held?.shares ?? "" : kind === "add" ? "" : o.shares, paid = kind === "edit" ? held?.paid ?? "" : kind === "add" ? "" : o.price;
  ask.innerHTML = `<form><h2>${title}${o ? `: ${esc(o.name)}` : ""}</h2>${o ? "" : `<label>Stock<select name="stock">${[...day.orders].sort((a, b) => a.name.localeCompare(b.name)).map((x) => `<option value="${x.stock}">${esc(x.name)}</option>`).join("")}</select></label>`}
    <div class="two"><label>Shares<input name="shares" type="number" min="${kind === "edit" ? 0 : 1}" step="1" required value="${shares}"></label>${kind === "sold" ? "" : `<label>Price for one share<input name="paid" type="number" min="0.05" step="0.05" required value="${paid}"></label>`}</div>
    <button class="main-button ${kind === "bought" ? "buy" : kind === "sold" ? "sell" : ""}">Save</button><button type="button" class="link" data-close>Cancel</button></form>`;
  ask.showModal();
  ask.querySelector("[data-close]").onclick = () => ask.close();
  ask.querySelector("form").onsubmit = async (e) => {
    e.preventDefault();
    const code = o?.stock ?? e.target.stock.value, n = Number(e.target.shares.value), at = Number(e.target.paid?.value), old = me.holdings[code] ?? { shares: 0, paid: 0 };
    if (kind === "bought" || kind === "add") me.holdings[code] = { shares: old.shares + n, paid: Number(((old.shares * old.paid + n * at) / (old.shares + n)).toFixed(2)) };
    else if (kind === "sold") me.holdings[code] = { ...old, shares: old.shares - n };
    else me.holdings[code] = { shares: n, paid: at };
    if (me.holdings[code].shares <= 0) delete me.holdings[code];
    save(); ask.close(); await loadDay(); show();
  };
}

document.addEventListener("click", (e) => {
  const at = (name) => e.target.closest(`[data-${name}]`)?.dataset[name];
  if (at("stock")) { chosen = at("stock"); deskPage(chosen); if (innerWidth <= 860) scrollTo(0, 0); }
  if (at("range")) { range = Number(at("range")); document.querySelectorAll("[data-range]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.range === String(range))); shown?.(); }
  if (at("do")) askShares(at("do") === "add" ? null : day.orders.find((o) => o.stock === chosen), at("do"));
});
$("money").addEventListener("submit", (e) => { e.preventDefault(); $("amount").blur(); });
$("amount").addEventListener("change", async () => {
  const amount = Number($("amount").value.replace(/\D/g, ""));
  if (amount >= 1000 && amount <= 1e9) { me.money = amount; save(); }
  await loadDay(); show();
});

async function show() {
  const [page = "", code] = location.hash.replace(/^#\/?/, "").split("/");
  document.querySelectorAll("nav a").forEach((a) => (a.getAttribute("href") === `#/${page === "stock" ? "" : page}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  shown = null;
  try { await ({ mine: minePage, telegram: telegramPage, how: howPage }[page] ?? (() => deskPage(code)))(); }
  catch (problem) { main.innerHTML = `<p class="problem">${esc(problem.message)}</p>`; }
}
addEventListener("hashchange", show);
loadDay().then(show).catch((problem) => { main.innerHTML = `<p class="problem">${esc(problem.message)} Please start the site again.</p>`; });
