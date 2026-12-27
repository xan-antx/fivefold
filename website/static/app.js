// Fivefold website. Plain JavaScript: each page asks the server for numbers and draws them. Nothing is typed in here.
const main = document.getElementById("main");
const POSITION = { ADD: "Increase", KEEP: "Maintain", REDUCE: "Reduce" };
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Words and numbers -------------------------------------------------------------------------------
const esc = (text) => String(text ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const rupees = (n, digits = 0) => `₹${Number(n).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
const price = (n) => rupees(n, 2);
const pct = (n, digits = 1) => {
  if (n === null || n === undefined) return "not available";
  const size = Math.abs(n * 100).toFixed(digits);
  return `${Number(size) === 0 ? "" : n > 0 ? "+" : "−"}${size}%`;
};
const share = (n, digits = 0) => `${(n * 100).toFixed(digits)}%`;
const points = (n) => `${n > 0 ? "+" : "−"}${Math.abs(n * 100).toFixed(1)} points`;
const lakh = (n) => `₹${(n / 100000).toLocaleString("en-IN", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} lakh`;
const date = (text, long = true) => new Date(`${text}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: long ? "long" : "short", year: "numeric" });
const words = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];

async function get(path) {
  const reply = await fetch(`/api/${path}`), body = await reply.json();
  if (!reply.ok) throw new Error(body.error);
  return body;
}

// The engraving -----------------------------------------------------------------------------------
// Each seal is drawn from the company's own price changes over the past year, in 13 four-week steps, so no two are alike.
function seal(closes, size, rings) {
  const points = closes.filter((_, i) => i % 4 === 0), moves = points.slice(1).map((c, i) => c / points[i] - 1), largest = Math.max(...moves.map(Math.abs)) || 1;
  const at = (turn) => {  // the price changes around a circle, joined smoothly
    const place = (((turn % 1) + 1) % 1) * moves.length, i = Math.floor(place), t = (1 - Math.cos((place - i) * Math.PI)) / 2;
    return (moves[i] * (1 - t) + moves[(i + 1) % moves.length] * t) / largest;
  };
  const middle = size / 2, count = 720;
  let path = "";
  for (let ring = 0; ring < rings; ring++) {
    const phase = ring / rings;
    for (let n = 0; n <= count; n++) {
      const turn = n / count, angle = 2 * Math.PI * turn - Math.PI / 2;
      const radius = middle * (0.66 + 0.2 * at(turn) * Math.cos(2 * Math.PI * phase) + 0.13 * Math.cos(2 * Math.PI * (18 * turn + phase)));
      path += `${n ? "L" : "M"}${(middle + radius * Math.cos(angle)).toFixed(1)} ${(middle + radius * Math.sin(angle)).toFixed(1)}`;
    }
  }
  return `<svg class="seal" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true"><path d="${path}Z" fill="none" stroke="currentColor" stroke-width="${size > 100 ? 0.6 : 0.5}"/></svg>`;
}

const ink = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();  // a colour of the chosen theme, for canvas

// A plait of fine lines, as on a share certificate. `unit` is the length of one repeat, so that ends always meet.
function plait(ctx, length, height, lines) {
  const repeats = Math.max(1, Math.round(length / 88)), unit = length / repeats;
  for (let line = 0; line < lines; line++) {
    const phase = (line / lines) * 2 * Math.PI;
    ctx.beginPath();
    for (let x = 0; x <= length; x += 1) {
      const turn = (2 * Math.PI * x) / unit, reach = height / 2 - 1.5;
      const y = height / 2 + reach * (0.62 * Math.sin(turn + phase) + 0.38 * Math.sin(3 * turn - phase));
      x ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.stroke();
  }
}

function paintBand() {
  const canvas = document.createElement("canvas"), scale = 3, length = 88;
  canvas.width = length * scale; canvas.height = 22 * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale); ctx.strokeStyle = ink("--green"); ctx.lineWidth = 0.55;
  plait(ctx, length, 22, 10);
  document.querySelector(".band").style.backgroundImage = `url(${canvas.toDataURL()})`;
}

function paintFrame() {
  const canvas = document.querySelector("canvas.frame");
  if (!canvas) return;
  const { width, height } = canvas.getBoundingClientRect(), edge = parseFloat(getComputedStyle(canvas.parentElement).borderTopWidth), ctx = canvas.getContext("2d");
  canvas.width = width * 2; canvas.height = height * 2;
  ctx.scale(2, 2); ctx.strokeStyle = ink("--green"); ctx.lineWidth = 0.65;
  const sides = [[0, 0, 0, width], [width, 0, 90, height], [width, height, 180, width], [0, height, 270, height]];
  for (const [x, y, turn, length] of sides) {
    ctx.save(); ctx.translate(x, y); ctx.rotate((turn * Math.PI) / 180); ctx.translate(edge, 0);
    plait(ctx, length - 2 * edge, edge, 10);
    ctx.restore();
  }
  ctx.lineWidth = 1;
  for (const [x, y] of [[0, 0], [width - edge, 0], [0, height - edge], [width - edge, height - edge]]) {
    for (let r = 2; r < edge / 2; r += 2.2) { ctx.beginPath(); ctx.arc(x + edge / 2, y + edge / 2, r, 0, 7); ctx.stroke(); }
  }
}
addEventListener("resize", paintFrame);

// Charts ------------------------------------------------------------------------------------------
const steps = (low, high, count) => {
  const raw = (high - low) / count, unit = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 5, 10].map((n) => n * unit).find((n) => n >= raw);
  return Array.from({ length: 12 }, (_, i) => Math.ceil(low / step) * step + i * step).filter((n) => n <= high);
};

