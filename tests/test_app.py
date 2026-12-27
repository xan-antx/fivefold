"""Checks every page and answer of the website, and compares the numbers it sends with the files in results/."""
import csv
import json
import re

import pandas as pd
import pytest

from fivefold.config import RESULTS, ROOT
from web import replay
from web.server import app
from web.settings import SITE

RUNS = list(SITE["runs"])
DATE = re.compile(r"\d{4}-\d\d-\d\d")


@pytest.fixture(scope="module")
def client():
    if not (RESULTS / "proofs.json").exists():
        pytest.skip("run backtest and proofs first")
    return app.test_client()


def get(client, path, status=200):
    answer = client.get(path)
    assert answer.status_code == status, answer.get_data(as_text=True)[:300]
    return answer.get_json()


def saved(run, name):
    """Reads a results file directly, without the website's own code."""
    path = RESULTS / SITE["runs"][run]["folder"] / name
    return json.loads(path.read_text(encoding="utf-8")) if name.endswith("json") else list(csv.DictReader(path.open(encoding="utf-8")))


# Pages and files ------------------------------------------------------------------------------
@pytest.mark.parametrize("path", ["/", "/stock", "/stock/RELIANCE", "/time-machine", "/performance", "/lab", "/trust"])
def test_every_page_opens(client, path):
    answer = client.get(path)
    assert answer.status_code == 200 and b"/static/js/app.js" in answer.data


def test_unknown_page_is_not_found(client):
    assert client.get("/nowhere").status_code == 404


def test_every_linked_file_is_stored_here(client):
    """The site must work offline, so the page and styles may not load anything from the internet."""
    page = client.get("/").get_data(as_text=True)
    for link in re.findall(r'(?:src|href)="(/static/[^"]+)"', page):
        assert client.get(link).status_code == 200, link
    assert not re.findall(r'(?:src|<link[^>]*href)="https?:', page)
    for path in (ROOT / "web" / "static").rglob("*"):
        if path.suffix in (".css", ".js") and "vendor" not in path.parts:
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"""(url\(|from |import\(?|fetch\()\s*["'`]?https?:""", text), path.name


def test_licences_and_attribution_are_shipped(client):
    page = client.get("/").get_data(as_text=True)
    assert "https://www.tradingview.com/" in page
    for name in ("vendor/LICENSE-lightweight-charts.txt", "vendor/NOTICE-lightweight-charts.txt", "vendor/LICENSE-lucide.txt",
                 "fonts/LICENSE-Geist.txt", "fonts/LICENSE-Schibsted-Grotesk.txt"):
        assert client.get(f"/static/{name}").status_code == 200


# Wrong questions get a clear answer --------------------------------------------------------------
@pytest.mark.parametrize("path, status", [
    ("/api/today?version=v9", 404), ("/api/stock/NOPE", 404), ("/api/stock/TITAN?version=v1", 404), ("/api/performance/none", 404),
    ("/api/trade/v2_fresh/99999", 404), ("/api/moment", 400), ("/api/moment?date=1-1-2020", 400), ("/api/moment?date=2020-03-02&stock=NOPE", 404),
    ("/api/nothing", 404)])
def test_wrong_questions(client, path, status):
    assert len(get(client, path, status)["error"]) > 10


# Numbers match the files -------------------------------------------------------------------------
@pytest.mark.parametrize("run", RUNS)
def test_performance_matches_its_files(client, run):
    shown, metrics, trades = get(client, f"/api/performance/{run}"), saved(run, "metrics.json"), saved(run, "trades.csv")
    for row, who in zip(shown["comparison"], ("strategy", "buy_and_hold", "nifty")):
        for key in ("final_equity", "total_return", "yearly_return", "max_drawdown", "calmar"):
            assert row[key] == pytest.approx(metrics[who][key], abs=1e-12)
    ours = metrics["strategy"]
    assert shown["stats"]["costs"] == pytest.approx(ours["fees"] + ours["slippage"])
    assert [row["hit"] for row in shown["targets"]] == [ours["months_target_hit"], ours["years_target_hit"], ours["months_below_loss_limit"]]
    assert len(shown["trades"]) == len(trades) == ours["trades"]
    for row, trade in zip(shown["trades"], trades):
        assert (row["stock"], row["entry_date"], row["exit_date"]) == (trade["stock"], trade["entry_date"], trade["exit_date"])
        assert row["profit"] == pytest.approx(float(trade["profit"]))


@pytest.mark.parametrize("run", RUNS)
def test_months_and_years_multiply_to_the_total(client, run):
    shown = get(client, f"/api/performance/{run}")
    months = years = 1.0
    for year in shown["months"]:
        years *= 1 + year["total"]["value"]
        for month in filter(None, year["months"]):
            months *= 1 + month["value"]
    total = 1 + saved(run, "metrics.json")["strategy"]["total_return"]
    assert months == pytest.approx(total) and years == pytest.approx(total)
    assert sum(row["profit"] for row in shown["years"]) == pytest.approx(shown["stats"]["profit"])


def test_comparison_of_versions_matches_the_files(client):
    for row in get(client, "/api/compare")["rows"]:
        for side in filter(None, (row["v1"], row["v2"])):
            assert side["total_return"] == saved(side["run"], "metrics.json")["strategy"]["total_return"]


