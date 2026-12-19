#!/usr/bin/env python3
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

username = os.environ.get("GITHUB_REPOSITORY_OWNER", "MostafaAI10")
token = os.environ["GH_TOKEN"]
end = datetime.now(timezone.utc)
start = end - timedelta(days=365)
query = '''
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
'''
payload = {"query": query, "variables": {"login": username, "from": start.isoformat(), "to": end.isoformat()}}
req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(payload).encode(),
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "github-activity-graph"})
with urllib.request.urlopen(req, timeout=30) as response:
    result = json.load(response)
if result.get("errors"):
    raise RuntimeError(json.dumps(result["errors"]))
calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]
values = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
dates = [w["contributionDays"][0]["date"] for w in weeks]
total = calendar["totalContributions"]

W, H, L, R, T, B = 1100, 360, 64, 28, 62, 68
pw, ph = W-L-R, H-T-B
maximum = max(max(values, default=0), 1)
step = pw / max(len(values)-1, 1)
pts = [(L+i*step, T+ph-(v/maximum)*(ph-18)) for i,v in enumerate(values)]

def curve(points):
    if not points: return ""
    parts = [f"M {points[0][0]:.1f},{points[0][1]:.1f}"]
    for i in range(len(points)-1):
        x0,y0 = points[max(0,i-1)]; x1,y1 = points[i]
        x2,y2 = points[i+1]; x3,y3 = points[min(len(points)-1,i+2)]
        parts.append(f"C {x1+(x2-x0)/6:.1f},{y1+(y2-y0)/6:.1f} {x2-(x3-x1)/6:.1f},{y2-(y3-y1)/6:.1f} {x2:.1f},{y2:.1f}")
    return " ".join(parts)

line = curve(pts)
base = T+ph
area = f"{line} L {pts[-1][0]:.1f},{base:.1f} L {pts[0][0]:.1f},{base:.1f} Z"
grid = []
for f in (0,.25,.5,.75,1):
    y=T+ph*f
    grid.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-R}" y2="{y:.1f}" stroke="#212b3a"/><text x="{L-14}" y="{y+4:.1f}" text-anchor="end" fill="#7d8590" font-size="11">{round(maximum*(1-f))}</text>')
months=[]; last=None
for i,d in enumerate(dates):
    dt=datetime.strptime(d,"%Y-%m-%d")
    if dt.month != last:
        months.append(f'<text x="{L+i*step:.1f}" y="{H-30}" fill="#8b949e" font-size="12">{dt:%b}</text>')
        last=dt.month

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">{username} GitHub contribution activity</title>
<desc id="desc">{total} contributions over the last year.</desc>
<defs>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2f81f7" stop-opacity=".42"/><stop offset="100%" stop-color="#2f81f7" stop-opacity=".015"/></linearGradient>
<linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#58a6ff"/><stop offset="100%" stop-color="#a371f7"/></linearGradient>
</defs>
<rect width="100%" height="100%" rx="14" fill="#0d1117"/>
<text x="{L}" y="30" fill="#e6edf3" font-size="18" font-weight="600">Contribution Activity</text>
<text x="{W-R}" y="30" text-anchor="end" fill="#8b949e" font-size="13">{total:,} contributions in the last year</text>
{''.join(grid)}
<path d="{area}" fill="url(#area)"/>
<path d="{line}" fill="none" stroke="url(#stroke)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
{''.join(months)}
<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="5" fill="#a371f7" stroke="#0d1117" stroke-width="2"/>
</svg>
'''
out=Path("assets/activity-graph.svg")
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(svg,encoding="utf-8")
print(f"Generated {out} ({total} contributions).")
