// Small helpers for drawing: safe HTML, number formats, icons, votes, tooltips and page states.
// Nothing here calculates a result. Every number arrives finished from Python.

class Safe { constructor(text) { this.text = text; } toString() { return this.text; } }
const escape = (text) => String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const flat = (value) => Array.isArray(value) ? value.map(flat).join("") : value instanceof Safe ? value.text : value == null || value === false ? "" : escape(value);

// html`<b>${value}</b>` escapes every value, unless it was made by html`` itself.
export const html = (parts, ...values) => new Safe(parts.reduce((out, part, n) => out + flat(values[n - 1]) + part));
export const put = (element, content) => { element.innerHTML = flat(content); return element; };

// Numbers ------------------------------------------------------------------------------------
const MINUS = "\u2212";
const fixed = (digits) => new Intl.NumberFormat("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const formats = [0, 1, 2].map(fixed);
const sign = (value, signed, digits) => {
  const small = Math.abs(value) < 0.5 / 10 ** digits;   // never show "-0.0%"
  return small ? "" : value < 0 ? MINUS : signed ? "+" : "";
};
export const number = (value, digits = 0, signed = false) => value == null ? "n/a" : sign(value, signed, digits) + formats[digits].format(Math.abs(value));
export const money = (value, digits = 0, signed = false) => value == null ? "n/a" : `${sign(value, signed, digits)}₹${formats[digits].format(Math.abs(value))}`;
export const percent = (value, digits = 1, signed = true) => value == null ? "n/a" : `${sign(value * 100, signed, digits)}${formats[digits].format(Math.abs(value * 100))}%`;
export const share = (value, digits = 0) => percent(value, digits, false);
export const fall = (value) => value == null ? "n/a" : percent(-Math.abs(value));
export const lakh = (value) => `₹${formats[1].format(value / 1e5)}L`;

const side = (value, text) => /[1-9]/.test(text) ? (value > 0 ? "gain" : "loss") : "";
export const colored = (value, text) => html`<span class="num ${side(value, text)}">${text}</span>`;
export const gainPercent = (value, digits = 1) => value == null ? "n/a" : colored(value, percent(value, digits));
export const gainMoney = (value) => value == null ? "n/a" : colored(value, money(value, 0, true));

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const LONG = new Intl.DateTimeFormat("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
export const day = (text) => { const [year, month, date] = text.split("-").map(Number); return `${date} ${MONTHS[month - 1]} ${year}`; };
export const longDay = (text) => LONG.format(new Date(`${text}T00:00Z`));
export const plural = (count, word) => `${number(count)} ${word}${count === 1 ? "" : "s"}`;

// Pieces -------------------------------------------------------------------------------------
export const icon = (name) => html`<svg class="icon" aria-hidden="true"><use href="/static/vendor/icons.svg#${name}"/></svg>`;
export const chip = (action) => html`<span class="chip ${action.toLowerCase().replace(" ", "-")}">${action[0] + action.slice(1).toLowerCase()}</span>`;
export const tag = (text) => html`<span class="chip tag ${text === "Main test" ? "counts" : ""}">${text}</span>`;

const WORDS = { "helped": "check", "weak": "minus", "did not help": "x" };
export const word = (text) => html`<span class="word">${icon(WORDS[text])}${text[0].toUpperCase() + text.slice(1)}</span>`;
export const passed = (ok) => html`<span class="word">${icon(ok ? "check" : "circle-alert")}${ok ? "Pass" : "Fail"}</span>`;

const EDGES = { "noticeable": "check", "weak": "minus", "no clear edge": "minus", "too few cases": "circle-alert" };
export const edge = (text) => html`<span class="word">${icon(EDGES[text])}${text[0].toUpperCase() + text.slice(1)}</span>`;

const SHORT = { "Relative strength": "Strength", "Crowd Panic": "Panic" };
const signed = (vote) => vote > 0 ? "+1" : vote < 0 ? `${MINUS}1` : "0";
const bar = (vote) => html`<span class="bar ${vote > 0 ? "up" : vote < 0 ? "down" : "zero"}"></span>`;
const spoken = (votes) => "Votes: " + votes.map((v) => `${v.factor} ${v.vote > 0 ? "plus 1" : v.vote < 0 ? "minus 1" : "0"}`).join(", ");
export const votes = (rows) => html`<div class="votes" style="--n:${rows.length}" role="img" aria-label="${spoken(rows)}">${rows.map((v) => html`<span class="vote" title="${v.reason}">${bar(v.vote)}<b>${signed(v.vote)}</b><span>${SHORT[v.factor] || v.factor}</span></span>`)}</div>`;
export const votesSmall = (rows) => html`<div class="votes small" style="--n:${rows.length}" role="img" aria-label="${spoken(rows)}">${rows.map((v) => bar(v.vote))}</div>`;
export const voteText = signed;
export const voteBar = bar;

export const segments = (label, items, active) => html`<div class="segments" role="group" aria-label="${label}">${items.map(([id, name]) =>
  html`<button type="button" data-id="${id}" aria-pressed="${id === active}">${name}</button>`)}</div>`;
export function onSegment(group, act) {
  group.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-id]");
    if (!button) return;
    for (const other of group.querySelectorAll("button")) other.setAttribute("aria-pressed", other === button);
    act(button.dataset.id);
  });
}

