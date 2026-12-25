"""İstatistik ve dil kartları: README'nin istatistikler bölümündeki iki kartı çizer.

Yalnızca herkese açık repolar sayılır; böylece kartlar kimin token'ıyla çizilirse çizilsin aynı çıkar.
Kullanım:
  GITHUB_TOKEN=... python istatistik.py --user <kullanıcı> --out city/istatistik.svg --diller city/diller.svg
Yalnızca Python standart kütüphanesini kullanır.
"""
import argparse
import html
import json
import math
import os
import urllib.request
from pathlib import Path

from katki_sehri import GOLD, MAGENTA, ORANGE, TEXT

QUERY = """query($login:String!,$prs:String!,$issues:String!){
  user(login:$login){
    name followers{totalCount}
    contributionsCollection{totalCommitContributions totalPullRequestReviewContributions}
    repositoriesContributedTo(privacy:PUBLIC,contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
    repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){nodes{
      isFork stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
  }
  prs:search(query:$prs,type:ISSUE){issueCount}
  issues:search(query:$issues,type:ISSUE){issueCount}
}"""

# simgeler: GitHub Octicons (MIT)
STAR = "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z"
COMMIT = "m.427 1.927 1.215 1.215a8.002 8.002 0 1 1-1.6 5.685.75.75 0 1 1 1.493-.154 6.5 6.5 0 1 0 1.18-4.458l1.358 1.358A.25.25 0 0 1 3.896 6H.25A.25.25 0 0 1 0 5.75V2.104a.25.25 0 0 1 .427-.177ZM7.75 4a.75.75 0 0 1 .75.75v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5A.75.75 0 0 1 7.75 4Z"
PULL = "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"
REPO = "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"


def fetch(user, token):
    who = f"author:{user} is:public"
    body = json.dumps({"query": QUERY, "variables": {"login": user, "prs": f"{who} type:pr", "issues": f"{who} type:issue"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                                          "Time-Zone": "Europe/Istanbul"})  # günler Türkiye saatine göre
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(f"GitHub hatası: {out['errors']}")
    return out["data"]


def grade(commits, prs, issues, reviews, stars, followers):
    """github-readme-stats'ın not hesabı; dönen yüzde halkanın doluluğudur."""
    def hizli(x):
        return 1 - 2 ** -x

    def yavas(x):
        return x / (1 + x)

    score = (2 * hizli(commits / 250) + 3 * hizli(prs / 50) + hizli(issues / 25) + hizli(reviews / 2)
             + 4 * yavas(stars / 50) + yavas(followers / 10)) / 12
    top = (1 - score) * 100
    limits = [(1, "S"), (12.5, "A+"), (25, "A"), (37.5, "A-"), (50, "B+"), (62.5, "B"), (75, "B-"), (87.5, "C+"), (100, "C")]
    return next(g for limit, g in limits if top <= limit), 100 - top


def card(title, label, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 450 205" width="450" height="205" role="img" aria-label="{html.escape(label)}">
  <defs>
    <linearGradient id="bg" gradientTransform="rotate(30)"><stop offset="0" stop-color="#000000"/><stop offset="1" stop-color="#1a0624"/></linearGradient>
    <style>text {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; fill: {TEXT}; }}</style>
  </defs>
  <rect width="450" height="205" rx="4.5" fill="url(#bg)"/>
  <text x="25" y="35" font-size="18" font-weight="600" style="fill:{GOLD}">{html.escape(title)}</text>
  {body}
</svg>
"""


def stats(data):
    u = data["user"]
    c = u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    commits, prs = c["totalCommitContributions"], data["prs"]["issueCount"]
    rows = [(STAR, "Toplam Yıldız", stars), (COMMIT, "Commit (son bir yıl)", commits), (PULL, "Toplam PR", prs),
            (REPO, "Katkı Verilen Repo", u["repositoriesContributedTo"]["totalCount"])]
    letter, full = grade(commits, prs, data["issues"]["issueCount"], c["totalPullRequestReviewContributions"], stars, u["followers"]["totalCount"])
    lines = "\n  ".join(
        f'<path transform="translate(25 {55 + 32 * i})" d="{icon}" fill="{MAGENTA}"/>'
        f'<text x="50" y="{68 + 32 * i}" font-size="14" font-weight="700">{name}:</text>'
        f'<text x="242" y="{68 + 32 * i}" font-size="14" font-weight="700">{value}</text>' for i, (icon, name, value) in enumerate(rows))
    around = 2 * math.pi * 40
    ring = (f'<circle cx="362" cy="115" r="40" fill="none" stroke="{ORANGE}" stroke-width="6" opacity="0.2"/>'
            f'<circle cx="362" cy="115" r="40" fill="none" stroke="{ORANGE}" stroke-width="6" stroke-linecap="round" opacity="0.8" '
            f'stroke-dasharray="{around * full / 100:.1f} {around:.1f}" transform="rotate(-90 362 115)"/>'
            f'<text x="362" y="123" font-size="24" font-weight="800" text-anchor="middle">{letter}</text>')
    label = ", ".join(f"{name}: {value}" for _, name, value in rows)
    return card(f"{u['name']} GitHub İstatistikleri", f"{label}, not: {letter}", f"{lines}\n  {ring}")


def languages(data):
    """En çok kullanılan 3 dil; fork'lar sayılmaz."""
    sizes, colors = {}, {}
    for r in data["user"]["repositories"]["nodes"]:
        for e in [] if r["isFork"] else r["languages"]["edges"]:
            name = e["node"]["name"]
            sizes[name] = sizes.get(name, 0) + e["size"]
            colors[name] = e["node"]["color"] or "#858585"
    top = sorted(sizes.items(), key=lambda x: -x[1])[:3]
    total = sum(s for _, s in top)
    rows = [(name, 100 * s / total) for name, s in top]
    body = "\n  ".join(
        f'<text x="27" y="{70 + 40 * i}" font-size="11">{html.escape(name)}</text>'
        f'<text x="390" y="{89 + 40 * i}" font-size="11">%{pct:.2f}</text>'
        f'<rect x="25" y="{80 + 40 * i}" width="355" height="8" rx="4" fill="#ddd"/>'
        f'<rect x="25" y="{80 + 40 * i}" width="{max(8, 3.55 * pct):.1f}" height="8" rx="4" fill="{colors[name]}"/>' for i, (name, pct) in enumerate(rows))
    return card("En Çok Kullanılan Diller", ", ".join(f"{n} %{p:.2f}" for n, p in rows), body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--diller", required=True)
    a = ap.parse_args()
    data = fetch(a.user, os.environ["GITHUB_TOKEN"])
    for path, svg in ((a.out, stats(data)), (a.diller, languages(data))):
        Path(path).write_text(svg, encoding="utf-8")
        print("yazıldı:", path)


if __name__ == "__main__":
    main()
