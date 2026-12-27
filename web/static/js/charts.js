// Draws prices and curves with TradingView Lightweight Charts. Colours come from the page's CSS.
import { day, money, number, percent, lakh } from "./ui.js";

const LC = window.LightweightCharts;
const live = new Set();
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

const look = () => ({
  layout: { background: { color: "transparent" }, textColor: css("--faint"), fontFamily: css("--font"), fontSize: 12 },
  grid: { vertLines: { visible: false }, horzLines: { color: css("--line") } },
  crosshair: { mode: LC.CrosshairMode.Magnet, vertLine: { color: css("--line-strong"), labelBackgroundColor: css("--soft") }, horzLine: { visible: false, labelVisible: false } },
});

function create(box, priceFormatter, extra = {}) {
  const chart = LC.createChart(box, {
    ...look(), autoSize: true,
    rightPriceScale: { borderVisible: false, scaleMargins: { top: 0.1, bottom: 0.08 } },
    timeScale: { borderColor: css("--line"), fixLeftEdge: true, fixRightEdge: true, ...extra.timeScale },
    handleScroll: { mouseWheel: false, vertTouchDrag: false, pressedMouseMove: extra.move ?? false, horzTouchDrag: extra.move ?? false },
    handleScale: { mouseWheel: false, axisPressedMouseMove: false, pinch: extra.move ?? false },
    localization: { priceFormatter, timeFormatter: (time) => typeof time === "string" ? day(time) : `${time.year}` },
  });
  const item = { chart, styles: [] };
  live.add(item);
  return {
    chart,
    style(apply) { item.styles.push(apply); apply(); },
    alive: () => live.has(item),
    remove() { if (live.delete(item)) chart.remove(); },
  };
}

document.addEventListener("themechange", () => {
  for (const { chart, styles } of live) {
    chart.applyOptions({ ...look(), timeScale: { borderColor: css("--line") } });
    styles.forEach((apply) => apply());
  }
});

// Arrow keys move the crosshair, so the values can be read without a mouse.
function withKeys(box, chart, alive, series, times, valueAt, show) {
  let place = null;
  box.tabIndex = 0;
  box.setAttribute("role", "group");
  box.addEventListener("keydown", (event) => {
    const move = { ArrowLeft: -1, ArrowRight: 1, PageUp: -20, PageDown: 20, Home: -Infinity, End: Infinity }[event.key];
    if (!move) return;
    event.preventDefault();
    event.stopPropagation();
    const all = times();
    place = Math.max(0, Math.min(all.length - 1, (place ?? all.length - 1) + move));
    chart.setCrosshairPosition(valueAt(place), all[place], series);
    show(all[place]);
  });
  box.addEventListener("blur", () => { if (!alive()) return; place = null; chart.clearCrosshairPosition(); show(null); });
}

// Growth and drawdown ------------------------------------------------------------------------
const LINES = {
  strategy: { color: "--accent", lineWidth: 2 },
  buy_and_hold: { color: "--ink", lineWidth: 1 },
  nifty: { color: "--faint", lineWidth: 1, lineStyle: 2 },
  experiment: { color: "--ink", lineWidth: 2 },
};
export const KEYS = { strategy: "", buy_and_hold: "ink", nifty: "grey", experiment: "ink" };

export function lines(box, series, field, onMove) {
  const isFall = field === "fall", format = isFall ? (v) => percent(v, 0) : lakh;
  const { chart, style, remove, alive } = create(box, format);
  const maps = {}, drawn = {};
  for (const item of [...series].reverse()) {   // our own line is drawn last, on top
    const { color, ...rest } = LINES[item.id];
    const line = chart.addSeries(LC.LineSeries, { ...rest, priceLineVisible: false, lastValueVisible: false, crosshairMarkerRadius: 4 });
    line.setData(item[field].map(([time, value]) => ({ time, value })));
    style(() => line.applyOptions({ color: css(color), crosshairMarkerBorderColor: css("--surface") }));
    drawn[item.id] = line;
    maps[item.id] = new Map(item[field]);
  }
  chart.timeScale().fitContent();
  const main = series[0];
  const show = (time) => onMove(time, Object.fromEntries(series.map((s) => [s.id, time ? maps[s.id].get(time) : s[field].at(-1)[1]])));
  chart.subscribeCrosshairMove((move) => show(move.time ?? null));
  withKeys(box, chart, alive, drawn[main.id], () => main[field].map(([time]) => time), (n) => main[field][n][1], show);
  show(null);
  return { chart, remove, alive };
}

// Two charts with the same dates show the same day under the pointer.
export function link(a, b) {
  for (const [from, to] of [[a, b], [b, a]]) {
    from.chart.timeScale().subscribeVisibleLogicalRangeChange((range) => range && to.alive() && to.chart.timeScale().setVisibleLogicalRange(range));
  }
}

// Candles, trades and stops ------------------------------------------------------------------
const bars = (rows) => rows.map(([time, open, high, low, close]) => ({ time, open, high, low, close }));

