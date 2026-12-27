"""The website must show only real numbers, one product, and nothing from after a review day."""
import json
import re

import pytest

from fivefold.config import ROOT
from website import server

STATIC = ROOT / "website" / "static"


def ask(address):
    status, _, body = server.answer(address)
    def not_allowed(word):
        raise AssertionError(f"{word} is not valid JSON, a browser would refuse the page")
    return status, json.loads(body, parse_constant=not_allowed)


def test_every_company_page_answers():
    status, home = ask("/api/coverage")
    assert status == 200 and len(home["companies"]) == 10
    for row in home["companies"]:
        assert ask(f"/api/company?symbol={row['symbol']}")[0] == 200


def test_a_review_contains_nothing_after_its_day():
    status, page = ask("/api/review?date=2020-02-27&symbol=HDFCBANK")
    dates = re.findall(r"20\d\d-\d\d-\d\d", json.dumps(page))
    assert status == 200 and max(dates) == "2020-02-27"


def test_outcome_starts_after_the_review_and_lists_purchases_too():
    outcome = ask("/api/outcome?date=2020-02-27&symbol=HDFCBANK")[1]
    assert outcome["dates"][0] == "2020-02-28" and len(outcome["dates"]) == 60
    assert {"buy", "sell"} == {row["side"] for row in outcome["actions"]}
    assert (outcome["shares_before"], outcome["shares_month_later"]) == (282, 181)


def test_every_past_case_opens():
    for case in ask("/api/cases")[1]["cases"]:
        for page in ("review", "outcome"):
            assert ask(f"/api/{page}?date={case['date']}&symbol={case['symbol']}")[0] == 200


def test_performance_matches_the_report_files():
    page = ask("/api/performance")[1]
    joined = json.loads((ROOT / "reports" / "v4_summary.json").read_text(encoding="utf-8"))["value_of_10_lakh_from_2010_to_2026"]
    assert page["final"]["strategy"] == pytest.approx(joined["V4"], abs=1)
    assert page["value"]["strategy"][-1] == page["final"]["strategy"] and page["dates"][-1] == "2026-12-24"
    assert min(page["fall"]["nifty"]) == page["largest_fall"]["nifty"]


@pytest.mark.parametrize("address", ["/api/company?symbol=XX", "/api/company", "/api/review?date=nonsense&symbol=TCS",
                                     "/api/review?date=2031-01-01&symbol=TCS", "/api/outcome?date=2026-12-24&symbol=TCS", "/api/lab-result",
                                     "/api/lab-result?off=magic&weight=9&distance=4", "/api/lab-result?weight=50&distance=4",
                                     "/api/lab-result?weight=nan&distance=4", "/api/lab-result?weight=x&distance=4"])
def test_bad_requests_get_a_clear_answer(address):
    status, body = ask(address)
    assert status == 400 and body["error"].endswith(".")


def test_only_the_site_files_can_be_opened():
    for address in ("/../run.py", "/../server.py", "/%2e%2e/server.py", "/secret.txt"):
        assert server.answer(address)[0] == 404
    assert server.answer("/")[0] == 200


def test_the_site_shows_one_product_in_formal_words():
    text = "".join((STATIC / name).read_text(encoding="utf-8") for name in ("index.html", "app.js"))
    for word in (r"\bV[1-4]\b", r"[Pp]anic", r"[Hh]onest", r"\b[Tt]rust\b", r"guarantee", r"coin flip"):
        assert not re.search(word, text), word


# Factor Lab ------------------------------------------------------------------------------------
def lab(off="", weight=9, distance=4):
    status, body = ask(f"/api/lab-result?off={off}&weight={weight}&distance={distance}")
    assert status == 200
    return body


def test_the_lab_starts_at_the_published_result():
    metrics = json.loads((ROOT / "results" / "v4" / "2016-2023" / "metrics.json").read_text(encoding="utf-8"))
    page, saved = lab(), metrics["comparisons"]
    assert not page["changed"] and all(row["difference"] == 0 for row in page["measures"])
    assert [row["published"] for row in page["measures"]] == pytest.approx(
        [saved["strategy"]["without_interest"][key] for key in ("total_return", "max_drawdown", "calmar")] + [metrics["fills"], metrics["average_invested"]])
    assert page["held"]["total_return"] == pytest.approx(saved["buy_and_hold"]["without_interest"]["total_return"])
    assert [row["published"] for row in page["years"]] == pytest.approx([row["strategy"] for row in metrics["years"].values()])


def test_each_rule_switched_off_matches_the_saved_proof():
    proofs = json.loads((ROOT / "results" / "v4" / "proofs.json").read_text(encoding="utf-8"))["without_one_rule"]
    saved = {row["case"]: row for row in proofs if row["period"] == "2016-2023"}
    for key, (_, case) in server.LAB_RULES.items():
        page = lab(off=key)
        assert page["changed"]
        assert page["measures"][0]["tested"] == pytest.approx(saved[case]["total_return"])
        assert page["measures"][1]["tested"] == pytest.approx(saved[case]["max_drawdown"])


def test_the_lab_uses_nothing_after_2023():
    assert str(server.lab_dataset()[1].days[-1].date()) <= "2023-12-31"
    page = lab(off="half,delivery", weight=7.5, distance=3)
    assert max(page["dates"]) <= "2023-12-31" and len(page["value"]["tested"]) == len(page["dates"])


# Theme, pictures and files -----------------------------------------------------------------------
def test_the_icon_is_there_and_colours_come_from_the_theme():
    assert server.answer("/favicon.svg")[:2] == (200, "image/svg+xml")
    assert not re.search(r"#[0-9a-fA-F]{6}\b", (STATIC / "app.js").read_text(encoding="utf-8"))


def test_both_themes_define_the_same_colours():
    css = (STATIC / "style.css").read_text(encoding="utf-8")
    light, dark = re.search(r":root \{(.*?)\n\}", css, re.S).group(1), re.search(r':root\[data-theme="dark"\] \{(.*?)\n\}', css, re.S).group(1)
    names = lambda block: set(re.findall(r"(--[\w-]+):", block)) - {"--title", "--text"}
    assert names(light) == names(dark)


def test_every_line_chart_has_a_description():
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    calls = [part for part in script.split("lineChart({")[1:] if not part.startswith(" dates, lines, level, marks = []")]
    assert len(calls) == 6 and all("about:" in part[:700] for part in calls)
