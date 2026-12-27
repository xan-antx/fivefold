// Starts the page: menu, version switch, theme, and moving between screens without a reload.
import { bones, get, html, icon, placeTip, problem, put, setGlossary } from "./ui.js";

const SCREENS = [
  { path: "/", icon: "calendar-days", long: "Today", short: "Today", file: "today" },
  { path: "/stock", icon: "chart-candlestick", long: "Stocks", short: "Stocks", file: "stock" },
  { path: "/time-machine", icon: "history", long: "Time Machine", short: "Time", file: "timemachine" },
  { path: "/performance", icon: "chart-line", long: "Performance", short: "Results", file: "performance" },
  { path: "/lab", icon: "flask-conical", long: "Factor Lab", short: "Lab", file: "lab" },
  { path: "/trust", icon: "shield-check", long: "Trust Centre", short: "Trust", file: "trust" },
];
const main = document.getElementById("main"), nav = document.getElementById("nav"), sheet = document.getElementById("sheet");
const store = { get: (key) => { try { return localStorage.getItem(key); } catch { return null; } }, set: (key, value) => { try { localStorage.setItem(key, value); } catch { /* storage is off */ } } };
let site, version, visit = 0, leave = null;

put(nav, SCREENS.map((s) => html`<a href="${s.path}" data-link>${icon(s.icon)}<span class="long">${s.long}</span><span class="short">${s.short}</span></a>`));

function findScreen() {
  const path = location.pathname.replace(/\/+$/, "") || "/";
  return SCREENS.find((s) => s.path !== "/" && (path === s.path || path.startsWith(`${s.path}/`))) || (path === "/" ? SCREENS[0] : null);
}

async function show({ focus = true } = {}) {
  const mine = ++visit, screen = findScreen();
  leave?.();
  leave = null;
  if (sheet.open) sheet.close();
  for (const link of nav.children) link.toggleAttribute("aria-current", link.getAttribute("href") === screen?.path);
  nav.querySelector("[aria-current]")?.setAttribute("aria-current", "page");
  document.title = `${screen ? screen.long : "Not found"} · Fivefold`;
  if (!screen) {
    put(main, problem("There is no page at this address.", html`<a class="button" href="/" data-link>Go to Today</a>`));
    return;
  }
  put(main, html`<p class="sr">Loading</p>${bones(48, 24, 160, 320)}`);
  if (focus) { scrollTo(0, 0); main.focus({ preventScroll: true }); }
  try {
    const { render } = await import(`./screens/${screen.file}.js`);
    const context = { site, version, info: site.versions.find((v) => v.id === version), query: new URLSearchParams(location.search), go, still: () => mine === visit };
    const cleanup = await render(main, context);
    if (mine === visit) { leave = cleanup || null; main.firstElementChild?.classList.add("fade"); } else cleanup?.();
  } catch (error) {
    if (mine !== visit) return;
    console.warn(error.message);
    put(main, problem(error.message, screen.file === "stock" ? html`<a class="button" href="/stock" data-link>Show another stock</a>` : null));
  }
}

function go(path) { history.pushState(null, "", path); show(); }

document.addEventListener("click", (event) => {
  if (event.target.closest("[data-retry]")) return show();
  const link = event.target.closest("a[data-link]");
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.button) return;
  event.preventDefault();
  go(link.getAttribute("href"));
});
addEventListener("popstate", () => show());

// Version and theme --------------------------------------------------------------------------
const versions = document.getElementById("versions");
function drawVersions() {
  put(versions, site.versions.map((v) => html`<button type="button" data-id="${v.id}" aria-pressed="${v.id === version}" aria-label="Rules version ${v.name}">${v.name}</button>`));
  document.getElementById("version-note").textContent = site.versions.find((v) => v.id === version).summary;
}
versions.addEventListener("click", (event) => {
  const id = event.target.closest("button")?.dataset.id;
  if (!id || id === version) return;
  version = id;
  store.set("fivefold-version", id);
  drawVersions();
  versions.querySelector("[aria-pressed=true]").focus();
  show({ focus: false });
});

const themeButton = document.getElementById("theme");
function drawTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  put(themeButton, icon(next === "light" ? "sun" : "moon"));
  themeButton.setAttribute("aria-label", `Switch to the ${next} theme`);
}
themeButton.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  store.set("fivefold-theme", next);
  drawTheme();
  document.dispatchEvent(new Event("themechange"));
});

sheet.addEventListener("click", (event) => (event.target === sheet || event.target.closest("[data-close]")) && sheet.close());
sheet.addEventListener("close", () => placeTip(document.body));

async function start() {
  drawTheme();
  put(main, bones(48, 24, 160, 320));
  try {
    site = await get("site");
  } catch (error) {
    put(main, problem(error.message, html`<button type="button" class="button" id="again">Try again</button>`));
    document.getElementById("again").addEventListener("click", start);
    return;
  }
  setGlossary(site.glossary);
  const saved = store.get("fivefold-version");
  version = site.versions.some((v) => v.id === saved) ? saved : site.versions[0].id;
  drawVersions();
  show({ focus: false });
}
start();
