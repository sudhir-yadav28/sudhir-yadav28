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
 }}}}''')

total = commits = private = 0
now = dt.datetime.now(dt.timezone.utc)
for year in range(int(base["createdAt"][:4]), now.year + 1):
    c = gql(f'''{{user(login:"{USER}"){{contributionsCollection(from:"{year}-01-01T00:00:00Z",to:"{year}-12-31T23:59:59Z"){{
      totalCommitContributions restrictedContributionsCount contributionCalendar{{totalContributions}}}}}}}}''')["contributionsCollection"]
    total += c["contributionCalendar"]["totalContributions"]
    commits += c["totalCommitContributions"]
    private += c["restrictedContributionsCount"]

since = dt.date.fromisoformat(base["createdAt"][:10]).strftime("%b %Y")

GOLD, FG, MUTED, DIM = "#d4a84b", "#e6edf3", "#8b949e", "#6e7681"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SERIF = "Georgia,'Times New Roman',serif"


stats = [("public commits", commits), ("private", private),
         ("pull requests", base["pullRequests"]["totalCount"]),
         ("repos", base["repositoriesContributedTo"]["totalCount"])]
rows = "".join(
    f'<text x="{x}" y="112" font-family="{SERIF}" font-size="36" fill="{FG}">{v}</text>'
    f'<text x="{x + 2}" y="140" font-family="{MONO}" font-size="12" fill="{MUTED}">{k}</text>'
    for x, (k, v) in zip((360, 520, 680, 840), stats))

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="200" viewBox="0 0 1000 200" role="img" aria-label="{total} contributions on GitHub">
<rect width="1000" height="200" rx="14" fill="#0d1117"/>
<rect x=".5" y=".5" width="999" height="199" rx="14" fill="none" stroke="#30363d"/>
<text x="48" y="58" font-family="{MONO}" font-size="13" fill="{DIM}">contributions</text>
<text x="44" y="128" font-family="{SERIF}" font-size="64" fill="{GOLD}">{total}</text>
<text x="48" y="160" font-family="{MONO}" font-size="12" fill="{DIM}">since {since}</text>
<text x="48" y="178" font-family="{MONO}" font-size="12" fill="{DIM}">public + private</text>
<line x1="310" y1="40" x2="310" y2="160" stroke="#21262d"/>
{rows}
</svg>'''

out = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")
with open(out, "w") as f:
    f.write(svg)
print(total, commits, private)