// lines: [{values, color, width, dash, name}]. `total` leaves empty room on the right for an outcome.
function lineChart({ dates, lines, level, marks = [], total = dates.length, format = rupees, height = 380, base, about }) {
  const narrow = innerWidth < 860, W = narrow ? Math.max(340, innerWidth - 48) : 1100, left = 4, right = narrow ? 74 : 92, top = 22, bottom = 30, inside = W - left - right;
  const all = lines.flatMap((l) => l.values).concat(level ? [level] : []).filter((v) => v !== null);
  const room = (Math.max(...all) - Math.min(...all)) * 0.06, low = base ?? Math.min(...all) - room, high = Math.max(...all) + room;
  const X = (i) => left + (i / (total - 1)) * inside, Y = (v) => top + (1 - (v - low) / (high - low)) * (height - top - bottom);
  const grid = steps(low, high, 5).map((v) => `<line x1="${left}" x2="${W - right}" y1="${Y(v)}" y2="${Y(v)}" style="stroke:var(--tint-deep)"/><text x="${W - right + 10}" y="${Y(v) + 4}">${esc(format(v))}</text>`).join("");
  let previous = -99;
  const labels = dates.map((d, i) => {
    const month = d.slice(0, 7);
    if ((i && dates[i - 1].slice(0, 7) === month) || X(i) - previous < 95 || X(i) > W - right - 20) return "";
    previous = X(i);
    return `<text x="${X(i)}" y="${height - 6}">${new Date(`${d}T00:00:00`).toLocaleDateString("en-GB", { month: "short", year: "numeric" })}</text>`;
  }).join("");
  const draw = lines.map((l) => {
    let pen = false;
    const path = l.values.map((v, i) => { if (v === null) { pen = false; return ""; } const p = `${pen ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true; return p; }).join("");
    return `<path class="${l.className ?? ""}" d="${path}" fill="none" style="stroke:${l.color}" stroke-width="${l.width ?? 2}" stroke-linejoin="round" ${l.dash ? `stroke-dasharray="${l.dash}"` : ""}/>`;
  }).join("");
  // The label goes where the price is furthest from the risk level, so that they do not cross.
  const closes = lines.at(-1).values.some((v) => v === null) ? lines.at(-2).values : lines.at(-1).values, span = Math.ceil((175 / inside) * total);
  let spot = 0, best = -1;
  for (let i = 0; level && i + span < closes.length; i += 3) {
    const near = Math.min(...closes.slice(i, i + span).filter((v) => v !== null).map((v) => Math.abs(v - level)));
    if (near > best && near < Infinity) { best = near; spot = i; }
  }
  const risk = level ? `<line x1="${left}" x2="${W - right}" y1="${Y(level)}" y2="${Y(level)}" style="stroke:var(--ox)" stroke-width="1.5" stroke-dasharray="7 5"/>` : "";
  const riskLabel = level && !narrow ? `<text class="label-risk" x="${X(spot)}" y="${Y(level) - 7}">Risk level ${esc(price(level))}</text>` : "";  // above the lines, so it stays readable
  const dots = marks.map((m) => `<g class="mark"><circle cx="${X(m.index)}" cy="${Y(m.value)}" r="6" style="fill:var(${m.sell ? "--ox" : "--paper"});stroke:var(${m.sell ? "--ox" : "--green"})" stroke-width="2.5"/><title>${esc(m.title)}</title></g>`).join("");
  return { svg: `<svg viewBox="0 0 ${W} ${height}" role="img" aria-label="${esc(about)}">${grid}${labels}${risk}${draw}${riskLabel}${dots}<line class="cross" y1="${top}" y2="${height - bottom}" style="stroke:var(--soft)" hidden/></svg>`, X, W, left, inside, top, bottom, height, total };
}

function readOnHover(holder, chart, describe) {
  const svg = holder.querySelector("svg"), cross = svg.querySelector(".cross"), out = holder.querySelector(".reading");
  svg.onpointermove = (event) => {
    const box = svg.getBoundingClientRect(), i = Math.round((((event.clientX - box.left) / box.width) * chart.W - chart.left) / chart.inside * (chart.total - 1)), text = describe(i);
    if (!text) return;
    cross.removeAttribute("hidden"); cross.setAttribute("x1", chart.X(i)); cross.setAttribute("x2", chart.X(i)); out.textContent = text;
  };
  svg.onpointerleave = () => { cross.setAttribute("hidden", ""); out.textContent = describe(null); };
  out.textContent = describe(null);
}

const key = (items) => `<p class="key">${items.map(([color, name, dash]) => `<span><i style="border-color:${color};${dash ? "border-top-style:dashed" : ""}"></i>${name}</span>`).join("")}</p>`;

// One dot for every comparable week, stacked by the return of the month that followed.
function dotChart(record) {
  const dots = record.dots, narrow = innerWidth < 860, W = narrow ? Math.max(340, innerWidth - 48) : 1100, size = 0.02, top = 34, unit = narrow ? 8 : dots.length > 120 ? 11 : 14, r = unit / 2 - (narrow ? 0.8 : 1.2);
  const bins = {}, low = Math.min(-0.1, ...dots.map((d) => d[1])), high = Math.max(0.1, ...dots.map((d) => d[1]));
  const from = Math.floor(low / size), to = Math.ceil(high / size) + 1, X = (v) => 14 + ((v / size - from) / (to - from)) * (W - 28);
  for (const dot of dots) (bins[Math.floor(dot[1] / size)] ??= []).push(dot);
  const tallest = Math.max(...Object.values(bins).map((b) => b.length)), H = top + tallest * unit + 34, ground = H - 30;
  const circles = Object.entries(bins).flatMap(([bin, list]) => list.map((dot, n) => `<circle cx="${X((Number(bin) + 0.5) * size).toFixed(1)}" cy="${ground - (n + 0.5) * unit}" r="${r}" style="fill:var(${dot[1] < 0 ? "--ox" : "--green"})"><title>Week of ${date(dot[0])}: ${pct(dot[1])} in the following month</title></circle>`)).join("");
  const month = record.periods["one month"], line = (value, text, y, anchor) => `<line x1="${X(value)}" x2="${X(value)}" y1="${y + 6}" y2="${ground}" style="stroke:var(--ink)" stroke-width="1.5"/><text x="${X(value) + (anchor === "end" ? -6 : 6)}" y="${y + 4}" text-anchor="${anchor}" style="fill:var(--ink)">${text}</text>`;
  const lower = month.average <= month.ordinary_week_average;
  const axis = (narrow ? [-0.2, 0, 0.2] : [-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3]).filter((v) => v / size >= from && v / size <= to).map((v) => `<text x="${X(v)}" y="${H - 8}" text-anchor="middle">${v ? pct(v, 0) : "0%"}</text>`).join("");
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Return in the month after each of ${dots.length} comparable weeks"><line x1="14" x2="${W - 14}" y1="${ground}" y2="${ground}" style="stroke:var(--line)"/>${circles}${line(month.average, `Comparable weeks ${pct(month.average)}`, 8, lower ? "end" : "start")}${line(month.ordinary_week_average, `All weeks ${pct(month.ordinary_week_average)}`, 8, lower ? "start" : "end")}${axis}</svg></div>`;
}

// Sentences built from numbers --------------------------------------------------------------------
const EVIDENCE = { "too few cases": "Too few comparable weeks to draw a conclusion.", "no clear edge": "The difference is not statistically significant.",
  weak: "The difference is small and may be due to chance.", noticeable: "The difference is larger than chance usually explains. It may not repeat." };

const situation = (text) => text.replace("uptrend", "a rising trend").replace("downtrend", "a falling trend").replace("mixed trend", "no clear trend").replace("above its", "a price above its")
  .replace("below its", "a price below its").replace("low fear", "low market volatility").replace("ordinary fear", "normal market volatility").replace("high fear", "high market volatility").replace(/, (?=[^,]*$)/, " and ");

function statement(d) {
  const p = d.page["3_plan"], position = POSITION[p.action], now = share(p.place_now, 1), wanted = share(p.place_wanted, 1);
  if (position === "Maintain") return `Maintain the holding at about ${now} of the portfolio.`;
  return `${position} the holding from ${now} to ${wanted} of the portfolio${position === "Increase" ? ", in steps of no more than 2% a week" : ""}.`;
}

function riskSentence(d) {
  const p = d.page["3_plan"], close = d.page["2_levels"].close;
  return p.level_broken ? `The price has already fallen through its risk level of ${price(p.what_proves_it_wrong)}, so half of the usual holding is kept. A weekly close above that level restores the full holding.`
    : `If the price touches ${price(p.what_proves_it_wrong)}, which is ${share(1 - p.what_proves_it_wrong / close, 1)} below the last close, half of the holding is sold. If the market opens below that level, the sale is made at the opening price.`;
}

function basis(d) {
  const p = d.page["3_plan"], text = p.reasons.join(" "), v = d.volatility, rows = ["Each of the ten companies has a standard weight of 9%. The remaining 10% is held in reserve."];
  rows.push(v.high ? `India VIX is ${v.level}, among the highest fifth of the past year. The weight of every company rises by 1 point, because prices recovered well from such periods in the past.`
    : `India VIX is ${v.level}, higher than on ${share(v.rank)} of days in the past year. This does not change the weight.`);
  if (text.includes("dip inside")) rows.push("The price is below its 50-day average inside a longer rising trend. The weight rises by 2 points.");
  if (text.includes("+2 points")) rows.push("An unusually high share of traded shares was taken into delivery while the price rose. The weight rises by 2 points.");
  if (text.includes("-2 points")) rows.push("An unusually high share of traded shares was delivered while the price fell. The weight falls by 2 points.");
  if (p.level_broken) rows.push("The risk level has been reached, so the resulting weight is halved.");
  return rows;
}

function certificate(d, title = d.name) {
  const p = d.page["3_plan"], l = d.page["2_levels"];
  return `<div class="certificate"><canvas class="frame" aria-hidden="true"></canvas><div class="body"><div>
    <h1>${esc(title)}</h1><p class="soft">${esc(d.sector)}. NSE: ${esc(d.symbol)}. Close of ${date(l.date)}.</p>
    <p class="statement">${statement(d)}</p>
    <dl class="facts"><div><dt>Position</dt><dd>${POSITION[p.action]}</dd></div><div><dt>Last close</dt><dd class="num">${price(l.close)}</dd></div>
      <div><dt>Risk level</dt><dd class="num risk">${price(p.what_proves_it_wrong)}</dd></div><div><dt>Usual daily movement</dt><dd class="num">${share(l.usual_daily_move, 1)}</dd></div></dl>
  </div>${seal(d.seal, 270, 22)}</div></div>`;
}

const priceLines = (c) => [{ values: c.average_200, color: "var(--average-200)", width: 2 }, { values: c.average_50, color: "var(--average-50)", width: 1.5, dash: "3 4" }, { values: c.close, color: "var(--ink)", width: 2.25 }];
const priceKey = key([["var(--ink)", "Closing price"], ["var(--average-50)", "50-day average", true], ["var(--average-200)", "200-day average"], ["var(--ox)", "Risk level", true]]);

// The same facts as the picture, for people who listen to the page.
const priceStory = (name, dates, close, level) => { const known = close.filter((v) => v !== null);
  return `Closing price of ${name} from ${date(dates[0])} to ${date(dates.at(-1))}. Lowest ${price(Math.min(...known))}, highest ${price(Math.max(...known))}, last ${price(known.at(-1))}. Risk level ${price(level)}.`; };
const valueStory = (title, dates, names, from, format) => `${title}, from ${date(dates[0])} to ${date(dates.at(-1))}. On the last day: ${Object.keys(names).map((k) => `${names[k]} ${format(from[k].at(-1))}`).join(", ")}.`;

function precedent(record, name) {
  const m = record.periods["one month"], q = record.periods["three months"];
  const row = (title, r) => `<tr><td>${title}</td><td class="num">${r.similar_weeks}</td><td class="num">${share(r.rose)}</td><td class="num">${pct(r.average)}</td><td class="num">${pct(r.worst)}</td><td class="num">${pct(r.best)}</td><td class="num">${pct(r.ordinary_week_average)}</td></tr>`;
  return `<p class="lead">Since 2010, ${esc(name)} has been in a comparable position in ${m.similar_weeks} weeks: ${esc(situation(record.looks_like))}. Each mark below is one of those weeks, placed by its return in the following month.</p>
    ${m.similar_weeks ? dotChart(record) : ""}
    <p class="finding"><strong>${EVIDENCE[m.confidence]}</strong> The price rose in ${share(m.rose)} of comparable months, against ${share(m.ordinary_week_rose)} of all months.</p>
    <div class="wide" style="margin-top:1.5rem"><table class="data"><thead><tr><th>Period after the week</th><th>Weeks</th><th>Rose</th><th>Average</th><th>Lowest</th><th>Highest</th><th>Average of all weeks</th></tr></thead><tbody>${row("One month", m)}${row("Three months", q)}</tbody></table></div>`;
}

// Pages -------------------------------------------------------------------------------------------
async function coveragePage() {
  const d = await get("coverage"), count = (a) => d.companies.filter((c) => c.action === a).length;
  const parts = [["ADD", "increase"], ["REDUCE", "reduce"], ["KEEP", "maintain"]].filter(([a]) => count(a)).map(([a, word]) => `${word} ${words[count(a)]}`);
  main.innerHTML = `<div class="opening"><div><h1>Ten leading Indian companies, reviewed every week.</h1>
      <p class="lead">For each company Fivefold publishes a position, the price at which that position is reduced, and the record of comparable weeks since 2010.</p></div>
    <dl><div><dt>Close of</dt><dd>${date(d.as_of)}</dd></div><div><dt>This week</dt><dd>${parts.join(", ").replace(/^./, (c) => c.toUpperCase())}</dd></div>
      <div><dt>Market volatility</dt><dd>India VIX ${d.volatility.level}, ${d.volatility.high ? "high" : "not elevated"}</dd></div></dl></div>
    <table class="register"><thead><tr><th scope="col">Company</th><th scope="col">Position</th><th scope="col" class="right">Weight</th><th scope="col" class="right">Last close</th><th scope="col" class="right">Risk level</th><th scope="col" class="right">One year</th><th scope="col" class="right">Against Nifty 50</th></tr></thead><tbody>
    ${d.companies.map((c) => `<tr data-go="#/company/${c.symbol}"><td><div class="name">${seal(c.seal, 64, 6)}<div><a href="#/company/${c.symbol}">${esc(c.name)}</a><small>${esc(c.sector)}</small></div></div></td>
      <td data-label="Position"><span class="position ${POSITION[c.action]}">${POSITION[c.action]}</span></td>
      <td data-label="Weight" class="right num">${c.action === "KEEP" ? share(c.weight, 1) : `${share(c.weight, 1)} to ${share(c.target, 1)}`}</td>
      <td data-label="Last close" class="right num">${price(c.close)}</td>
      <td data-label="Risk level" class="right num">${c.broken ? `<span class="risk">Reached, half held</span>` : `${price(c.level)}`}</td>
      <td data-label="One year" class="right num">${pct(c.year.stock)}</td><td data-label="Against Nifty 50" class="right num">${points(c.year.stock - c.year.nifty)}</td></tr>`).join("")}
    </tbody></table>
    <p class="small soft" style="margin-top:1rem">The seal beside each name is drawn from that company's own price changes over the past year. The Nifty 50 returned ${pct(d.companies[0].year.nifty)} in the same year.</p>`;
  main.querySelectorAll("[data-go]").forEach((row) => row.addEventListener("click", (e) => { if (!e.target.closest("a")) location.hash = row.dataset.go; }));
  asOf(d.as_of);
}

async function companyPage(symbol) {
  const d = await get(`company?symbol=${encodeURIComponent(symbol)}`), x = d.page, c = x.chart, l = x["2_levels"], p = x["3_plan"], today = x["5_company_today"];
  const chart = lineChart({ dates: c.dates, lines: priceLines(c), level: p.what_proves_it_wrong, about: priceStory(d.name, c.dates, c.close, p.what_proves_it_wrong) });
  const labels = { "market value in rupees": (n) => `₹${(n / 1e12).toFixed(1)} lakh crore`, "price to earnings": (n) => n.toFixed(1), "price to book": (n) => n.toFixed(1) };
  main.innerHTML = `<a class="back" href="#/">All companies</a>${certificate(d)}
    <section><h2>Price and risk level</h2><div class="chart" id="price"><p class="reading"></p>${chart.svg}${priceKey}</div></section>
    <section class="two"><div><h2>Risk</h2><p class="prose" style="margin-top:1.25rem">${riskSentence(d)}</p><h3 style="margin-top:2rem">Basis of the position</h3><ul class="plain" style="margin-top:.75rem">${basis(d).map((b) => `<li>${b}</li>`).join("")}</ul></div>
      <form class="amount" onsubmit="return false"><label for="money">Portfolio value</label><div class="field"><span>₹</span><input id="money" inputmode="numeric" autocomplete="off" value="10,00,000"></div><output for="money"></output></form></section>
    <section><h2>Comparable weeks</h2>${precedent(x["6_track_record"], d.name)}</section>
    <section><h2>Largest price movements, last 60 sessions</h2><div class="wide"><table class="data"><thead><tr><th>Date</th><th>${esc(d.name)}</th><th>Nifty 50</th><th>Volume, times usual</th><th>Delivery, times usual</th></tr></thead><tbody>
      ${x["4_why_it_moved"].largest_moves_in_60_sessions.map((m) => `<tr><td>${date(m.date)}</td><td class="num">${pct(m.move)}</td><td class="num">${pct(m.nifty_move)}</td><td class="num">${m.volume_times_normal.toFixed(1)}</td><td class="num">${m.delivery_times_normal.toFixed(1)}</td></tr>`).join("")}</tbody></table></div></section>
    <section class="two"><div><h2>Price levels</h2><table class="data"><thead><tr><th>Level</th><th>Price</th><th>From the last close</th></tr></thead><tbody>${[...l.resistance].reverse().concat(l.support).map((r) => `<tr><td>${esc(r.name[0].toUpperCase() + r.name.slice(1))}</td><td class="num">${price(r.price)}</td><td class="num">${pct(r.distance)}</td></tr>`).join("")}</tbody></table></div>
      <div><h2>Company information</h2>${today && !today.problem ? `<table class="data"><tbody>${Object.entries(today.numbers).map(([name, n]) => `<tr><td>${esc(name[0].toUpperCase() + name.slice(1).replace(" in rupees", ""))}</td><td class="num">${n === null ? "Not available" : (labels[name] ?? ((v) => share(v, 1)))(n)}</td></tr>`).join("")}</tbody></table>
        ${today.news.length ? `<h3 style="margin:2rem 0 .75rem">Recent coverage</h3><ul class="news">${today.news.slice(0, 4).map((n) => `<li><a href="${esc(/^https?:/.test(n.link) ? n.link : "#")}" rel="noopener" target="_blank">${esc(n.title)}</a><small>${esc(n.publisher)}, ${date(String(n.published).slice(0, 10))}</small></li>`).join("")}</ul>` : ""}
        <p class="small soft" style="margin-top:1rem">Source: Yahoo Finance, ${date(today.fetched_at.slice(0, 10))}. For information only. It does not affect the position.</p>` : `<p class="soft">Not available at the moment.</p>`}</div></section>`;
  paintFrame();
  readOnHover(document.getElementById("price"), chart, (i) => { const n = i ?? c.dates.length - 1; return c.dates[n] ? `${date(c.dates[n])}: close ${price(c.close[n])}, 50-day average ${price(c.average_50[n])}, 200-day average ${price(c.average_200[n])}` : ""; });
  const field = document.getElementById("money"), out = main.querySelector("output"), work = () => {
    const money = Number(field.value.replace(/\D/g, "")), shares = Math.floor((money * p.place_wanted) / l.close), loss = shares * (l.close - p.what_proves_it_wrong);
    field.value = money ? money.toLocaleString("en-IN") : "";
    out.innerHTML = !shares ? "This amount is too small for one share at this weight." : `<table class="data"><tbody><tr><td>Target weight</td><td class="num">${share(p.place_wanted, 1)}</td></tr><tr><td>Number of shares</td><td class="num">${shares.toLocaleString("en-IN")}</td></tr><tr><td>Value</td><td class="num">${rupees(shares * l.close)}</td></tr>
      ${p.level_broken ? "" : `<tr><td>Loss if the risk level is reached</td><td class="num risk">${rupees(loss)}</td></tr><tr><td>As a share of the portfolio</td><td class="num">${share(loss / money, 1)}</td></tr>`}</tbody></table>`;
  };
  field.addEventListener("input", work); work();
  asOf(x.uses_data_until);
}

async function reviewPage(symbol, day) {
  const [list, companies] = await Promise.all([get("cases"), get("coverage")]);
  const first = list.cases.find((c) => c.helped);
  symbol ??= first.symbol; day ??= first.date;
  const item = (c) => `<li><button type="button" data-case="${c.symbol}/${c.date}">${esc(c.name)}, ${date(c.date)}</button></li>`;
  main.innerHTML = `<h1>What the position was, before the outcome was known.</h1>
    <p class="lead">Choose a company and a past date. The review is prepared from prices up to that day only. The outcome is loaded separately, when you ask for it.</p>
    <form class="controls"><label>Company<select name="symbol">${companies.companies.map((c) => `<option value="${c.symbol}" ${c.symbol === symbol ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select></label>
      <label>Close of<input type="date" name="day" min="${list.first}" max="${list.last}" value="${day}" required></label><button class="button">Prepare the review</button></form>
    <div id="review" style="margin-top:2.5rem"></div>
    <section><h2>Selected cases</h2><p class="prose">These are the largest gains and losses that resulted from selling half of a holding at its risk level. They are not typical. Across all ${list.all} such sales since 2010, the sale improved the result after one month in ${share(list.share_helped)} of cases.</p>
      <div class="two" style="margin-top:1.5rem"><div><h3>The sale reduced the loss</h3><ul class="cases">${list.cases.filter((c) => c.helped).map(item).join("")}</ul></div><div><h3>The sale reduced the gain</h3><ul class="cases">${list.cases.filter((c) => !c.helped).map(item).join("")}</ul></div></div></section>`;
  main.querySelector("form").addEventListener("submit", (e) => { e.preventDefault(); location.hash = `#/review/${e.target.symbol.value}/${e.target.day.value}`; });
  main.querySelectorAll("[data-case]").forEach((b) => b.addEventListener("click", () => { location.hash = `#/review/${b.dataset.case}`; scrollTo(0, 0); }));
  const holder = document.getElementById("review");
  let d;
  try { d = await get(`review?symbol=${encodeURIComponent(symbol)}&date=${encodeURIComponent(day)}`); }
  catch (problem) { holder.innerHTML = `<p class="error">${esc(problem.message)}</p>`; return; }
  const c = d.page.chart, seen = 120, dates = c.dates.slice(-seen), past = { close: c.close.slice(-seen), average_50: c.average_50.slice(-seen), average_200: c.average_200.slice(-seen) };
  const level = d.page["3_plan"].what_proves_it_wrong, total = seen + 60, chart = lineChart({ dates, lines: priceLines(past), level, total, about: `${priceStory(d.name, dates, past.close, level)} Later prices have not been loaded.` });
  const start = (chart.X(seen - 1) / chart.W) * 100, width = ((chart.X(total - 1) - chart.X(seen - 1)) / chart.W) * 100;
  holder.innerHTML = `${certificate(d)}<section><h2>Price and risk level</h2><p class="prose" style="margin-top:1rem">${riskSentence(d)}</p><div class="chart" id="past"><p class="reading"></p><div style="position:relative">${chart.svg}
      <div class="cover" style="left:${start}%;width:${width}%;top:${(chart.top / chart.height) * 100}%;bottom:${(chart.bottom / chart.height) * 100}%;background:var(--tint)"><button class="button large" type="button">Show the outcome</button></div></div>${priceKey}</div><div id="after"></div></section>
    <section><h2>Comparable weeks known on that day</h2>${precedent(d.page["6_track_record"], d.name)}</section>`;
  paintFrame(); openWideTables();
  const read = (o) => (i) => { const n = i ?? null; if (n === null) return o ? "Filled marks are sales. Open marks are purchases." : "Prices after this date have not been loaded."; const all = o ? dates.concat(o.dates) : dates, close = o ? past.close.concat(o.close) : past.close; return all[n] ? `${date(all[n])}: close ${price(close[n])}` : ""; };
  readOnHover(document.getElementById("past"), chart, read(null));
  holder.querySelector(".cover button").addEventListener("click", async (e) => {
    e.target.disabled = true;
    let o;
    try { o = await get(`outcome?symbol=${encodeURIComponent(symbol)}&date=${encodeURIComponent(day)}`); }
    catch (problem) { document.getElementById("after").innerHTML = `<p class="error">${esc(problem.message)}</p>`; return; }
    showOutcome(d, o, dates, past, level, total, read(o));
  });
  asOf(list.last);
}

function showOutcome(d, o, dates, past, level, total, read) {
  const all = dates.concat(o.dates), empty = o.dates.map(() => null), last = past.close.at(-1);
  const lines = priceLines({ close: past.close.concat(empty), average_50: past.average_50.concat(empty), average_200: past.average_200.concat(empty) });
  lines.push({ values: dates.map((_, i) => (i === dates.length - 1 ? last : null)).concat(o.close), color: "var(--ink)", width: 2.75, className: "future" });
  const marks = o.actions.filter((a) => all.includes(a.date)).map((a) => ({ index: all.indexOf(a.date), value: a.price, sell: a.side === "sell", title: `${date(a.date)}: ${a.side === "sell" ? "sold" : "bought"} at ${price(a.price)}` }));
  const chart = lineChart({ dates: all, lines, level, marks, total, about: `${priceStory(d.name, all, past.close.concat(o.close), level)} ${marks.map((m) => m.title).join(". ")}.` }), holder = document.getElementById("past");
  holder.querySelector("div").innerHTML = chart.svg;
  readOnHover(holder, chart, read);
  const line = holder.querySelector(".future"), length = line.getTotalLength(), dots = [...holder.querySelectorAll(".mark")];
  if (!still) {
    line.style.strokeDasharray = length;
    line.animate([{ strokeDashoffset: length }, { strokeDashoffset: 0 }], { duration: 2200, easing: "linear", fill: "both" }).finished.then(() => { line.style.strokeDasharray = ""; });
    dots.forEach((dot, n) => dot.animate([{ opacity: 0 }, { opacity: 0, offset: 0.99 }, { opacity: 1 }], { duration: 2200 * ((marks[n].index - dates.length + 1) / 60) + 60, fill: "both" }));
  }
  const month = all[Math.min(dates.length + 19, all.length - 1)], early = o.actions.filter((a) => a.date <= month), sale = early.find((a) => a.at_risk_level);
  const down = o.month_move < 0, change = o.shares_month_later / o.shares_before - 1;
  document.getElementById("after").innerHTML = `<div class="two" style="margin-top:2rem"><p class="outcome">By ${date(month)} the price was ${price(o.month_later)}, ${share(Math.abs(o.month_move))} ${down ? "lower" : "higher"}. ${sale ? `Half of the holding was sold at ${price(sale.price)} on ${date(sale.date)}.` : "The risk level was not reached in that month."}</p>
    <div><table class="data"><caption>Every transaction in ${esc(d.name)} in that month</caption><thead><tr><th>Date</th><th>Transaction</th><th>Price</th></tr></thead><tbody>${early.map((a) => `<tr><td>${date(a.date)}</td><td>${a.side === "sell" ? (a.at_risk_level ? "Half sold at the risk level" : "Part sold") : "Bought"}</td><td class="num">${price(a.price)}</td></tr>`).join("") || `<tr><td colspan="3">None</td></tr>`}</tbody></table>
    ${o.shares_before ? `<p class="small soft" style="margin-top:1rem">The holding went from ${o.shares_before} to ${o.shares_month_later} shares${change ? `, ${share(Math.abs(change))} ${change < 0 ? "fewer" : "more"}` : ""}.</p>` : ""}</div></div>`;
}

async function performancePage() {
  const d = await get("performance"), names = { strategy: "Fivefold", buy_and_hold: "Same companies, equal weight, held", nifty: "Nifty 50" }, colors = { strategy: "var(--green)", buy_and_hold: "var(--ink)", nifty: "var(--quiet)" };
  const lines = (from) => Object.keys(names).reverse().map((k) => ({ values: from[k], color: colors[k], width: k === "strategy" ? 3 : 1.75 }));
  const growth = lineChart({ dates: d.dates, lines: lines(d.value), format: (v) => `₹${v / 100000} lakh`, base: 0, about: valueStory("Value of ₹10,00,000 invested in January 2010", d.dates, names, d.value, lakh) }), fall = lineChart({ dates: d.dates, lines: lines(d.fall), format: (v) => pct(v, 0), height: 280, about: valueStory("Decline from the highest value", d.dates, names, d.fall, (v) => pct(v)) });
  const names3 = Object.keys(names), show = key(names3.map((k) => [colors[k], names[k]]));
  main.innerHTML = `<h1>Smaller declines, at the cost of a lower return.</h1>
    <p class="lead">Since 2010 the largest decline of Fivefold was ${share(-d.largest_fall.strategy)}, against ${share(-d.largest_fall.buy_and_hold)} for holding the same ten companies. ₹10 lakh became ${lakh(d.final.strategy)}, against ${lakh(d.final.buy_and_hold)}.</p>
    <p class="finding caution" style="margin-top:1.5rem"><strong>These results are illustrative.</strong> The rules were completed after studying this same period, and the ten companies were selected today. Independent evidence begins with the views published from 28 December 2026.</p>
    <section><h2>Value of ₹10,00,000 invested in January 2010</h2><div class="chart" id="growth"><p class="reading"></p>${growth.svg}${show}</div></section>
    <section><h2>Decline from the highest value</h2><div class="chart" id="fall"><p class="reading"></p>${fall.svg}${show}</div></section>
    <section><h2>By period</h2><div class="wide"><table class="data"><thead><tr><th>Period</th><th>Fivefold return</th><th>Fivefold largest decline</th><th>Same companies held, return</th><th>Largest decline</th><th>Nifty 50 return</th><th>Largest decline</th></tr></thead><tbody>
      ${d.periods.map((p) => `<tr><td>${p.period.replace("-", " to ")}</td>${names3.map((k) => `<td class="num">${pct(p[k].total_return)}</td><td class="num">${share(p[k].max_drawdown, 1)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
      <p class="small soft" style="margin-top:1rem">After brokerage, taxes, exchange fees and slippage. Company prices include dividends. The Nifty 50 figures do not. The chart joins three separate test periods.</p></section>
    <section><h2>By calendar year</h2><div class="wide"><table class="data"><thead><tr><th>Year</th>${names3.map((k) => `<th>${names[k]}</th>`).join("")}</tr></thead><tbody>${d.years.map((y) => `<tr><td>${y.year}</td>${names3.map((k) => `<td class="num">${pct(y[k])}</td>`).join("")}</tr>`).join("")}</tbody></table></div></section>
    <section><h2>Register of published views</h2><p class="prose">Each view is saved with its date and time before the next market opening, and is not changed afterwards.</p><div class="wide"><table class="data" style="margin-top:1rem"><thead><tr><th>Published</th><th>Prices up to</th><th>Rules fingerprint</th></tr></thead><tbody>${d.published.map((v) => `<tr><td>${date(v.written_at.slice(0, 10))}, ${v.written_at.slice(11, 16)} IST</td><td>${date(v.data_until)}</td><td class="num">${esc(v.fingerprint)}</td></tr>`).join("")}</tbody></table></div></section>`;
  const describe = (from, format) => (i) => { const n = Math.min(i ?? d.dates.length - 1, d.dates.length - 1); return n < 0 ? "" : `${date(d.dates[n])}: ${names3.map((k) => `${names[k]} ${format(from[k][n])}`).join(", ")}`; };
  readOnHover(document.getElementById("growth"), growth, describe(d.value, lakh)); readOnHover(document.getElementById("fall"), fall, describe(d.fall, (v) => pct(v)));
  asOf(d.dates.at(-1));
}

async function methodologyPage() {
  const d = await get("performance");
  const rows = [["Standard weight", "Each of the ten companies has a weight of 9%. The remaining 10% is held in reserve."],
    ["Market volatility", "When India VIX is in the highest fifth of the past year, every weight rises by 1 point."],
    ["Price below its 50-day average in a rising trend", "The weight rises by 2 points."],
    ["Delivery", "When the share of trades taken into delivery is at least 10% above usual, the weight rises by 2 points if the price rose, and falls by 2 points if it fell."],
    ["Risk level", "Four times the average daily range below the highest close since purchase. If it is touched, half of the holding is sold. A weekly close above it restores the full holding."]];
  main.innerHTML = `<h1>Methodology and disclosures</h1><p class="lead">The position of each company follows from five written rules. The same prices always give the same position. No person and no AI model adjusts it.</p>
    <section><h2>Rules</h2><div class="wide"><table class="data"><tbody>${rows.map(([a, b]) => `<tr><td style="width:30%;vertical-align:top;font-weight:600">${a}</td><td style="text-align:left">${b}</td></tr>`).join("")}</tbody></table></div></section>
    <section><h2>Schedule</h2><p class="prose">Positions are decided after the last close of each week and carried out at the next opening. Risk levels are checked every day. Changes smaller than 1% of the portfolio are not made, and a holding grows by no more than 2% of the portfolio in one week.</p></section>
    <section><h2>Costs</h2><p class="prose">All results include securities transaction tax of 0.1% on purchases and sales, stamp duty of 0.015% on purchases, exchange fees, brokerage of ₹20 per order, GST, and an assumed price difference of 0.05% on every order.</p></section>
    <section><h2>Sources</h2><p class="prose">Prices: Yahoo Finance, adjusted for splits and dividends. Delivery: National Stock Exchange of India, daily files. Volatility: India VIX. Company information and news: Yahoo Finance.</p></section>
    <section><h2>Limitations</h2><div class="prose"><p>The rules were completed after studying results from 2010 to 2026. The historical results are therefore not independent evidence that the rules will work in future.</p>
      <p>Before testing, ${words[d.criteria]} performance criteria were set. ${words[d.criteria_met].replace(/^./, (c) => c.toUpperCase())} were met. In no test period did Fivefold reach 80% of the return of holding the same companies.</p>
      <p>The ten companies were selected today and are known to have done well. This makes past results look better than an investor would have achieved, both for Fivefold and for holding.</p>
      <p>The rules set a risk level for each company but no limit for the whole portfolio. A sale at the risk level can be made at a lower price if the market opens below it.</p></div></section>
    <section><h2>Status</h2><p class="prose">Fivefold is a student research project. It is not registered with the Securities and Exchange Board of India as a research analyst or investment adviser. Nothing here is an offer, a recommendation or investment advice.</p></section>`;
}

// Factor Lab: runs the written rules again with some of them switched off, on 2016 to 2023 only.
async function labPage() {
  const setup = await get("lab"), start = setup.limits;
  main.innerHTML = `<h1>What each rule contributes.</h1>
    <p class="lead">Switch a rule off, or move one of its limits. The history from 2016 to 2023 is then calculated again and shown beside the published rules.</p>
    <p class="finding caution" style="margin-top:1.5rem"><strong>This is an experiment.</strong> It does not change the published positions and uses no prices after 2023. A setting that looks best here has only been fitted to the past.</p>
    <div class="trial"><form aria-label="Rules to test"><fieldset><legend>Rules</legend>${setup.rules.map((x) => `<label class="rule"><input type="checkbox" name="rule" value="${x.id}" checked><span>${esc(x.name)}</span></label>`).join("")}</fieldset>
      <fieldset><legend>Limits</legend>${start.map((x) => `<label class="limit"><span>${esc(x.name)}</span><output class="num" data-for="${x.id}">${x.value}${x.unit}</output><input type="range" name="${x.id}" min="${x.low}" max="${x.high}" step="${x.step}" value="${x.value}"><small>Published: ${x.value}${x.unit}</small></label>`).join("")}</fieldset>
      <button type="reset" class="button">Restore the published rules</button></form><div id="trial" aria-live="polite"></div></div>
    <section><h2>Value of ₹10,00,000 invested in January 2016</h2><div class="chart" id="trial-chart"><p class="reading"></p><div class="picture"></div></div></section>
    <section><h2>By calendar year</h2><div class="wide" id="trial-years"></div></section>`;
  const form = main.querySelector("form"), result = document.getElementById("trial"), names = { published: "Published rules", tested: "Tested rules" };
  let turn = 0, wait;
  async function run() {
    const mine = ++turn, chosen = new FormData(form), off = setup.rules.map((x) => x.id).filter((id) => !chosen.getAll("rule").includes(id));
    result.classList.add("waiting");
    try {
      const d = await get(`lab-result?off=${off.join(",")}&${start.map((x) => `${x.id}=${chosen.get(x.id)}`).join("&")}`);
      if (mine !== turn || !result.isConnected) return;
      const show = { return: (v) => pct(v), decline: (v) => share(v, 1), ratio: (v) => v.toFixed(2), count: (v) => v.toLocaleString("en-IN"), share: (v) => share(v) };
      const move = { return: points, decline: points, share: points, ratio: (v) => `${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}`, count: (v) => `${v > 0 ? "+" : "−"}${Math.abs(v).toLocaleString("en-IN")}` };
      const total = d.measures[0], deep = d.measures[1];
      result.innerHTML = `<p class="outcome">${d.changed ? `The return is ${pct(total.tested)} instead of ${pct(total.published)}. The largest decline is ${share(deep.tested, 1)} instead of ${share(deep.published, 1)}.` : `The published rules returned ${pct(total.published)}, with a largest decline of ${share(deep.published, 1)}.`}</p>
        <div class="wide" style="margin-top:1.5rem"><table class="data"><thead><tr><th>Measure</th><th>Published</th><th>Tested</th><th>Change</th></tr></thead><tbody>${d.measures.map((m) => `<tr><td>${esc(m.name)}</td><td class="num">${show[m.kind](m.published)}</td><td class="num"><strong>${show[m.kind](m.tested)}</strong></td><td class="num">${Math.abs(m.difference) < 0.0005 ? "None" : move[m.kind](m.difference)}</td></tr>`).join("")}</tbody></table></div>
        <p class="small soft" style="margin-top:1rem">After all costs. Holding the same ten companies returned ${pct(d.held.total_return)}, with a largest decline of ${share(d.held.max_drawdown, 1)}.</p>`;
      const kinds = d.changed ? ["published", "tested"] : ["published"], colors = { published: "var(--green)", tested: "var(--ink)" };
      const chart = lineChart({ dates: d.dates, lines: kinds.map((k) => ({ values: d.value[k], color: colors[k], width: k === "published" ? 3 : 1.75 })), format: (v) => `₹${v / 100000} lakh`, height: 320,
        about: valueStory("Value of ₹10,00,000 invested in January 2016", d.dates, Object.fromEntries(kinds.map((k) => [k, names[k]])), d.value, lakh) });
      const holder = document.getElementById("trial-chart");
      holder.querySelector(".picture").innerHTML = chart.svg + key(kinds.map((k) => [colors[k], names[k]]));
      readOnHover(holder, chart, (i) => { const n = Math.min(i ?? d.dates.length - 1, d.dates.length - 1); return n < 0 ? "" : `${date(d.dates[n])}: ${kinds.map((k) => `${names[k]} ${lakh(d.value[k][n])}`).join(", ")}`; });
      document.getElementById("trial-years").innerHTML = `<table class="data"><thead><tr><th>Year</th><th>Published rules</th><th>Tested rules</th></tr></thead><tbody>${d.years.map((y) => `<tr><td>${y.year}</td><td class="num">${pct(y.published)}</td><td class="num">${pct(y.tested)}</td></tr>`).join("")}</tbody></table>`;
      openWideTables();
    } catch (problem) { if (mine === turn && result.isConnected) result.innerHTML = `<p class="error">${esc(problem.message)}</p>`; }
    finally { if (mine === turn) result.classList.remove("waiting"); }
  }
  const label = () => start.forEach((x) => { form.querySelector(`[data-for="${x.id}"]`).textContent = `${Number(form.elements[x.id].value)}${x.unit}`; });
  form.addEventListener("submit", (e) => e.preventDefault());
  form.addEventListener("input", () => { label(); clearTimeout(wait); wait = setTimeout(run, 250); });
  form.addEventListener("reset", () => setTimeout(() => { label(); run(); }));
  await run();
  asOf(setup.until);
}

// A table that is wider than the screen can be reached and scrolled with the keyboard.
function openWideTables() {
  main.querySelectorAll(".wide").forEach((box) => {
    const wide = box.scrollWidth > box.clientWidth + 1;
    if (!wide) { box.removeAttribute("tabindex"); box.removeAttribute("role"); box.removeAttribute("aria-label"); return; }
    box.tabIndex = 0; box.setAttribute("role", "region");
    box.setAttribute("aria-label", `${box.closest("section")?.querySelector("h2")?.textContent ?? "Results"}: table, scrolls sideways`);
  });
}
addEventListener("resize", openWideTables);

// Theme -------------------------------------------------------------------------------------------
const themeButton = document.getElementById("theme");
const nameTheme = () => { themeButton.textContent = document.documentElement.dataset.theme === "dark" ? "Light theme" : "Dark theme"; };
themeButton.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("fivefold-theme", next); } catch { /* storage is off: the choice lasts until the page is closed */ }
  nameTheme(); paintBand(); paintFrame();
});
nameTheme();

// Routes ------------------------------------------------------------------------------------------
const asOf = (day) => { document.getElementById("asof").textContent = `Prices up to the close of ${date(day)}.`; };
const TITLES = { "": "Coverage", company: "Company", review: "Historical review", performance: "Performance", lab: "Factor Lab", methodology: "Methodology" };

async function route() {
  const [page = "", a, b] = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
  document.querySelectorAll("nav a").forEach((link) => { const mine = link.getAttribute("href").replace(/^#\/?/, "") === (page === "company" ? "" : page); mine ? link.setAttribute("aria-current", "page") : link.removeAttribute("aria-current"); });
  document.title = `${TITLES[page] ?? "Fivefold"} | Fivefold`;
  if (!page || page === "company") scrollTo(0, 0);
  try {
    await ({ "": coveragePage, company: () => companyPage(a), review: () => reviewPage(a, b), performance: performancePage, lab: labPage, methodology: methodologyPage }[page] ?? coveragePage)();
    openWideTables();
  } catch (problem) { main.innerHTML = `<h1>This page could not be loaded</h1><p class="error">${esc(problem.message)}</p><p style="margin-top:1rem"><a href="#/">Return to the coverage list</a></p>`; }
}
paintBand();
addEventListener("hashchange", route);
route();
