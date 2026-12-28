// All charts, drawn as plain SVG from the numbers of the server. Nothing here is estimated or filled in.
import { esc, hideTip, lakh, many, pct, rs, showTip, when } from "/ui.js";

const path = (values, X, Y) => values.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join("");
const month = (day) => new Date(`${day}T00:00:00`).toLocaleDateString("en-GB", { month: "short", year: "2-digit" });
const niceGap = (span, most) => { const unit = 10 ** Math.floor(Math.log10(span / 5)); return [1, 2, 5, 10].map((k) => k * unit).find((k) => span / k <= most); };

export function spark(values, up) {
  const low = Math.min(...values), high = Math.max(...values), X = (i) => (i / (values.length - 1)) * 82 + 2, Y = (v) => 27 - ((v - low) / (high - low || 1)) * 22;
  const line = path(values, X, Y), color = up ? "var(--up)" : "var(--down)";
  return `<svg class="spark" viewBox="0 0 90 32" width="90" height="32" aria-hidden="true"><path d="${line}L${X(values.length - 1)} 32L2 32Z" fill="${color}" opacity=".1"/><path d="${line}" fill="none" stroke="${color}" stroke-width="1.600" stroke-linejoin="round"/><circle cx="84" cy="${Y(values.at(-1)).toFixed(1)}" r="2.300" fill="${color}"/></svg>`;
}

