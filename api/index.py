import datetime as dt
import os
import re

import requests
from flask import Flask, Response, jsonify, render_template, request

from api import font, github, svg

app = Flask(__name__)

# Only these accounts can be drawn, so strangers can't use up the token's rate limit
ALLOWED_USERS = os.environ.get("ALLOWED_USERS", "peme969,zmushtare").lower().replace(" ", "").split(",")
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}")


class BadRequest(Exception):
    pass


def account(username):
    if username.lower() not in ALLOWED_USERS:
        raise PermissionError
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not set")
    return token


def wanted_year():
    """?year=2025, or None for the last 12 months."""
    value = request.args.get("year")
    if not value:
        return None
    this_year = dt.date.today().year
    if not value.isdigit() or not 2008 <= int(value) <= this_year:
        raise BadRequest(f"year has to be between 2008 and {this_year}")
    return int(value)


def image(content, keep=True):
    """Browsers always ask again. Vercel keeps a copy, so most requests are instant:
    it is fresh for 5 minutes, and for an hour after that it is shown while a new one is made.
    """
    response = Response(content, mimetype="image/svg+xml")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    if keep:
        response.headers["Vercel-CDN-Cache-Control"] = "public, s-maxage=300, stale-while-revalidate=3600"
    return response


@app.get("/")
def home():
    """The guide, with a form to try the options."""
    return render_template(
        "home.html",
        base=f"https://{request.host}",
        users=ALLOWED_USERS,
        themes=list(svg.THEMES),
        max_length=font.MAX_LENGTH,
        this_year=dt.date.today().year,
    )


@app.get("/graph/<username>")
def graph(username):
    token = account(username)
    year = wanted_year()
    word = request.args.get("text", "").upper() or "PEME"
    if not font.can_write(word):
        raise BadRequest(f"text can have up to {font.MAX_LENGTH} letters, digits, spaces and ! ? -")
    theme = request.args.get("theme", "dark")
    if theme not in svg.THEMES:
        raise BadRequest("theme has to be one of: " + ", ".join(svg.THEMES))
    if request.args.get("animate", "").lower() in ("0", "false", "no"):
        word = None
    return image(svg.graph(github.fetch_calendar(username, token, year), year, word, theme))


@app.route("/custom/<username>", methods=["GET", "POST"])
def custom(username):
    token = account(username)
    # Without a year this one still means the current calendar year
    year = wanted_year() or dt.date.today().year
    data = request.get_json(silent=True)
    palette = data.get("palette") if isinstance(data, dict) else None
    levels = list(svg.THEMES["dark"]["levels"])
    if isinstance(palette, dict):
        for i in range(5):
            color = palette.get(f"grade{i}", levels[i])
            if not isinstance(color, str) or not HEX_COLOR.fullmatch(color):
                raise BadRequest(f"grade{i} has to be a color like #39d353")
            levels[i] = color
    calendar = github.fetch_calendar(username, token, year)
    return image(svg.custom(calendar, year, username, levels), keep=request.method == "GET")


@app.get("/graph/years/<username>")
def years(username):
    first, this_year = github.first_year(username, account(username)), dt.date.today().year
    response = jsonify(total=this_year - first, years_in_git=list(range(first, this_year + 1)))
    response.headers["Vercel-CDN-Cache-Control"] = "public, s-maxage=3600"
    return response


@app.errorhandler(BadRequest)
def bad_request(error):
    return Response(str(error), status=400, mimetype="text/plain")


@app.errorhandler(PermissionError)
def not_allowed(error):
    return Response("nope", status=401, mimetype="text/plain")


@app.errorhandler(requests.RequestException)
@app.errorhandler(RuntimeError)
def github_failed(error):
    app.logger.error("Could not make the graph: %s", error)  # details stay in the server log
    return Response("Couldn't get the graph from GitHub. Try again in a minute.", status=502, mimetype="text/plain")


@app.after_request
def allow_other_sites(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response
