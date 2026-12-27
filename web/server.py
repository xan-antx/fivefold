"""The Fivefold website: a small Flask app that sends numbers from Python to the pages in web/static."""
import math
import mimetypes
from datetime import date

import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from . import lab, places, replay, saved, trust
from .settings import SITE, NotFound, config_for, group_of, kind_of, pick

mimetypes.add_type("text/javascript", ".js")  # some Windows computers have a wrong entry for .js
mimetypes.add_type("font/woff2", ".woff2")
app = Flask(__name__)
SCREENS = ("", "stock", "time-machine", "performance", "lab", "trust")


def plain(value):
    """Makes pandas and numpy values safe for JSON: dates become text, missing numbers become null."""
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if isinstance(value, (pd.Timestamp, date)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, np.generic):
        value = value.item()
    return None if isinstance(value, float) and not math.isfinite(value) else value


def send(value):
    return jsonify(plain(value))


def version():
    name = request.args.get("version", next(iter(SITE["versions"])))
    pick("versions", name)
    return name


def asked_date():
    text = request.args.get("date", "")
    try:
        return pd.Timestamp(date.fromisoformat(text))
    except ValueError:
        raise ValueError("Give a date like 2024-10-01.") from None


@app.errorhandler(Exception)
def show_error(error):
    """Every API problem becomes one plain sentence that the page can show."""
    if isinstance(error, NotFound):
        return jsonify(error=str(error)), 404
    if isinstance(error, HTTPException):
        return jsonify(error=error.description), error.code
    if isinstance(error, ValueError):
        return jsonify(error=str(error)), 400
    app.logger.exception("Request failed")
    return jsonify(error="Something went wrong while reading the results. The terminal shows the details."), 500


# Pages ----------------------------------------------------------------------------------------
@app.get("/")
@app.get("/<screen>")
@app.get("/stock/<name>")
def page(screen="", name=None):
    """One HTML shell for every screen. JavaScript fills it with the answers below."""
    return render_template("index.html"), 200 if name or screen in SCREENS else 404


# Answers --------------------------------------------------------------------------------------
@app.get("/api/site")
def site():
    """What exists: versions, stocks, runs and the words we explain."""
    versions = [{"id": name, "kind": item["kind"], "name": item["name"], "summary": item["summary"], "headline_run": item["headline_run"],
                 "groups": [{"id": group, "name": setup["name"], "listed": setup.get("listed", True), "stocks": config_for(name, group)["universe"]}
                            for group, setup in SITE["groups"].items() if name in setup.get("versions", [name])],
                 "runs": [saved.describe(run) for run, setup in SITE["runs"].items() if setup["version"] == name]}
                for name, item in SITE["versions"].items()]
    return send({"versions": versions, "names": SITE["stock_names"], "glossary": SITE["glossary"]})


@app.get("/api/today")
def today():
    """V4 shows the X-ray files. Older versions replay their rules up to the last saved day."""
    if kind_of(version()) == "places":
        return send(places.today())
    day, _ = replay.move_to(version(), "original", "2100-01-01")
    return send(replay.describe_day(version(), "original", day))


@app.get("/api/stock/<name>")
def stock(name):
    if kind_of(version()) == "places":
        return send(places.stock_page(name.upper(), places.read_xray(name.upper())["5_company_today"]["fetched_at"]))
    return send(replay.stock_page(version(), name.upper()))


@app.get("/api/moment")
def moment():
    """One past day in the Time Machine. The answer holds nothing after that day."""
    group, step = request.args.get("group", "original"), request.args.get("step", 0, type=int)
    name = request.args.get("stock", config_for(version(), group)["universe"][0])
    if kind_of(version()) == "places":
        return send(places.moment(asked_date(), max(-20, min(20, step)), name, request.args.get("record") != "0"))
    return send(replay.moment(version(), group, asked_date(), max(-20, min(20, step)), name))


@app.get("/api/reveal")
def reveal():
    name = request.args.get("stock", "")
    if kind_of(version()) == "places":
        return send(places.reveal(asked_date(), name))
    return send(replay.reveal(version(), request.args.get("group") or group_of(name, version()), asked_date(), name))


@app.get("/api/moments")
def moments():
    if kind_of(version()) == "places":
        return send(places.moments())
    return send(replay.moments(version(), request.args.get("group", "original")))


@app.get("/api/performance/<run>")
def performance(run):
    return send(saved.performance(run))


@app.get("/api/trade/<run>/<int:number>")
def trade(run, number):
    return send(replay.one_trade(run, number))


@app.get("/api/fill/<run>/<int:number>")
def fill(run, number):
    return send(places.one_fill(run, number))


@app.get("/api/compare")
def compare():
    return send(saved.compare_versions())


@app.get("/api/lab")
def lab_controls():
    return send(lab.controls(version()))


@app.post("/api/lab")
def lab_run():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValueError("Send the settings as JSON.")
    return send(lab.compare(version(), body))


@app.get("/api/trust")
def trust_centre():
    return send(trust.trust(version()))
