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
function withKeys(box, chart, series, times, valueAt, show) {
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
  box.addEventListener("blur", () => { place = null; chart.clearCrosshairPosition(); show(null); });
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
  const { chart, style, remove } = create(box, format);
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
  withKeys(box, chart, drawn[main.id], () => main[field].map(([time]) => time), (n) => main[field][n][1], show);
  show(null);
  return { chart, remove };
}

// Two charts with the same dates show the same day under the pointer.
export function link(a, b) {
  for (const [from, to] of [[a, b], [b, a]]) {
    from.chart.timeScale().subscribeVisibleLogicalRangeChange((range) => range && to.chart.timeScale().setVisibleLogicalRange(range));
  }
}

// Candles, trades and stops ------------------------------------------------------------------
const bars = (rows) => rows.map(([time, open, high, low, close]) => ({ time, open, high, low, close }));

function markers(trades, detailed) {
  const list = [];
  for (const trade of trades) {
    const won = trade.profit > 0;
    list.push({ time: trade.entry_date, position: "belowBar", shape: "arrowUp", color: css("--accent"), size: detailed ? 1 : 0.6 });
    if (trade.exit_reason !== "open at end") {
      list.push({ time: trade.exit_date, position: "belowBar", shape: "arrowDown", size: detailed ? 1 : 0.6, text: detailed ? percent(trade.return) : "",
        color: detailed ? css(won ? "--gain" : "--loss") : css("--ink") });   // colour only together with the signed number
    }
  }
  return list.sort((a, b) => a.time < b.time ? -1 : a.time > b.time ? 1 : 0);
}

export function prices(box, { candles, trades, onMove, futureBars = 0, move = false }) {
  const { chart, style, remove } = create(box, (v) => number(v, v < 100 ? 1 : 0), { move, timeScale: futureBars ? { fixRightEdge: false } : {} });
  const candle = chart.addSeries(LC.CandlestickSeries, { priceLineVisible: false, lastValueVisible: true });
  let rows = [], stops = new Map(), stopLines = [], stopKey = "", shown = trades, detailed = true, levels = [];
  // Hollow means the day closed higher, filled means lower, so the candles also work without colour.
  style(() => candle.applyOptions({ upColor: css("--surface"), downColor: css("--loss"), borderUpColor: css("--gain"), borderDownColor: css("--loss"), wickUpColor: css("--gain"), wickDownColor: css("--loss") }));
  style(() => stopLines.forEach((line) => line.applyOptions({ color: css("--soft") })));
  const pins = LC.createSeriesMarkers(candle, []);

  // Each trade gets its own stop line, so that no line joins two trades.
  function drawStops(list) {
    const key = list.map((trade) => trade.entry_date + trade.stops.length).join();
    if (key === stopKey) return;
    stopKey = key;
    stopLines.forEach((line) => chart.removeSeries(line));
    stopLines = list.map((trade) => {
      const line = chart.addSeries(LC.LineSeries, { color: css("--soft"), lineWidth: 1, lineStyle: 2, lineType: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
      line.setData(trade.stops.filter(([time]) => time >= rows[0][0]).map(([time, value]) => ({ time, value })));
      return line;
    });
  }

  function draw(nextRows, nextTrades) {
    rows = nextRows;
    shown = nextTrades;
    stops = new Map(shown.flatMap((trade) => trade.stops));
    candle.setData(bars(rows));
    drawStops(shown.filter((trade) => trade.exit_date >= rows[0][0]));
    pins.setMarkers(markers(shown.filter((t) => t.entry_date >= rows[0][0]), detailed));
  }
  draw(candles, trades);
  style(() => pins.setMarkers(markers(shown.filter((t) => t.entry_date >= rows[0][0]), detailed)));

  const show = (time) => {
    const row = time ? rows.find(([when]) => when === time) : rows.at(-1);
    onMove?.(row, stops.get(row?.[0]), !time);
  };
  chart.subscribeCrosshairMove((event) => show(event.time ?? null));
  withKeys(box, chart, candle, () => rows.map(([time]) => time), (n) => rows[n][4], show);
  show(null);

  return {
    chart, remove, draw,
    range(count) {   // the last `count` sessions, or everything
      const from = count ? Math.max(0, rows.length - count) : 0;
      detailed = rows.length - from <= 260 && box.clientWidth > 520 || rows.length - from <= 130;
      pins.setMarkers(markers(shown.filter((t) => t.entry_date >= rows[0][0]), detailed));
      chart.timeScale().setVisibleLogicalRange({ from: from - 0.5, to: rows.length - 0.5 + (futureBars || 1) });
    },
    fit: () => chart.timeScale().setVisibleLogicalRange({ from: -0.5, to: rows.length + 3 }),
    lines(items) {   // horizontal levels, such as a planned entry and stop
      levels.forEach((line) => candle.removePriceLine(line));
      levels = items.map(({ name, price }) => candle.createPriceLine({ price, title: name, color: css("--soft"), lineWidth: 1, lineStyle: 2, axisLabelVisible: true }));
    },
    axis: () => chart.priceScale("right").width(),
    edge: () => chart.timeScale().timeToCoordinate(rows.at(-1)[0]),   // where the known past ends
  };
}

export const ohlc = (row) => row ? ["Open", "High", "Low", "Close"].map((name, n) => [name, money(row[n + 1], 2)]) : [];
