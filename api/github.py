"""Everything that talks to GitHub."""
import requests

GRAPHQL_URL = "https://api.github.com/graphql"
QUERY = """
query($login: String!, $from: DateTime, $to: DateTime) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date weekday contributionCount contributionLevel }
        }
      }
    }
  }
}
"""


def fetch_calendar(login, token, year=None):
    """The contribution calendar for one year, or for the last 12 months without a year."""
    variables = {"login": login}
    if year:
        variables["from"] = f"{year}-01-01T00:00:00Z"
        variables["to"] = f"{year}-12-31T23:59:59Z"
    response = requests.post(
        GRAPHQL_URL,
        headers={"Authorization": f"Bearer {token}"},
        json={"query": QUERY, "variables": variables},
        timeout=15,
    )
    response.raise_for_status()
    answer = response.json()
    if answer.get("errors") or not (answer.get("data") or {}).get("user"):
        raise RuntimeError(f"GitHub returned no calendar: {answer.get('errors')}")
    return answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def first_year(login, token):
    """The year the account was made."""
    response = requests.get(
        f"https://api.github.com/users/{login}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        timeout=15,
    )
    response.raise_for_status()
    return int(response.json()["created_at"][:4])