// The price chart. `kind` is "candles" or "line". `hide` holds the names of the lines that are switched off.
export function priceChart(box, s, o, { range = 125, kind = "candles", hide = new Set(), trades = [], small = false } = {}) {
  const W = box.clientWidth, H = box.clientHeight;
  if (W < 80) return;
  const axis = 64, foot = 24, from = Math.max(0, s.days.length - range), last = s.days.length - 1, n = s.days.length - from, candles = kind === "candles";
  const lines = small ? [] : o.stop ? [["Target", o.target, "var(--up)"], ["Stop loss", o.stop, "var(--down)"]] : o.buy_above ? [["Buy above", o.buy_above, "var(--wait)"]] : [];
  const room = small ? 10 : o.stop ? Math.min(120, W * 0.14) : 24, inside = W - axis - room, step = inside / n;
  const seen = [...(candles ? [...s.high.slice(from), ...s.low.slice(from)] : s.close.slice(from)), ...lines.map((l) => l[1])], span = Math.max(...seen) - Math.min(...seen) || 1;
  const low = Math.min(...seen) - span * 0.08, high = Math.max(...seen) + span * 0.08, bars = small || hide.has("volume") ? 0 : H * 0.13;
  const X = (i) => (i - from + 0.5) * step, Y = (v) => 8 + (1 - (v - low) / (high - low)) * (H - foot - bars - 8), most = Math.max(...s.volume.slice(from)), floor = H - foot - bars;
  const gap = niceGap(high - low, small ? 6 : 7), own = !small && o.held && o.bought_at > low && o.bought_at < high ? [["You paid", o.bought_at, "var(--hold)"]] : [];
  let back = "", marks = "", labels = "", lastLabel = -90, before = "";

  // The prices on the right. Tags that would lie on each other are moved apart.
  const tags = [...lines, ...own, ["", o.price, "var(--ink)"]].map(([name, value, color]) => ({ name, value, color, y: Y(value) })).sort((a, b) => a.y - b.y);
  tags.forEach((t, i) => { if (i && t.y - tags[i - 1].y < 21) t.y = tags[i - 1].y + 21; });
  for (let v = Math.ceil(low / gap) * gap; v < high; v += gap) {
    back += `<line x1="0" x2="${W - axis}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/>`;
    if (!tags.some((t) => Math.abs(t.y - Y(v)) < 17)) labels += `<text x="${W - axis + 10}" y="${Y(v) + 4}">${v.toLocaleString("en-IN")}</text>`;
  }
  if (o.stop && !small) {  // green is the way to the target, red is the way to the stop loss
    const x = inside + 4, w = Math.max(0, room - 8);
    back += `<rect x="${x}" width="${w}" y="${Y(o.target)}" height="${Math.max(0, Y(o.price) - Y(o.target))}" rx="3" fill="var(--up)" opacity=".13"/><rect x="${x}" width="${w}" y="${Y(o.price)}" height="${Math.max(0, Y(o.stop) - Y(o.price))}" rx="3" fill="var(--down)" opacity=".15"/>`;
  }
  for (let i = from; i <= last; i++) {
    const x = X(i), color = s.close[i] >= s.open[i] ? "var(--up)" : "var(--down)", wide = Math.max(1, step * 0.66);
    if (candles) {
      const top = Y(Math.max(s.open[i], s.close[i])), tall = Math.max(1, Math.abs(Y(s.open[i]) - Y(s.close[i])));
      marks += `<path d="M${x.toFixed(1)} ${Y(s.high[i]).toFixed(1)}V${Y(s.low[i]).toFixed(1)}" stroke="${color}"/><rect x="${(x - wide / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${wide.toFixed(1)}" height="${tall.toFixed(1)}" rx="${wide > 5 ? 1 : 0}" fill="${color}"/>`;
    }
    if (bars) { const v = (s.volume[i] / most) * bars * 0.85; back += `<rect x="${(x - wide / 2).toFixed(1)}" y="${(H - foot - v).toFixed(1)}" width="${wide.toFixed(1)}" height="${v.toFixed(1)}" fill="${color}" opacity=".24"/>`; }
    const label = month(s.days[i]);
    if (label !== before && x - lastLabel > (small ? 56 : 74) && x < inside - 30) { labels += `<text x="${x}" y="${H - 5}">${label}</text>`; lastLabel = x; }
    before = label;
  }
  const line = path(s.close.slice(from), (i) => X(i + from), Y);
  if (!candles) marks += `<defs><linearGradient id="wash${small ? 1 : 2}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--brand)" stop-opacity=".22"/><stop offset="1" stop-color="var(--brand)" stop-opacity="0"/></linearGradient></defs><path d="${line}L${X(last)} ${floor}L${X(from)} ${floor}Z" fill="url(#wash${small ? 1 : 2})"/><path d="${line}" fill="none" stroke="var(--brand)" stroke-width="2" stroke-linejoin="round"/>`;
  if (!small) for (const name of ["ema20", "ema50"]) if (!hide.has(name)) marks += `<path d="${path(s[name].slice(from), (i) => X(i + from), (v) => Math.min(floor, Math.max(0, Y(v))))}" fill="none" stroke="var(--${name})" stroke-width="1.700"/>`;
  for (const t of trades) {
    const i = s.days.indexOf(t.date);
    if (i < from) continue;
    const buy = t.side === "buy", y = buy ? Y(s.low[i]) + 9 : Y(s.high[i]) - 9, d = buy ? 8 : -8;
    marks += `<path d="M${X(i)} ${y - d * 0.4}l5.500 ${d}h-11z" fill="${buy ? "var(--up)" : "var(--down)"}" stroke="var(--panel)" stroke-width="1.500"/>`;
  }
  for (const [name, value, color] of [...lines, ...own]) labels += `<line x1="0" x2="${W - axis}" y1="${Y(value)}" y2="${Y(value)}" stroke="${color}" stroke-width="1.300" stroke-dasharray="6 4"/><text class="on-line" x="6" y="${Y(value) + (name === "You paid" ? 14 : -6)}" style="fill:${color}">${name}</text>`;
  labels += `<line x1="0" x2="${W - axis}" y1="${Y(o.price)}" y2="${Y(o.price)}" stroke="var(--soft)" stroke-dasharray="2 4"/>`;
  labels += tags.map((t) => `<rect x="${W - axis + 2}" y="${t.y - 10}" width="${axis - 2}" height="20" rx="4" fill="${t.color}"/><text class="in-tag" x="${W - axis + 9}" y="${t.y + 4}">${t.value.toLocaleString("en-IN", { maximumFractionDigits: t.value < 10000 ? 1 : 0 })}</text>`).join("");
  if (!candles) labels += `<circle cx="${X(last)}" cy="${Y(s.close[last])}" r="4.500" fill="var(--brand)" stroke="var(--panel)" stroke-width="2"/>`;

  const first = !box.dataset.drawn; box.dataset.drawn = "yes"; box.tabIndex = 0; box.setAttribute("role", "group");
  box.setAttribute("aria-label", `Daily prices of ${s.name}. Use the left and right arrow keys to read each day.`);
  box.innerHTML = `<svg aria-hidden="true">${back}<g class="${first ? "reveal" : ""}">${marks}</g>${labels}<g class="cross" visibility="hidden"><line y1="0" y2="${H - foot}" stroke="var(--soft)"/><circle r="4" fill="var(--ink)" stroke="var(--panel)" stroke-width="2"/></g></svg><output class="hidden-text"></output>`;
  const cross = box.querySelector(".cross"), out = box.querySelector("output");
  let at = last;
  const text = (i) => [["Open", s.open[i]], ["High", s.high[i]], ["Low", s.low[i]], ["Close", s.close[i]]];
  function point(i, y) {
    at = Math.min(last, Math.max(from, i));
    cross.setAttribute("visibility", "visible"); cross.firstChild.setAttribute("x1", X(at)); cross.firstChild.setAttribute("x2", X(at));
    cross.lastChild.setAttribute("cx", X(at)); cross.lastChild.setAttribute("cy", Y(s.close[at]));
    const place = box.getBoundingClientRect(), trade = trades.filter((t) => t.date === s.days[at]);
    const change = at ? s.close[at] / s.close[at - 1] - 1 : null;
    showTip(`<b>${when(s.days[at])}</b><dl>${text(at).map(([k, v]) => `<dt>${k}</dt><dd>${rs(v, 2)}</dd>`).join("")}${change === null ? "" : `<dt>Day</dt><dd>${pct(change)}</dd>`}<dt>Volume</dt><dd>${s.volume[at].toLocaleString("en-IN")}</dd></dl>${trade.map((t) => `<p>Test account: ${t.side === "buy" ? "bought" : "sold"} ${many(t.shares)} at ${rs(t.price, 2)}</p>`).join("")}`, place.left + X(at), y ?? place.top + Y(s.close[at]));
  }
  const leave = () => { cross.setAttribute("visibility", "hidden"); hideTip(); };
  box.onpointermove = box.onpointerdown = (e) => point(Math.floor((e.clientX - box.getBoundingClientRect().left) / step) + from, e.clientY);
  box.onpointerleave = box.onblur = leave;
  box.onkeydown = (e) => {
    const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: from, End: last }[e.key];
    if (to === undefined) return;
    e.preventDefault(); point(to); out.textContent = `${when(s.days[at])}: ${text(at).map((x) => x.join(" ")).join(", ")}`;
  };
}