# The live replay is the same strategy as the saved tests ------------------------------------------
@pytest.mark.parametrize("run", RUNS)
def test_replay_gives_the_saved_trades(run):
    setup = SITE["runs"][run]
    end = replay.config_for(setup["version"], setup["group"])["periods"][setup["period"]][1]
    result = replay.run_until(setup["version"], setup["group"], setup["period"], pd.Timestamp(end)).result
    trades = saved(run, "trades.csv")
    assert len(result.trades) == len(trades)
    assert result.trades["profit"].tolist() == pytest.approx([float(trade["profit"]) for trade in trades])


def test_drawn_stops_end_at_the_saved_stops(client):
    """The stop lines are rebuilt from the rules, so each one must end exactly at the stop in the trade log."""
    checked = 0
    for version, stock in (("v2", "RELIANCE"), ("v2", "TITAN"), ("v1", "HDFCBANK")):
        for trade in get(client, f"/api/stock/{stock}?version={version}")["trades"]:
            first, last = trade["stops"][0][1], trade["stops"][-1][1]
            assert first == pytest.approx(trade["first_stop"])
            if trade["exit_reason"] == "stop":
                assert last == pytest.approx(trade["last_stop"])
                checked += 1
    assert checked > 50


# Time Machine --------------------------------------------------------------------------------------
@pytest.mark.parametrize("path", ["date=2020-03-13&stock=HDFCBANK", "date=2024-10-01&stock=HINDUNILVR&version=v1",
                                  "date=2026-01-16&stock=TITAN&group=fresh", "date=2016-01-01&stock=ITC"])
def test_the_future_is_not_in_the_answer(client, path):
    view = get(client, f"/api/moment?{path}")
    view["moves"].pop("last")  # the last day of the saved calendar, needed by the date box. It holds no price
    assert view["candles"][-1][0] <= view["date"]
    assert max(DATE.findall(json.dumps(view))) == view["date"]


def test_steps_and_market_holidays(client):
    holiday = get(client, "/api/moment?date=2024-10-02&stock=ITC")
    assert holiday["date"] == "2024-10-01"
    assert get(client, "/api/moment?date=2024-10-01&stock=ITC&step=1")["date"] == "2024-10-03"
    assert get(client, "/api/moment?date=2024-10-01&stock=ITC&step=-1")["date"] == "2024-09-30"


def test_reveal_shows_the_trade_and_what_went_wrong(client):
    answer = get(client, "/api/reveal?date=2024-10-01&stock=HINDUNILVR&version=v1")
    assert answer["trade"]["profit"] == pytest.approx(-13601.06, abs=0.01)
    assert answer["story"][0].startswith("Rules followed: yes")
    assert get(client, "/api/reveal?date=2024-10-01&stock=RELIANCE&version=v1")["trade"] is None


# Today, Factor Lab and Trust Centre ----------------------------------------------------------------
@pytest.mark.parametrize("version", SITE["versions"])
def test_today_cards(client, version):
    view = get(client, f"/api/today?version={version}")
    assert len(view["cards"]) == 10 and sum(view["count"].values()) == 10
    for card in view["cards"]:
        assert len(card["votes"]) == 5 and card["short"]
        if card["action"] in ("BUY", "HOLD", "SELL"):
            assert card["target"] > card["entry"] and card["shares"] > 0


def test_lab_uses_only_the_old_years_and_starts_at_the_frozen_rules(client):
    for version, folder in (("v1", ""), ("v2", "v2/")):
        answer = client.post(f"/api/lab?version={version}", json={}).get_json()
        proofs = json.loads((RESULTS / f"{folder}proofs.json").read_text(encoding="utf-8"))
        assert answer["rows"][0]["before"] == answer["rows"][0]["after"] == pytest.approx(proofs["factor_removal"][0]["total_return"])
        assert not answer["changed"] and answer["series"][0]["growth"][-1][0] < "2024"


def test_lab_refuses_bad_settings(client):
    for body in ({"active": ["fear"]}, {"active": ["magic"]}, {"stop": 99}, {"buy": "x"}, {"active": "trend"}):
        assert client.post("/api/lab", json=body).status_code == 400
    assert client.post("/api/lab", data="no json").status_code == 400


def test_lab_change_matches_the_factor_removal_proof(client):
    proofs = json.loads((RESULTS / "v2" / "proofs.json").read_text(encoding="utf-8"))
    without = next(row for row in proofs["factor_removal"] if row["removed"] == "strength")
    answer = client.post("/api/lab?version=v2", json={"active": ["trend", "delivery", "fear", "panic"]}).get_json()
    assert answer["rows"][0]["after"] == pytest.approx(without["total_return"])


@pytest.mark.parametrize("version", SITE["versions"])
def test_trust_centre_shows_all_six_proofs(client, version):
    view = get(client, f"/api/trust?version={version}")
    assert all(isinstance(view[name]["passed"], bool) for name in ("leak", "checks", "frozen"))
    for name in ("factors", "luck", "costs", "refused"):
        assert view[name]["word"] in ("helped", "weak", "did not help") and view[name]["sentence"]
    metrics = saved(SITE["versions"][version]["headline_run"], "metrics.json")
    assert view["result"]["ours"]["total_return"] == metrics["strategy"]["total_return"]


def test_bad_results_are_said_plainly(client):
    assert "V2 lost 2.0%" in get(client, "/api/trust?version=v2")["result"]["sentence"]
    luck = get(client, "/api/trust?version=v2")["luck"]
    assert luck["word"] == "did not help"
    assert [round(row["percentile"]["calmar"], 3) for row in luck["rows"]] == [0.881, 0.235, 0.129, 0.924]
    assert get(client, "/api/trust?version=v1")["factors"]["word"] == "did not help"
