"""Data agent: reads public GitHub data. On any API error the last good data is kept."""
import datetime, json, os, pathlib, urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
TOKEN = os.environ.get("GITHUB_TOKEN", "")

def api(url, body=None):
    headers = {"User-Agent": "profile-panel", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=30) as r:
        return json.load(r)

def collect(user):
    me = api(f"https://api.github.com/users/{user}")
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{user}/repos?per_page=100&page={page}&type=owner")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"] and not r["private"] and not r.get("archived")]
    langs = {}
    for r in own:
        for name, size in api(r["languages_url"]).items():
            langs[name] = langs.get(name, 0) + size
    projects = [r for r in own if r["name"].lower() != user.lower() and not r["name"].lower().endswith(".github.io")]
    latest = max(projects, key=lambda r: r["pushed_at"] or "", default=None)
    contributions = prs = issues = contributed_to = commits = None
    if TOKEN:
        q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}"
             " pullRequests{totalCount} issues{totalCount}"
             " repositoriesContributedTo(contributionTypes:[COMMIT,ISSUE,PULL_REQUEST]){totalCount}}}")
        res = api("https://api.github.com/graphql", {"query": q, "variables": {"u": user}})
        node = res["data"]["user"]
        contributions = node["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        prs = node["pullRequests"]["totalCount"]
        issues = node["issues"]["totalCount"]
        contributed_to = node["repositoriesContributedTo"]["totalCount"]
        commits = api(f"https://api.github.com/search/commits?q=author:{user}&per_page=1")["total_count"]
    return {
        "repos": me["public_repos"],
        "followers": me["followers"],
        "stars": sum(r["stargazers_count"] for r in own),
        "languages": sorted(langs, key=langs.get, reverse=True)[:3],
        "language_bytes": langs,
        "latest_repo": latest["name"] if latest else None,
        "contributions": contributions,
        "commits": commits,
        "prs": prs,
        "issues": issues,
        "contributed_to": contributed_to,
    }

def main():
    cfg = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    path = ROOT / "live.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    try:
        new = collect(cfg["user"])
    except Exception as e:
        print(f"::warning::GitHub data read failed: {e}")
        return
    # The date only moves when something changed, so there are no empty commits.
    if new == {k: v for k, v in old.items() if k != "updated"}:
        print("No changes")
        return
    new["updated"] = datetime.datetime.now(ZoneInfo(cfg["timezone"])).strftime("%Y-%m-%d")
    path.write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8")
    print("Data updated")

if __name__ == "__main__":
    main()