// Stop loss, price now and target on one line, at their true distances.
export function levels(o) {
  if (o.stop && o.shares_after) {
    const at = ((o.price - o.stop) / (o.target - o.stop)) * 100;
    return `<div class="levels" role="img" aria-label="Stop loss ${rs(o.stop, 2)}, price now ${rs(o.price, 2)}, target ${rs(o.target, 2)}"><div class="track"><i class="lose-part" style="width:${at}%"></i><i class="make-part" style="width:${100 - at}%"></i><b style="left:${at}%"></b></div>
      <div class="ends"><span><small>Stop loss</small><strong class="down">${rs(o.stop, 2)}</strong></span><span class="now" style="left:${at}%"><small>Price now</small><strong>${rs(o.price, 2)}</strong></span><span><small>Target</small><strong class="up">${rs(o.target, 2)}</strong></span></div></div>`;
  }
  if (!o.buy_above) return "";
  return `<div class="levels wait-levels" role="img" aria-label="Price now ${rs(o.price, 2)}, buy only above ${rs(o.buy_above, 2)}"><div class="track"><i class="wait-part"></i><b style="left:0"></b></div>
    <div class="ends"><span><small>Price now</small><strong>${rs(o.price, 2)}</strong></span><span><small>Buy only above</small><strong class="wait">${rs(o.buy_above, 2)}</strong></span></div></div>`;
}

