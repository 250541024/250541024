"""Repo yörüngesi: herkese açık repoları karadeliğin çevresinde dönen gezegenler olarak çizer.

Yakın yörünge: son güncellenen repolar. Gezegenin büyüklüğü: reponun büyüklüğü.
Kullanım:
  python repo_sistemi.py --user <kullanıcı> --out city/repo-yorungesi.svg
Yalnızca Python standart kütüphanesini kullanır.
"""
import argparse
import html
import json
import math
import os
import random
import urllib.request
from pathlib import Path

from katki_sehri import GOLD, MAGENTA, ORANGE, R, SOFT, VIOLET, black_hole, meteors, stars

W, H, CX, CY = 1200, 700, 600, 345
TILT, INCL = -7, 0.46
RINGS = [(215, 48, 2), (355, 76, 3), (495, 110, 5)]  # yarıçap, tur süresi (sn), gezegen sayısı
COLORS = [("#ffe1a1", "#ff8a00"), ("#ff9ac4", "#d41466"), ("#c9a8ff", "#6a1ff0"), ("#8fe3ff", "#1773c9"), ("#ffb59a", "#c93a12"),
          ("#a8f0d0", "#12906a"), ("#ffd166", "#b8620a"), ("#f3b6ff", "#9a22b8"), ("#b5c4ff", "#3344c4"), ("#ffc9d6", "#b8324f")]
STEPS = 60


