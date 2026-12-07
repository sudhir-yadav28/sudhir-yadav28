"""Builds assets/stats.svg from the GitHub GraphQL API (public + private contribution counts)."""
import datetime as dt, json, os, urllib.request

USER = "sudhir-yadav28"
TOKEN = os.environ["GITHUB_TOKEN"]


def gql(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]["user"]


base = gql(f'''{{user(login:"{USER}"){{createdAt
  pullRequests{{totalCount}}
  repositoriesContributedTo(includeUserRepositories:true,contributionTypes:[COMMIT,PULL_REQUEST]){{totalCount}}
  contributionsCollection{{contributionCalendar{{weeks{{contributionDays{{contributionCount date}}}}}}}}}}}}''')

total = commits = private = 0
now = dt.datetime.now(dt.timezone.utc)
for year in range(int(base["createdAt"][:4]), now.year + 1):
    c = gql(f'''{{user(login:"{USER}"){{contributionsCollection(from:"{year}-01-01T00:00:00Z",to:"{year}-12-31T23:59:59Z"){{
      totalCommitContributions restrictedContributionsCount contributionCalendar{{totalContributions}}}}}}}}''')["contributionsCollection"]
    total += c["contributionCalendar"]["totalContributions"]
    commits += c["totalCommitContributions"]
    private += c["restrictedContributionsCount"]

weeks = base["contributionsCollection"]["contributionCalendar"]["weeks"][-22:]
since = dt.date.fromisoformat(base["createdAt"][:10]).strftime("%b %Y")

GOLD, FG, MUTED, DIM = "#d4a84b", "#e6edf3", "#8b949e", "#6e7681"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SERIF = "Georgia,'Times New Roman',serif"


def shade(n):
    if n == 0:
        return '#161b22" stroke="#21262d'
    for cap, op in ((2, .3), (5, .55), (9, .8)):
        if n <= cap:
            return f'{GOLD}" fill-opacity="{op}'
    return GOLD


cells = []
for wi, w in enumerate(weeks):
    for d in w["contributionDays"]:
        di = dt.date.fromisoformat(d["date"]).isoweekday() % 7
        cells.append(f'<rect x="{610 + wi * 15}" y="{58 + di * 15}" width="11" height="11" rx="2" fill="{shade(d["contributionCount"])}"/>')

stats = [("public commits", commits), ("private contributions", private),
         ("pull requests", base["pullRequests"]["totalCount"]),
         ("repos contributed to", base["repositoriesContributedTo"]["totalCount"])]
rows = "".join(
    f'<text x="{340}" y="{78 + i * 26}" font-family="{MONO}" font-size="13" fill="{MUTED}">{k}</text>'
    f'<text x="{560}" y="{78 + i * 26}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{FG}">{v}</text>'
    for i, (k, v) in enumerate(stats))

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="200" viewBox="0 0 1000 200" role="img" aria-label="{total} contributions on GitHub">
<rect width="1000" height="200" rx="14" fill="#0d1117"/>
<rect x=".5" y=".5" width="999" height="199" rx="14" fill="none" stroke="#30363d"/>
<text x="48" y="58" font-family="{MONO}" font-size="13" fill="{DIM}">contributions</text>
<text x="44" y="128" font-family="{SERIF}" font-size="64" fill="{GOLD}">{total}</text>
<text x="48" y="160" font-family="{MONO}" font-size="12" fill="{DIM}">since {since}</text>
<text x="48" y="178" font-family="{MONO}" font-size="12" fill="{DIM}">public + private</text>
<line x1="310" y1="40" x2="310" y2="160" stroke="#21262d"/>
{rows}
<line x1="590" y1="40" x2="590" y2="160" stroke="#21262d"/>
{"".join(cells)}
<text x="610" y="182" font-family="{MONO}" font-size="11" fill="{DIM}">last 22 weeks</text>
</svg>'''

out = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")
with open(out, "w") as f:
    f.write(svg)
print(total, commits, private)