// The value of an account over the years. `names` is {key: [label, colour]}. The last one is drawn on top.
export function growthChart(box, d, names, { main, about, height = 280 }) {
  const W = box.clientWidth, H = height, right = 74, foot = 24, n = d.dates.length, keys = Object.keys(names);
  if (W < 80) return;
  const high = Math.max(...keys.flatMap((k) => d.value[k])) * 1.03, X = (i) => (i / (n - 1)) * (W - right), Y = (v) => 8 + (1 - v / high) * (H - foot - 8), gap = niceGap(high, 6);
  let out = "", last = -99;
  const before = box.dataset.drawn ?? ""; box.dataset.drawn = keys.join();  // only a new line is drawn slowly, not every line at every change
  for (let v = 0; v <= high; v += gap) out += `<line x1="0" x2="${W - right}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="${W - right + 10}" y="${Y(v) + 4}">₹${v / 100000} lakh</text>`;
  d.dates.forEach((x, i) => { const year = x.slice(0, 4); if (i && d.dates[i - 1].slice(0, 4) !== year && X(i) - last > 56 && X(i) < W - right - 20) { out += `<text x="${X(i)}" y="${H - 5}">${year}</text>`; last = X(i); } });
  for (const k of keys) out += `<path class="${before.split(",").includes(k) ? "" : "grow"}" pathLength="1" d="${path(d.value[k], X, Y)}" fill="none" stroke="${names[k][1]}" stroke-width="${k === main ? 2.4 : 1.7}" stroke-linejoin="round"/>`;
  box.innerHTML = `<p class="legend">${[...keys].reverse().map((k) => `<span><i style="background:${names[k][1]}"></i>${names[k][0]}</span>`).join("")}</p><div class="plot" tabindex="0" role="group" aria-label="${esc(about)} Use the arrow keys to read it."><svg viewBox="0 0 ${W} ${H}" height="${H}" aria-hidden="true">${out}<g class="cross" visibility="hidden"><line y1="0" y2="${H - foot}" stroke="var(--soft)"/>${keys.map((k) => `<circle r="4" fill="${names[k][1]}" stroke="var(--panel)" stroke-width="2"/>`).join("")}</g></svg></div>`;
  const plot = box.querySelector(".plot"), cross = box.querySelector(".cross");
  let at = n - 1;
  function point(i, y) {
    at = Math.min(n - 1, Math.max(0, i));
    cross.setAttribute("visibility", "visible"); cross.firstChild.setAttribute("x1", X(at)); cross.firstChild.setAttribute("x2", X(at));
    keys.forEach((k, j) => { cross.children[j + 1].setAttribute("cx", X(at)); cross.children[j + 1].setAttribute("cy", Y(d.value[k][at])); });
    const place = plot.getBoundingClientRect();
    showTip(`<b>${when(d.dates[at])}</b><dl>${[...keys].reverse().map((k) => `<dt><i style="background:${names[k][1]}"></i>${names[k][0]}</dt><dd>${lakh(d.value[k][at])}</dd>`).join("")}</dl>`, place.left + X(at), y ?? place.top + H / 2);
  }
  plot.onpointermove = plot.onpointerdown = (e) => point(Math.round(((e.clientX - plot.getBoundingClientRect().left) / (W - right)) * (n - 1)), e.clientY);
  plot.onpointerleave = plot.onblur = () => { cross.setAttribute("visibility", "hidden"); hideTip(); };
  plot.onkeydown = (e) => { const to = { ArrowLeft: at - 4, ArrowRight: at + 4, Home: 0, End: n - 1 }[e.key]; if (to !== undefined) { e.preventDefault(); point(to); } };
}

// Bars that can be compared. `rows` is [label, value, text, colour].
export function bars(rows, most = Math.max(...rows.map((r) => Math.abs(r[1])))) {
  return `<div class="bars">${rows.map(([label, value, text, color]) => `<div><span>${label}</span><i><b style="width:${Math.min(100, (Math.abs(value) / most) * 100)}%;background:${color}"></b></i><strong>${text}</strong></div>`).join("")}</div>`;
}
