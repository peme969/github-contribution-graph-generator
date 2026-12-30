"""Draws a contribution calendar as an SVG.

graph() is the animated one: the squares fly together to spell a word, wait, and fly back.
custom() is the still one behind github-contributions-graphs, in any colors.
"""
import datetime as dt
from html import escape

from api import font

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "dark": {
        "levels": ["#151b23", "#0e4429", "#006d32", "#26a641", "#39d353"],
        "card": "#0d1117", "border": "#30363d", "text": "#8b949e", "months": "#e6edf3", "word": "#f59e0b",
    },
    "light": {
        "levels": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "card": "#ffffff", "border": "#d0d7de", "text": "#59636e", "months": "#1f2328", "word": "#d97706",
    },
}
FONT = "system-ui,-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif"

CELL = 11
STEP = CELL + 3
MARGIN = 20  # around the card
CARD_Y = 48
LEFT, TOP, RIGHT = 46, 38, 22  # from the card's edge to the squares

# The word takes the middle half of the animation. Labels step aside for it.
ANIMATION = """
.day{animation:fly 6s ease-in-out}
.labels{animation:hide 6s ease-in-out}
@keyframes fly{25%,75%{transform:translate(var(--x),var(--y));fill:WORD}}
@keyframes hide{15%,85%{opacity:0}}
@media (prefers-reduced-motion:reduce){.day,.labels{animation:none}}
"""


def tooltip(count, date):
    day = dt.date.fromisoformat(date)
    ending = "th" if 11 <= day.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day.day % 10, "th")
    amount = "No contributions" if count == 0 else f"{count} contribution{'' if count == 1 else 's'}"
    return f"{amount} on {day:%B} {day.day}{ending}, {day.year}"


def text(x, y, size, color, content, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"{extra}>{content}</text>'


def month_labels(weeks, color):
    starts = []
    for i, week in enumerate(weeks):
        name = f"{dt.date.fromisoformat(week['contributionDays'][0]['date']):%b}"
        if not starts or starts[-1][1] != name:
            starts.append((i, name))
    # Leave out the first month if only a few of its days are shown, or it would run into the next
    if len(starts) > 1 and starts[1][0] - starts[0][0] < 3:
        starts.pop(0)
    return [text(MARGIN + LEFT + i * STEP, CARD_Y + 20, 14, color, name) for i, name in starts if i < len(weeks) - 1]


def draw(calendar, title, colors, bottom, below, word=None, footer=""):
    """bottom: space under the squares inside the card. below: space under the card."""
    weeks = [w for w in calendar["weeks"] if w["contributionDays"]]
    card_width = LEFT + len(weeks) * STEP - 3 + RIGHT
    card_height = TOP + 7 * STEP - 3 + bottom
    width, height = card_width + MARGIN * 2, card_height + below
    left, top = MARGIN + LEFT, CARD_Y + TOP

    labels = month_labels(weeks, colors["months"])
    labels += [text(MARGIN + 6, top + row * STEP + CELL - 1, 12, colors["text"], day) for row, day in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]
    key_x, key_y = left - 6, CARD_Y + card_height - 10
    labels.append(text(key_x, key_y, 14, colors["text"], "Less"))
    for i, color in enumerate(colors["levels"]):
        labels.append(f'<rect x="{key_x + 40 + i * 18}" y="{key_y - 11}" width="14" height="14" rx="3" fill="{color}"/>')
    labels.append(text(key_x + 136, key_y, 14, colors["text"], "More"))

    if word:
        lit, columns, rows = font.pixels(word)
        word_x = MARGIN + (card_width - columns * STEP + 3) // 2
        word_y = CARD_Y + (card_height - rows * STEP + 3) // 2

    squares = []
    days = [(i, day) for i, week in enumerate(weeks) for day in week["contributionDays"]]
    for n, (week, day) in enumerate(days):
        x, y = left + week * STEP, top + day["weekday"] * STEP
        color = colors["levels"][LEVELS.index(day["contributionLevel"])]
        tip = escape(tooltip(day["contributionCount"], day["date"]))
        square = f'x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{color}"'
        if word:
            column, row = lit[n % len(lit)]  # spare squares stack up on the letters
            move = f"--x:{word_x + column * STEP - x}px;--y:{word_y + row * STEP - y}px"
            squares.append(f'<rect class="day" style="{move}" {square}><title>{tip}</title></rect>')
        else:
            squares.append(f'<rect class="day-cell" data-tooltip="{tip}" {square}/>')

    style = f"<style>{ANIMATION.replace('WORD', colors['word']).strip()}</style>" if word else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT}">
{style}
{text(24, 30, 18, colors["text"], title)}
<rect x="{MARGIN}" y="{CARD_Y}" width="{card_width}" height="{card_height}" rx="10" fill="{colors["card"]}" stroke="{colors["border"]}"/>
<g class="labels">{"".join(labels)}</g>
{chr(10).join(squares)}
{footer.format(x=width - 28, y=key_y - 2, above=key_y - 16, corner_x=width - 5, corner_y=height - 5)}
</svg>
"""


def graph(calendar, year=None, word="PEME", theme="dark"):
    when = f"in {year}" if year else "in the last 12 months"
    title = f"{calendar['totalContributions']:,} contributions {when}"
    return draw(calendar, title, THEMES[theme], bottom=36, below=60, word=word)


def custom(calendar, year, username, levels):
    colors = {**THEMES["dark"], "levels": levels}
    title = (
        f'<tspan font-weight="800">{escape(username.capitalize())}</tspan> did '
        f'<tspan font-weight="700">{calendar["totalContributions"]:,}</tspan> contributions '
        + (f"in {year}" if year else "in the last 12 months")
    )
    end = ' text-anchor="end"'
    footer = (
        text("{x}", "{above}", 12, colors["text"], "Generated by GitHub Contributions Graphs", end)
        + text("{x}", "{y}", 12, colors["text"], "github.com/peme969/github-contributions-graphs", end)
        + '<a href="https://github.com/peme969" target="_blank" rel="noreferrer">'
        + text("{corner_x}", "{corner_y}", 12, colors["text"], "Made by @peme969", end)
        + "</a>"
    )
    return draw(calendar, title, colors, bottom=64, below=80, footer=footer)
