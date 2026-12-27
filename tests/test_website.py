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
                                     "/api/review?date=2031-01-01&symbol=TCS", "/api/outcome?date=2026-12-24&symbol=TCS"])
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
