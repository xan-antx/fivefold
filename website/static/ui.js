// Small helpers that every page uses: writing numbers, icons, the tooltip and the short message at the bottom.
export const $ = (id) => document.getElementById(id);
export const esc = (text) => String(text ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const rs = (n, digits = 0) => `${n < 0 ? "−" : ""}₹${Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
export const pct = (n, digits = 2) => `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(n * 100).toFixed(digits)}%`;
export const lakh = (n) => `₹${(n / 100000).toFixed(1)} lakh`;
export const tone = (n) => (n > 0 ? "up" : n < 0 ? "down" : "");
export const when = (day) => new Date(`${day}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
export const many = (n) => `${n.toLocaleString("en-IN")} share${n === 1 ? "" : "s"}`;
export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// Line icons, all drawn on a 24 by 24 grid with the same line width.
const ICONS = {
  today: "M3 12h4l3-8 4 16 3-8h4", mine: "M4 8h16v11H4zM9 8V5h6v3M4 13h16", telegram: "M21 4 3 11l6 2.500L18 7l-7 8 .5 5 3-3.500 4 3z",
  how: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M9.500 9.500a2.500 2.500 0 1 1 3.500 2.300c-.7.300-1 .8-1 1.700M12 16.800v.1",
  agents: "M4 5h3M4 9.500h3M4 14h3M4 18.500h3M10 5c5 0 2 7 7 7M10 9.500c3 0 3 2.500 7 2.500M10 14c3 0 3-2 7-2M10 18.500c5 0 2-6.500 7-6.500M18 9.500h3v5h-3z",
  lab: "M9 3h6M10 3v6l-5.500 9.500A1.700 1.700 0 0 0 6 21h12a1.700 1.700 0 0 0 1.500-2.500L14 9V3M7.500 15h9", past: "M4 4v16h16M8 15l3.500-4 3 2.500L20 7", unseen: "M12 3 5 6v5c0 5 3 8 7 10 4-2 7-5 7-10V6zM9 11.800l2.200 2.200L15 10",
  stock: "M7 4v3M7 15v4M5 7h4v8H5zM17 5v4M17 16v3M15 9h4v7h-4z",
  BUY: "M12 19V6M6.500 11 12 5.500 17.500 11", SELL: "M12 5v13M6.500 13 12 18.500 17.500 13", HOLD: "M9 6v12M15 6v12", WAIT: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7.500V12l3 2",
  Trend: "M3 17l6-6 4 4 8-8M15 7h6v6", Dip: "M3 6c4 0 5 11 9 11s4-6 9-6M12 17v.1M9.500 20.500h5", Strength: "M5 20v-5M10 20V11M15 20V7M20 20V3", Delivery: "M12 3l8 4.200v9.600L12 21l-8-4.200V7.200zM4 7.200l8 4.300 8-4.300M12 11.500V21",
  Volatility: "M2 12h3l2-5 3 11 3-14 3 11 2-3h4", search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14M20.500 20.500 16 16", close: "M6 6l12 12M18 6 6 18", plus: "M12 5v14M5 12h14", edit: "M4 20l1-4L16.500 4.500l3 3L8 19zM14 7l3 3",
  check: "M5 12.500l4.500 4.500L19 7.500", copy: "M9 9h11v11H9zM5 15H4V4h11v1", next: "M9 5.500 15.500 12 9 18.500", back: "M15 5.500 8.500 12l6.500 6.500", arrow: "M4 12h15M13 6l6 6-6 6", alert: "M12 3.500 2.500 20h19zM12 10v4.500M12 17.300v.1",
  shield: "M12 3 5 6v5c0 5 3 8 7 10 4-2 7-5 7-10V6z", goal: "M5 21V4M5 5h13l-3 4 3 4H5", list: "M4 6h16M4 12h16M4 18h16", split: "M4 5h16v14H4zM13 5v14", code: "M8 7l-5 5 5 5M16 7l5 5-5 5", key: "M8 15a4 4 0 1 0 0-.1M11 12l8-8M16 7l3 3", clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7v5l3.500 2",
  menu: "M4 5h16v14H4zM9.500 5v14", play: "M8 5l11 7-11 7z", chat: "M4 5h16v11H10l-5 4v-4H4z", out: "M8 5H5v14h14v-3M13 4h7v7M20 4l-9 9", database: "M4 6c0-1.700 3.600-3 8-3s8 1.300 8 3-3.600 3-8 3-8-1.300-8-3M4 6v12c0 1.700 3.600 3 8 3s8-1.300 8-3V6M4 12c0 1.700 3.600 3 8 3s8-1.300 8-3",
  sun: "M12 16.500a4.500 4.500 0 1 0 0-9 4.500 4.500 0 0 0 0 9M12 2.500v2M12 19.500v2M2.500 12h2M19.500 12h2M5.300 5.300l1.400 1.400M17.300 17.300l1.400 1.400M18.700 5.300l-1.400 1.400M6.700 17.300l-1.400 1.400", moon: "M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",
};
export const icon = (name, size = 18) => `<svg class="ico" viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
export const tag = (action) => `<span class="tag ${action}">${icon(action, 13)}${action}</span>`;
// Two or three letters instead of a company logo, so nothing is loaded from the internet.
const LETTERS = { RELIANCE: "RI", HDFCBANK: "HD", ICICIBANK: "IC", SBIN: "SBI", INFY: "IN", TCS: "TCS", ITC: "ITC", HINDUNILVR: "HU", LT: "LT", BHARTIARTL: "BA" };
export const mark = (code, big = "") => `<span class="mark ${big}" aria-hidden="true">${esc(LETTERS[code] ?? code.slice(0, 2))}</span>`;

// The tooltip. It follows the pointer and stays inside the window.
export function showTip(html, x, y) {
  const tip = $("tip");
  tip.innerHTML = html; tip.hidden = false;
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.transform = `translate(${Math.max(8, Math.min(innerWidth - w - 8, x + 16 + w > innerWidth ? x - w - 16 : x + 16))}px, ${Math.max(8, Math.min(innerHeight - h - 8, y - h / 2))}px)`;
}
export const hideTip = () => { $("tip").hidden = true; };
function tipFor(e) {
  const at = e.target.closest?.("[data-tip]");
  if (!at) return;
  const box = at.getBoundingClientRect();
  showTip(esc(at.dataset.tip), e.type === "focusin" ? box.right : e.clientX, e.type === "focusin" ? box.top + box.height / 2 : e.clientY);
}
document.addEventListener("pointermove", tipFor);
document.addEventListener("focusin", tipFor);
for (const name of ["pointerout", "focusout"]) document.addEventListener(name, (e) => e.target.closest?.("[data-tip]") && hideTip());

let gone;
export function toast(text) {
  const box = $("toast");
  box.innerHTML = `${icon("check", 16)}<span>${esc(text)}</span>`; box.classList.add("on");
  clearTimeout(gone); gone = setTimeout(() => box.classList.remove("on"), 2400);
}