def fetch(user):
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request(f"https://api.github.com/users/{user}/repos?per_page=100&sort=pushed", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        repos = json.load(r)
    return [x for x in repos if x["name"].lower() != user.lower() and not x["archived"]]


def place(repos):
    """Her repoya yörünge, başlangıç açısı ve büyüklük verir."""
    repos = sorted(repos, key=lambda x: x["pushed_at"], reverse=True)
    out, i = [], 0
    for k, (rx, dur, n) in enumerate(RINGS):
        group = repos[i:i + n]
        for j, x in enumerate(group):
            size = 12 + 5 * math.log10(max(10, x["size"]) / 100 + 1)
            out.append({"name": x["name"].removeprefix("YMH219-"), "rx": rx, "dur": dur, "r": round(size, 1),
                        "a0": 2 * math.pi * j / len(group) + 0.6 + k * 0.9})
        i += n
    return out


def pos(p, a):
    """Yörüngedeki a açısının ekrandaki yeri ve derinliği (1 önde, -1 arkada)."""
    x, y, t = p["rx"] * math.cos(a), p["rx"] * INCL * math.sin(a), math.radians(TILT)
    return CX + x * math.cos(t) - y * math.sin(t), CY + x * math.sin(t) + y * math.cos(t), math.sin(a)


def anim(attr, values, dur, kind=None):
    tag = f'animateTransform attributeName="transform" type="{kind}"' if kind else f'animate attributeName="{attr}"'
    return f'<{tag} values="{";".join(values)}" dur="{dur}s" repeatCount="indefinite"/>'


def planet(p, i):
    r, dur = p["r"], p["dur"]
    samples = [pos(p, p["a0"] + 2 * math.pi * s / STEPS) for s in range(STEPS + 1)]
    light, prev = [], None
    for x, y, _ in samples:  # aydınlık yüz hep karadeliğe bakar
        a = math.degrees(math.atan2(CY - y, CX - x))
        while prev is not None and a < prev - 180:
            a += 360
        light.append(f"{a:.1f}")
        prev = a
    move = anim("", [f"{x:.1f} {y:.1f}" for x, y, _ in samples], dur, "translate")
    scale = anim("", [f"{1 + 0.22 * z:.3f}" for *_, z in samples], dur, "scale")
    ring = (f'<ellipse rx="{r * 1.9:.1f}" ry="{r * 0.5:.1f}" fill="none" stroke="{COLORS[i % 10][0]}" stroke-width="2.2" opacity="0.8" '
            f'transform="rotate(-18)"{{}}/>') if i % 4 == 0 else ""
    back, front = (ring.format(""), ring.format(f' pathLength="2" stroke-dasharray="1 1"')) if ring else ("", "")
    x0, y0, z0 = samples[0]
    return (f'<g transform="translate({x0:.1f} {y0:.1f})">{move}'
            f'<g transform="scale({1 + 0.22 * z0:.3f})">{scale}'
            f'<circle r="{r * 2.2:.1f}" fill="{COLORS[i % 10][1]}" opacity="0.35" filter="url(#blur6)"/>{back}'
            f'<circle r="{r}" fill="{COLORS[i % 10][1]}"/>'
            f'<path d="M{-r * .94:.1f} {-r * .33:.1f}H{r * .94:.1f}M{-r * .97:.1f} {r * .2:.1f}H{r * .97:.1f}" stroke="{COLORS[i % 10][0]}" stroke-width="{r * .16:.1f}" opacity="0.4"/>'
            f'<g transform="rotate({light[0]})">{anim("", light, dur, "rotate")}<circle r="{r * 1.02:.1f}" fill="url(#shade)"/></g>{front}</g>'
            f'<text y="{r * 1.25 + 19:.0f}" text-anchor="middle" font-size="17" font-weight="600" fill="#f5e9ff" stroke="#07030f" stroke-width="4" '
            f'paint-order="stroke" stroke-linejoin="round">{html.escape(p["name"])}</text></g>')


def orbit(rx, dur, planets):
    """Yörünge çizgisi ve her gezegenin arkasında sönen iz."""
    tails = []
    for p, i in planets:
        segs = []
        for s in range(14):
            a1, a2 = -s * 0.045, -(s + 1) * 0.045
            segs.append(f'<path d="M{rx * math.cos(a1):.1f} {rx * math.sin(a1):.1f}L{rx * math.cos(a2):.1f} {rx * math.sin(a2):.1f}" opacity="{0.75 * (1 - s / 14) ** 1.5:.2f}"/>')
        a = math.degrees(p["a0"])
        tails.append(f'<g transform="rotate({a:.1f})" stroke="{COLORS[i % 10][0]}" stroke-width="3.4">{anim("", [f"{a:.1f}", f"{a + 360:.1f}"], dur, "rotate")}{"".join(segs)}</g>')
    return (f'<g transform="translate({CX} {CY}) rotate({TILT}) scale(1 {INCL})" fill="none">'
            f'<circle r="{rx}" stroke="{SOFT}" stroke-width="1.3" stroke-dasharray="3 7" opacity="0.35"/>{"".join(tails)}</g>')


def system(repos):
    rng = random.Random(41)
    planets = [(p, i) for i, p in enumerate(place(repos))]
    orbits = "".join(orbit(rx, dur, [q for q in planets if q[0]["rx"] == rx]) for rx, dur, _ in RINGS)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Repo yörüngesi: karadeliğin çevresinde dönen {len(planets)} repo">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#05020f"/><stop offset="0.5" stop-color="#0d0420"/><stop offset="1" stop-color="#22082c"/></linearGradient>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{VIOLET}"/><stop offset="0.35" stop-color="{MAGENTA}"/><stop offset="0.7" stop-color="{ORANGE}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>
    <linearGradient id="trail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
    <radialGradient id="shade" cx="0.85" cy="0.5" r="0.95"><stop offset="0" stop-color="#fff4d6" stop-opacity="0.65"/><stop offset="0.3" stop-color="#fff4d6" stop-opacity="0"/><stop offset="0.55" stop-color="#05020f" stop-opacity="0.25"/><stop offset="1" stop-color="#05020f" stop-opacity="0.88"/></radialGradient>
    <filter id="soft" {R}><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="blur6" {R}><feGaussianBlur stdDeviation="6"/></filter>
    <filter id="blur70" {R}><feGaussianBlur stdDeviation="70"/></filter>
    <clipPath id="card"><rect x="3" y="3" width="{W - 6}" height="{H - 6}" rx="20"/></clipPath>
    <style>
      .tw {{ animation: tw 3s ease-in-out infinite; }}
      @keyframes tw {{ 0%,100% {{ opacity: .2 }} 50% {{ opacity: 1 }} }}
      .shoot {{ animation: shoot 7s linear infinite; opacity: 0; }}
      @keyframes shoot {{ 0% {{ transform: translate(0,0); opacity: 0 }} 3% {{ opacity: 1 }} 15% {{ transform: translate(var(--dx),var(--dy)); opacity: 0 }} 100% {{ transform: translate(var(--dx),var(--dy)); opacity: 0 }} }}
      .flow {{ animation: flow 6s linear infinite; }}
      @keyframes flow {{ to {{ stroke-dashoffset: var(--L) }} }}
      .breath {{ animation: breath 4s ease-in-out infinite; }}
      @keyframes breath {{ 0%,100% {{ opacity: .65 }} 50% {{ opacity: 1 }} }}
      text {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; }} .mono {{ font-family: 'Cascadia Code', Consolas, 'Courier New', monospace; }}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="url(#sky)"/>
    <ellipse cx="230" cy="180" rx="300" ry="150" fill="{VIOLET}" opacity="0.36" filter="url(#blur70)"/>
    <ellipse cx="1000" cy="540" rx="300" ry="150" fill="{MAGENTA}" opacity="0.22" filter="url(#blur70)"/>
    {stars(rng, W, H, 260, 34)}
    {meteors(rng, W, 400, 5)}
    {orbits}
    {black_hole(CX, CY, 40, outer=3.7, incl=0.2, tilt=TILT, n=26)}
    {"".join(planet(p, i) for p, i in planets)}
  </g>
  <rect x="3" y="3" width="{W - 6}" height="{H - 6}" rx="20" fill="none" stroke="url(#edge)" stroke-width="2.5" filter="url(#soft)"/>
  <text x="36" y="50" font-size="18" fill="{SOFT}" letter-spacing="6" class="mono">R E P O ✦ Y Ö R Ü N G E S İ</text>
  <text x="{W / 2}" y="{H - 24}" text-anchor="middle" font-size="15" fill="{SOFT}" opacity="0.85" class="mono">{len(planets)} repo · karadeliğe yakın: son güncellenen · büyük gezegen: büyük repo</text>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(system(fetch(a.user)), encoding="utf-8")
    print("yazıldı:", out)


if __name__ == "__main__":
    main()
