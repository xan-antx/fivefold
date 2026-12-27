"""Opens the dashboard without a browser and checks that no tab shows an error."""
import datetime

import pytest

from fivefold.config import RESULTS, ROOT

testing = pytest.importorskip("streamlit.testing.v1")


@pytest.fixture(scope="module")
def app():
    if not (RESULTS / "proofs.json").exists():
        pytest.skip("run backtest and proofs first")
    return testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()


def test_every_tab_loads(app):
    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["Decision", "Backtest", "Factor Lab", "Proof"]


def test_future_stays_hidden_until_reveal(app):
    app.date_input[0].set_value(datetime.date(2020, 3, 2)).run()
    assert not app.exception
    assert any("future is hidden" in caption.value for caption in app.caption)
    app.toggle[0].set_value(True).run()
    assert not app.exception
    assert not any("future is hidden" in caption.value for caption in app.caption)


def test_every_period_loads(app):
    picker = next(radio for radio in app.radio if radio.label == "Period")
    for option in ("development", "validation", "unseen"):
        picker.set_value(option).run()
        assert not app.exception
