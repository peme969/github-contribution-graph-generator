# github-contribution-graph-generator

A small Flask API that draws a GitHub contribution graph as an SVG. The squares fly together to spell a word, then fly back to their days.

![My contribution graph](https://github-contribution-graph-generator.vercel.app/graph/peme969)

[Try the options](https://github-contribution-graph-generator.vercel.app/) on the home page. Works only for `peme969` and `zmushtare`. To draw your own graph, [run your own copy](#run-your-own).

## Usage

Put this in a README or on a page:

```html
<img src="https://github-contribution-graph-generator.vercel.app/graph/peme969" alt="My GitHub contributions">
```

| Address | What you get |
| --- | --- |
| `/graph/<username>` | The animated graph for the last 12 months |
| `/custom/<username>` | A still graph for this calendar year. POST `{"palette": {"grade0": "#151b23", ... "grade4": "#39d353"}}` to pick the colors. [github-contributions-graphs](https://github.com/peme969/github-contributions-graphs) uses this. |
| `/graph/years/<username>` | JSON list of the years since the account was made |
| `/` | A guide with a form to try the options |

Options for `/graph`:

| Option | Example | What it does |
| --- | --- | --- |
| `year` | `?year=2025` | One calendar year instead of the last 12 months. Works on `/custom` too. |
| `text` | `?text=HELLO!` | The word to spell: up to 9 letters, digits, spaces, `!`, `?` or `-`. Up to 4 are drawn big. |
| `theme` | `?theme=light` | `dark` (default) or `light` |
| `animate` | `?animate=0` | No animation |

Graphs are usually less than 5 minutes old. The first visit after a quiet spell can show one from up to about an hour before.

## Run your own

1. Fork this repo and import it in [Vercel](https://vercel.com/new).
2. Add an environment variable called `GITHUB_TOKEN` with a GitHub token. It only needs to read public data.
3. Add one called `ALLOWED_USERS` with your username. Separate several with commas.

On your own computer:

```sh
pip install -r requirements.txt pytest
python -m pytest
GITHUB_TOKEN=$(gh auth token) flask --app api.index run
```

## Files

- `api/index.py`: the addresses and their options
- `api/github.py`: gets the numbers from GitHub
- `api/svg.py`: draws the graph
- `api/font.py`: the letters
- `api/templates/home.html`: the guide on the home page
- `requirements.txt`: what Vercel installs. It has to stay in the main folder, or Vercel skips it and the API crashes.
