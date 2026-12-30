import datetime as dt
import xml.dom.minidom

import pytest
import requests

from api import font, github, index, svg


def calendar(start="2026-01-01", days=363):
    first, weeks = dt.date.fromisoformat(start), [[]]
    for n in range(days):
        date = first + dt.timedelta(n)
        weekday = date.isoweekday() % 7
        if weekday == 0 and weeks[-1]:
            weeks.append([])
        weeks[-1].append({"date": str(date), "weekday": weekday, "contributionCount": n % 5, "contributionLevel": svg.LEVELS[n % 5]})
    return {"totalContributions": 1234, "weeks": [{"contributionDays": w} for w in weeks]}


@pytest.fixture
def client(monkeypatch):
    asked = []
    monkeypatch.setenv("GITHUB_TOKEN", "secret-token")
    monkeypatch.setattr(github, "fetch_calendar", lambda login, token, year=None: asked.append(year) or calendar())
    monkeypatch.setattr(github, "first_year", lambda login, token: 2023)
    client = index.app.test_client()
    client.asked = asked
    return client


@pytest.mark.parametrize("path", ["/graph/peme969", "/graph/peme969?theme=light&animate=0", "/graph/zmushtare?text=hi!&year=2025", "/custom/peme969"])
def test_every_graph_is_valid_xml(client, path):
    response = client.get(path)
    assert response.status_code == 200 and response.mimetype == "image/svg+xml"
    assert response.headers["Access-Control-Allow-Origin"] == "*"
    xml.dom.minidom.parseString(response.data)


def test_last_12_months_is_the_default(client):
    assert "1,234 contributions in the last 12 months" in client.get("/graph/peme969").text
    assert "contributions in 2025" in client.get("/graph/peme969?year=2025").text
    assert client.asked == [None, 2025]


def test_home_page_explains_every_option(client):
    page = client.get("/")
    assert page.status_code == 200 and page.mimetype == "text/html"
    for word in ("year", "text", "theme", "animate", "/custom/", "/graph/years/", *svg.THEMES, *index.ALLOWED_USERS):
        assert word in page.text


def test_one_visitors_word_does_not_stay_for_the_next(client):
    before = client.get("/graph/peme969").data
    assert client.get("/graph/peme969?text=ZEBRA").data != before
    assert client.get("/graph/peme969").data == before


def test_word_stays_inside_the_card():
    for word in ("PEME", "WWWW", "WWWWWWWWW"):
        lit, columns, rows = font.pixels(word)
        assert columns * svg.STEP - 3 <= 807 and rows * svg.STEP - 3 <= 169
        assert max(x for x, _ in lit) < columns and max(y for _, y in lit) < rows


def test_every_letter_is_5_by_6():
    for letter, glyph in font.GLYPHS.items():
        assert [len(row) for row in glyph.split()] == [5] * font.ROWS, letter


def test_months_do_not_overlap():
    labels = "".join(svg.month_labels(calendar("2025-12-28", 368)["weeks"], "#fff"))
    assert labels.count("Dec") == 1 and labels.index("Jan") < labels.index("Dec")


def test_custom_keeps_what_the_graphs_page_reads(client):
    palette = {f"grade{i}": f"#00000{i}" for i in range(5)}
    root = xml.dom.minidom.parseString(client.post("/custom/peme969?year=2025", json={"palette": palette}).data)
    cells = [r for r in root.getElementsByTagName("rect") if r.getAttribute("class") == "day-cell"]
    assert len(cells) == 363
    assert cells[1].getAttribute("fill") == "#000001"
    assert cells[1].getAttribute("data-tooltip") == "1 contribution on January 2nd, 2026"
    assert client.get("/graph/years/peme969").json == {"total": dt.date.today().year - 2023, "years_in_git": list(range(2023, dt.date.today().year + 1))}


@pytest.mark.parametrize("path, status", [("/graph/someone-else", 401), ("/graph/peme969?year=1999", 400), ("/graph/peme969?year=x", 400), ("/graph/peme969?text=TOOLONGWORD", 400), ("/graph/peme969?text=<b>", 400), ("/graph/peme969?theme=pink", 400)])
def test_bad_requests(client, path, status):
    assert client.get(path).status_code == status


def test_palette_cannot_add_markup(client):
    assert client.post("/custom/peme969", json={"palette": {"grade0": '"/><script>'}}).status_code == 400


def test_errors_are_not_cached_and_hide_details(client, monkeypatch):
    def fail(*args):
        raise requests.ConnectionError("secret-token")
    monkeypatch.setattr(github, "fetch_calendar", fail)
    response = client.get("/graph/peme969")
    assert response.status_code == 502 and "secret" not in response.text
    assert "Vercel-CDN-Cache-Control" not in response.headers