// Turns whole trades (V1 to V3) or single buys and sales (V4) into marks and stop lines.
export const tradeView = (trades) => ({
  paths: trades.map((trade) => trade.stops),
  marks: trades.flatMap((trade) => [{ time: trade.entry_date, buy: true },
    ...(trade.exit_reason === "open at end" ? [] : [{ time: trade.exit_date, text: percent(trade.return), won: trade.profit > 0 }])]),
});
export const fillView = (fills, path) => ({
  paths: path.length ? [path] : [],
  marks: fills.map((fill) => ({ time: fill.date, buy: fill.side === "buy", small: fill.reason === "place changed", text: fill.reason.startsWith("level broken") ? "half sold" : "" })),
});

function markers(marks, detailed) {
  return marks.map((mark) => ({
    time: mark.time, position: "belowBar", shape: mark.buy ? "arrowUp" : "arrowDown", size: detailed && !mark.small ? 1 : 0.6, text: detailed && mark.text || "",
    color: css(mark.buy ? "--accent" : detailed && mark.won != null ? mark.won ? "--gain" : "--loss" : "--ink"),   // colour only together with the signed number
  })).sort((a, b) => a.time < b.time ? -1 : a.time > b.time ? 1 : 0);
}

export function prices(box, { candles, view, averages = [], onMove, futureBars = 0, move = false }) {
  const { chart, style, remove, alive } = create(box, (v) => number(v, v < 100 ? 1 : 0), { move, timeScale: futureBars ? { fixRightEdge: false } : {} });
  const candle = chart.addSeries(LC.CandlestickSeries, { priceLineVisible: false, lastValueVisible: true });
  let rows = [], known = new Map(), pathLines = [], pathKey = "", shown = view, detailed = true, levels = [];
  // Hollow means the day closed higher, filled means lower, so the candles also work without colour.
  style(() => candle.applyOptions({ upColor: css("--surface"), downColor: css("--loss"), borderUpColor: css("--gain"), borderDownColor: css("--loss"), wickUpColor: css("--gain"), wickDownColor: css("--loss") }));
  style(() => pathLines.forEach((line) => line.applyOptions({ color: css("--soft") })));
  averages.forEach((average, n) => {
    const line = chart.addSeries(LC.LineSeries, { lineWidth: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
    line.setData(average.points.map(([time, value]) => ({ time, value })));
    style(() => line.applyOptions({ color: css(n ? "--ink" : "--accent") }));
  });
  const pins = LC.createSeriesMarkers(candle, []);
  const pin = () => pins.setMarkers(markers(shown.marks.filter((m) => m.time >= rows[0][0]), detailed));

  // Each trade gets its own stop line, so that no line joins two trades.
  function drawPaths(list) {
    const key = list.map((path) => path[0]?.[0] + path.length).join();
    if (key === pathKey) return;
    pathKey = key;
    pathLines.forEach((line) => chart.removeSeries(line));
    pathLines = list.map((path) => {
      const line = chart.addSeries(LC.LineSeries, { color: css("--soft"), lineWidth: 1, lineStyle: 2, lineType: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
      line.setData(path.filter(([time]) => time >= rows[0][0]).map(([time, value]) => ({ time, value })));
      return line;
    });
  }

  function draw(nextRows, nextView) {
    rows = nextRows;
    shown = nextView;
    known = new Map(shown.paths.flat());
    candle.setData(bars(rows));
    drawPaths(shown.paths.filter((path) => path.length && path.at(-1)[0] >= rows[0][0]));
    pin();
  }
  draw(candles, view);
  style(pin);

  const show = (time) => {
    const row = time ? rows.find(([when]) => when === time) : rows.at(-1);
    onMove?.(row, known.get(row?.[0]), !time);
  };
  chart.subscribeCrosshairMove((event) => show(event.time ?? null));
  withKeys(box, chart, alive, candle, () => rows.map(([time]) => time), (n) => rows[n][4], show);
  show(null);

  return {
    chart, remove, draw,
    range(count) {   // the last `count` sessions, or everything
      const from = count ? Math.max(0, rows.length - count) : 0;
      detailed = rows.length - from <= 260 && box.clientWidth > 520 || rows.length - from <= 130;
      pin();
      chart.timeScale().setVisibleLogicalRange({ from: from - 0.5, to: rows.length - 0.5 + (futureBars || (box.clientWidth < 520 ? 8 : 2)) });
    },
    fit: () => chart.timeScale().setVisibleLogicalRange({ from: -0.5, to: rows.length + 3 }),
    lines(items) {   // horizontal levels, such as a planned entry and stop
      levels.forEach((line) => candle.removePriceLine(line));
      levels = items.map(({ name, price }) => candle.createPriceLine({ price, title: name, color: css("--soft"), lineWidth: 1, lineStyle: 2, axisLabelVisible: true }));
    },
    axis: () => chart.priceScale("right").width(),
    edge: () => alive() ? chart.timeScale().timeToCoordinate(rows.at(-1)[0]) : null,   // where the known past ends
  };
}

export const ohlc = (row) => row ? ["Open", "High", "Low", "Close"].map((name, n) => [name, money(row[n + 1], 2)]) : [];