// Finance terms ------------------------------------------------------------------------------
let glossary = {};
export const setGlossary = (words) => { glossary = words; };
export const term = (name, text = name) => glossary[name] ? html`<button type="button" class="term" data-term="${name}">${text}</button>` : text;

const tip = document.getElementById("tip");
let owner = null;
function showTip(target) {
  owner = target;
  tip.textContent = glossary[target.dataset.term];
  tip.hidden = false;
  target.setAttribute("aria-describedby", "tip");
  const box = target.getBoundingClientRect(), size = tip.getBoundingClientRect();
  tip.style.left = `${Math.max(12, Math.min(innerWidth - size.width - 12, box.left))}px`;
  tip.style.top = `${box.top - size.height - 8 > 8 ? box.top - size.height - 8 : box.bottom + 8}px`;
}
function hideTip() {
  owner?.removeAttribute("aria-describedby");
  owner = null;
  tip.hidden = true;
}
const termOf = (event) => event.target.closest?.("[data-term]");
document.addEventListener("pointerover", (event) => termOf(event) ? showTip(termOf(event)) : owner && event.pointerType === "mouse" && hideTip());
document.addEventListener("focusin", (event) => termOf(event) ? showTip(termOf(event)) : hideTip());
document.addEventListener("click", (event) => termOf(event) ? showTip(termOf(event)) : hideTip());
document.addEventListener("keydown", (event) => event.key === "Escape" && hideTip());
addEventListener("scroll", hideTip, { passive: true, capture: true });
// A tooltip inside a dialog must live inside it, or the dialog would cover it.
export const placeTip = (parent) => { hideTip(); parent.append(tip); };

// States -------------------------------------------------------------------------------------
export const bones = (...heights) => html`<div aria-hidden="true" style="display:grid;gap:20px">${heights.map((h) => html`<div class="bone" style="height:${h}px"></div>`)}</div>`;
export const problem = (message, action) => html`<div class="state" role="alert">${icon("circle-alert")}<h2>This could not be shown</h2><p>${message}</p>${action || html`<button type="button" class="button" data-retry>Try again</button>`}</div>`;
export const empty = (title, message) => html`<div class="state">${icon("search")}<h3>${title}</h3><p class="note">${message}</p></div>`;
export const say = (text) => { document.getElementById("live").textContent = text; };

// Python answers -----------------------------------------------------------------------------
export async function get(path, params = {}, options = {}) {
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => value != null));
  let answer;
  try {
    answer = await fetch(`/api/${path}${query.size ? `?${query}` : ""}`, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("The Fivefold program is not answering. Check that “python run.py app” is still running.");
  }
  const body = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(body.error || "The answer could not be read.");
  return body;
}
