// Factor Lab: change the rules on 2016-2023 only and compare with the frozen rules.
import { KEYS, lines } from "../charts.js";
import { day, fall, gainPercent, get, html, icon, money, number, percent, problem, put, say, share, term } from "../ui.js";

const SHOW = { percent: (v) => gainPercent(v), fall, ratio: (v) => number(v, 2), count: (v) => number(v), share: (v) => share(v) };
const CHANGE = { percent: (v) => `${number(v * 100, 1, true)} points`, fall: (v) => `${number(-v * 100, 1, true)} points`, ratio: (v) => number(v, 2, true), count: (v) => number(v, 0, true), share: (v) => `${number(v * 100, 0, true)} points` };
const step = (slider, value) => number(value, slider.step % 1 ? 1 : 0, slider.min < 0);

export async function render(main, { version, info, still }) {
  const setup = await get("lab", { version });
  if (!still()) return;
  const start = { active: setup.factors.map((f) => f.id), ...Object.fromEntries(setup.sliders.map((s) => [s.id, s.value])) };
  let chart = null, wait = null, turn = 0;
  put(main, html`<div>
    <header class="head tool"><h1>Factor Lab</h1><p class="lede">Switch factors off or move a limit, and see what would have happened.</p></header>
    <p class="banner">${icon("flask-conical")}<span><b>Experiment, 2016 to 2023 only.</b> It never changes the frozen rules and never touches 2024 or later. Choosing the best-looking setting here would only fit the past.</span></p>
    <div class="lab">
      <form class="panel lab-form" id="form" aria-label="Rules to try">
        <fieldset><legend>Factors that vote</legend>${setup.factors.map((f) => html`<label class="switch"><input type="checkbox" role="switch" name="active" value="${f.id}" checked><span class="switch-track" aria-hidden="true"></span><span>${f.name}<small>${f.own ? "about the stock" : "about the market"}</small></span></label>`)}</fieldset>
        <fieldset><legend>Limits</legend>${setup.sliders.map((s) => html`<label class="slider"><span>${s.id === "stop" ? term("ATR", s.name) : s.name}</span><output id="out-${s.id}">${step(s, s.value)}</output>
          <input type="range" name="${s.id}" min="${s.min}" max="${s.max}" step="${s.step}" value="${s.value}"><small>Frozen rule: ${step(s, s.value)}</small></label>`)}</fieldset>
        <button type="reset" class="button">${icon("rotate-ccw")}Back to the frozen rules</button>
      </form>
      <div id="result" class="lab-result"></div>
    </div></div>`);
  const form = document.getElementById("form"), result = document.getElementById("result");

  function read() {
    const data = new FormData(form);
    return { active: data.getAll("active"), ...Object.fromEntries(setup.sliders.map((s) => [s.id, Number(data.get(s.id))])) };
  }
  async function run() {
    const mine = ++turn;
    result.classList.add("busy");
    try {
      const d = await get("lab", { version }, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(read()) });
      if (mine !== turn || !still()) return;
      chart?.remove();
      const total = d.rows[0];
      put(result, html`<div>
        <p class="answer">${d.changed ? html`${gainPercent(total.after)} instead of ${gainPercent(total.before)}` : html`The frozen rules made ${gainPercent(total.before)}`}</p>
        <p class="note">${info.name}, ${day(setup.period[0])} to ${day(setup.period[1])}. Holding the same stocks made ${gainPercent(d.held)}.</p>
        <table class="table lab-table"><thead><tr><th scope="col"><span class="sr">Measure</span></th><th scope="col">Before</th><th scope="col">After</th><th scope="col">Change</th></tr></thead>
          <tbody>${d.rows.map((r) => html`<tr><th scope="row">${r.id === "calmar" ? term("Calmar") : r.id === "max_drawdown" ? term("Maximum drawdown") : r.name}</th><td>${SHOW[r.kind](r.before)}</td><td><b>${SHOW[r.kind](r.after)}</b></td><td>${r.change == null || !d.changed ? "none" : CHANGE[r.kind](r.change)}</td></tr>`)}</tbody></table>
        <div class="chart section"><div class="chart-top"><h2>Growth of the same starting money</h2><p class="legend" id="lab-legend"></p></div>
          <div class="chart-box" style="--h:300px" aria-label="Growth with the frozen rules and with the experiment. Use the arrow keys to read values."></div></div>
        <div class="scroll" tabindex="0" role="region" aria-label="Return in each year"><table class="table lab-years"><thead><tr><th scope="col">Year</th>${d.years.map((y) => html`<th scope="col">${y.year}</th>`)}</tr></thead><tbody>
          <tr><th scope="row">Before</th>${d.years.map((y) => html`<td>${gainPercent(y.before)}</td>`)}</tr><tr><th scope="row">After</th>${d.years.map((y) => html`<td>${gainPercent(y.after)}</td>`)}</tr></tbody></table></div></div>`);
      const series = d.changed ? d.series : d.series.slice(0, 1);
      chart = lines(result.querySelector(".chart-box"), series, "growth", (time, v) => put(document.getElementById("lab-legend"), html`<span><b>${time ? day(time) : "Last day"}</b></span>${series.map((s) =>
        html`<span><i class="key ${KEYS[s.id]}"></i>${s.name} <b>${v[s.id] == null ? "n/a" : money(v[s.id])}</b></span>`)}`));
      say(d.changed ? `Experiment: ${percent(total.after)} instead of ${percent(total.before)}` : "Frozen rules");
    } catch (error) {
      if (mine !== turn || !still()) return;
      chart?.remove();
      chart = null;
      put(result, problem(error.message, html`<span></span>`));
    } finally {
      if (mine === turn) result.classList.remove("busy");
    }
  }
  const later = () => { clearTimeout(wait); wait = setTimeout(run, 250); };
  form.addEventListener("submit", (event) => event.preventDefault());
  form.addEventListener("input", () => {
    for (const s of setup.sliders) document.getElementById(`out-${s.id}`).textContent = step(s, Number(form.elements[s.id].value));
    later();
  });
  form.addEventListener("reset", () => setTimeout(() => {
    for (const s of setup.sliders) document.getElementById(`out-${s.id}`).textContent = step(s, start[s.id]);
    run();
  }));
  await run();
  return () => { clearTimeout(wait); turn++; chart?.remove(); };
}
