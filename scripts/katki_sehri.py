"""Katkı şehri: son bir yılın GitHub katkı takvimini, karadelikli bir gece şehrine çevirir.

Her bina bir hafta: yüksekliği o haftanın katkısına göre artar, her yanan pencere bir katkıdır.
Kullanım:
  GITHUB_TOKEN=... python katki_sehri.py --user <kullanıcı> --out city/katki-sehri.svg --seri city/seri.svg
  python katki_sehri.py --json takvim.json --out katki-sehri.svg   (çevrimdışı deneme)
Yalnızca Python standart kütüphanesini kullanır.
"""
import argparse
import datetime as dt
import json
import math
import os
import random
import urllib.request
from pathlib import Path

GOLD, ORANGE, MAGENTA, VIOLET = "#ffd166", "#ff8a00", "#ff2e88", "#7b2cff"
TEXT, SOFT = "#f5e9ff", "#d9c7f0"
AYLAR_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
AYLAR_UZUN = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
QUERY = ("query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{"
         "totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}")
R = 'filterUnits="userSpaceOnUse" x="-600" y="-600" width="2600" height="1600"'


def fetch(user, token):
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                                          "Time-Zone": "Europe/Istanbul"})  # günler Türkiye saatine göre
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def calendar(data):
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


# --- gökyüzü parçaları ---------------------------------------------------------

def stars(rng, w, h, n_dim, n_tw):
    out = ['<g fill="#f5e9ff">']
    out += [f'<circle cx="{rng.uniform(0, w):.0f}" cy="{rng.uniform(0, h):.0f}" r="{rng.choice([0.6, 0.8, 1, 1.2])}" opacity="{rng.uniform(.3, .9):.2f}"/>'
            for _ in range(n_dim)]
    out.append('</g><g filter="url(#soft)">')
    out += [f'<circle class="tw" style="animation-delay:{rng.uniform(0, 3):.1f}s;animation-duration:{rng.uniform(2, 4):.1f}s" '
            f'cx="{rng.uniform(10, w - 10):.0f}" cy="{rng.uniform(10, h):.0f}" r="{rng.uniform(1.2, 2.2):.1f}" '
            f'fill="{rng.choice(["#ffffff", "#ffffff", GOLD, ORANGE, MAGENTA])}"/>' for _ in range(n_tw)]
    out.append('</g>')
    return "".join(out)


def meteors(rng, w, h, n):
    out = []
    for _ in range(n):
        x, y = rng.uniform(-40, w * 0.75), rng.uniform(-10, h * 0.4)
        dx = rng.uniform(0.25, 0.4) * w
        dy = min(dx * rng.uniform(0.12, 0.3), h)
        tail = min(140, dx * 0.3)
        tx, ty = x + tail, y + tail * dy / dx
        out.append(f'<g class="shoot" style="--dx:{dx:.0f}px;--dy:{dy:.0f}px;animation-delay:{rng.uniform(0, 8):.1f}s;animation-duration:{rng.uniform(5, 10):.1f}s">'
                   f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{tx:.0f}" y2="{ty:.0f}" stroke="url(#trail)" stroke-width="2" stroke-linecap="round"/>'
                   f'<circle cx="{tx:.0f}" cy="{ty:.0f}" r="2.2" fill="#fff" filter="url(#soft)"/></g>')
    return "".join(out)


def black_hole(cx, cy, r, outer=4.0, incl=0.1, tilt=-6, n=26, seed=1):
    """İnce disk, bükülen ışık halkası, Doppler parlaması, foton halkası ve gölge."""
    rng = random.Random(seed)
    inner, R_out = 1.55, outer * r
    bands = [("#fff7e6", "#ffe1a1"), ("#ffd27a", "#ffb04d"), ("#ff9a3c", "#ff7a1a"), ("#e8590c", "#9a2a0a")]
    defs = [f'<linearGradient id="bhd{b}" gradientUnits="userSpaceOnUse" x1="{cx - R_out:.0f}" y1="0" x2="{cx + R_out:.0f}" y2="0">'
            f'<stop offset="0" stop-color="{base}" stop-opacity="0.55"/><stop offset="0.28" stop-color="{hot}"/>'
            f'<stop offset="0.5" stop-color="{base}" stop-opacity="0.9"/><stop offset="0.78" stop-color="{base}" stop-opacity="0.45"/>'
            f'<stop offset="1" stop-color="{base}" stop-opacity="0.12"/></linearGradient>' for b, (hot, base) in enumerate(bands)]
    L = 1.75 * r
    defs.append(f'<linearGradient id="bhl" gradientUnits="userSpaceOnUse" x1="0" y1="{cy - L:.0f}" x2="0" y2="{cy + L:.0f}">'
                f'<stop offset="0" stop-color="#fff1cf" stop-opacity="0.95"/><stop offset="0.3" stop-color="#ffb04d" stop-opacity="0.8"/>'
                f'<stop offset="0.47" stop-color="#ff7a1a" stop-opacity="0.15"/><stop offset="0.53" stop-color="#ff7a1a" stop-opacity="0.1"/>'
                f'<stop offset="0.75" stop-color="#ff8a2a" stop-opacity="0.18"/><stop offset="1" stop-color="#ffcf7a" stop-opacity="0.32"/></linearGradient>')
    defs.append(f'<radialGradient id="bhg" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffb04d" stop-opacity="0.45"/>'
                f'<stop offset="0.35" stop-color="#ff7a1a" stop-opacity="0.18"/><stop offset="0.7" stop-color="{MAGENTA}" stop-opacity="0.06"/>'
                f'<stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>')

    def strands(front):
        out = []
        for k in range(n):
            f = k / (n - 1)
            rr = r * (inner + (outer - inner) * f ** 1.15)
            ry, band = rr * incl, min(3, int(f * 4))
            sw = max(0.5, r * (outer - inner) / n * rng.uniform(0.7, 1.2))
            d = f"M{cx - rr:.1f} {cy} A{rr:.1f} {ry:.1f} 0 0 {0 if front else 1} {cx + rr:.1f} {cy}"
            op = (0.95 if k == 0 else rng.uniform(0.35, 0.75)) * (1 - 0.35 * f)
            out.append(f'<path d="{d}" fill="none" stroke="url(#bhd{band})" stroke-width="{sw:.2f}" opacity="{op:.2f}"/>')
            dl = [rng.uniform(1, 9) * r / 40 + 0.6 for _ in range(8)]
            out.append(f'<path class="flow" style="--L:{(1 if front else -1) * sum(dl) * 3:.1f}px;animation-duration:{2 + 9 * f ** 1.5 + rng.uniform(0, .8):.1f}s" '
                       f'd="{d}" fill="none" stroke="url(#bhd{max(0, band - 1)})" stroke-width="{sw * 0.45:.2f}" '
                       f'stroke-dasharray="{" ".join(f"{x:.1f}" for x in dl)}" stroke-linecap="round" opacity="{min(1, op + 0.1):.2f}"/>')
        return "".join(out)

    lens = "".join(f'<ellipse cx="{cx}" cy="{cy}" rx="{r * (1.08 + 0.1 * k) * 1.02:.1f}" ry="{r * (1.08 + 0.1 * k) * 0.93:.1f}" fill="none" '
                   f'stroke="url(#bhl)" stroke-width="{max(0.6, r * rng.uniform(0.07, 0.12)):.2f}" opacity="{rng.uniform(0.5, 0.9):.2f}"/>' for k in range(4))
    return (f'<defs>{"".join(defs)}</defs><g transform="rotate({tilt} {cx} {cy})">'
            f'<circle class="breath" cx="{cx}" cy="{cy}" r="{R_out * 1.25:.0f}" fill="url(#bhg)"/>'
            f'<g filter="url(#blur6)" opacity="0.7">{strands(False)}</g>{strands(False)}'
            f'<g filter="url(#blur6)">{lens}{lens}</g><g opacity="0.75">{lens}</g>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 1.035:.2f}" fill="none" stroke="#fff6e0" stroke-width="{r * 0.05:.2f}" filter="url(#soft)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#000"/>'
            f'<g filter="url(#blur6)" opacity="0.7">{strands(True)}</g>{strands(True)}</g>')


# --- şehir ---------------------------------------------------------------------

def city(cal, w=1200, h=440):
    rng = random.Random(2026)
    weeks = cal["weeks"]
    days = [d for wk in weeks for d in wk["contributionDays"]]
    weekly = [sum(d["contributionCount"] for d in wk["contributionDays"]) for wk in weeks]
    peak = max(1, max(weekly))
    total = cal["totalContributions"]
    busiest = max(days, key=lambda d: d["contributionCount"])
    active = sum(1 for d in days if d["contributionCount"] > 0)
    bd = dt.date.fromisoformat(busiest["date"])
    first_d, last_d = dt.date.fromisoformat(days[0]["date"]), dt.date.fromisoformat(days[-1]["date"])

    # arka sıra: ışıksız süs silüet (veri taşımaz, o yüzden hiç pencere yanmaz)
    back = []
    x = -10
    while x < w:
        bw = rng.uniform(34, 70)
        bh = rng.uniform(70, 175)
        y = h - bh
        back.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="url(#bbk)"/>')
        if rng.random() < 0.3:
            back.append(f'<rect x="{x + bw * 0.35:.1f}" y="{y - 10:.1f}" width="{bw * 0.3:.1f}" height="10" fill="url(#bbk)"/>')
        x += bw + rng.uniform(-6, 4)

    # ön sıra: her bina bir hafta; her yanan pencere bir katkı
    slot = (w - 20) / len(weeks)
    top5 = set(sorted(range(len(weeks)), key=lambda i: -weekly[i])[:5])
    front = []
    for i, c in enumerate(weeks):
        c = weekly[i]
        bw = round(slot - rng.uniform(1, 4))
        x = 10 + i * slot + (slot - bw) / 2
        cols = 3 if bw >= 17 else 2
        bh = (42 + 180 * math.sqrt(c / peak)) if c else rng.choice([rng.uniform(18, 40), rng.uniform(30, 60), rng.uniform(45, 80)])
        y = h - bh
        g = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" fill="url(#bld)"/>']
        if c:
            g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="1.5" fill="{ORANGE}" opacity="{0.4 + 0.5 * c / peak:.2f}" filter="url(#soft)"/>')
        # pencere ızgarası
        gx = [x + (bw - (cols * 3 + (cols - 1) * 3)) / 2 + k * 6 for k in range(cols)]
        slots = [(px, fy) for fy in range(int(y) + 7, h - 7, 7) for px in gx]
        lit = set(rng.sample(range(len(slots)), min(c, len(slots)))) if c else set()
        for k, (px, fy) in enumerate(slots):
            if k in lit:
                col = rng.choices([GOLD, ORANGE, "#ffe9b0", MAGENTA], [50, 22, 18, 10])[0]
                flick = (' class="flk" style="animation-delay:%.1fs;animation-duration:%.1fs"' % (rng.uniform(0, 6), rng.uniform(3, 7))) if rng.random() < 0.12 else ""
                g.append(f'<rect{flick} x="{px:.1f}" y="{fy}" width="3" height="3.5" fill="{col}"/>')
            elif c:
                g.append(f'<rect x="{px:.1f}" y="{fy}" width="3" height="3.5" fill="#24163f"/>')
        # çatı ayrıntıları
        if i in top5 and c:
            ax = x + bw / 2
            g.append(f'<line x1="{ax:.1f}" y1="{y:.1f}" x2="{ax:.1f}" y2="{y - 14:.1f}" stroke="#8a7aa8" stroke-width="1.2"/>')
            g.append(f'<circle class="beacon" style="animation-delay:{rng.uniform(0, 1.5):.1f}s" cx="{ax:.1f}" cy="{y - 15:.1f}" r="2" fill="#ff3b3b" filter="url(#soft)"/>')
            g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" fill="none" stroke="{MAGENTA}" stroke-width="0.8" opacity="0.55" filter="url(#soft)"/>')
        elif not c and rng.random() < 0.25:
            g.append(f'<rect x="{x + bw * 0.3:.1f}" y="{y - 6:.1f}" width="{bw * 0.4:.1f}" height="6" fill="url(#bld)"/>')
        if i == len(weeks) - 1:
            g.append(f'<rect class="today" x="{x - 1.5:.1f}" y="{y - 1.5:.1f}" width="{bw + 3}" height="{bh + 3:.1f}" fill="none" stroke="{GOLD}" stroke-width="1.2" filter="url(#soft)"/>')
        wk0 = dt.date.fromisoformat(weeks[i]["contributionDays"][0]["date"])
        g.append(f'<title>{wk0:%d.%m.%Y} haftası: {c} katkı</title>')
        front.append(f'<g>{"".join(g)}</g>')

    months, seen = [], set()
    for i, wk in enumerate(weeks):
        d0 = dt.date.fromisoformat(wk["contributionDays"][-1]["date"])
        if d0.day <= 7 and (d0.year, d0.month) not in seen:
            seen.add((d0.year, d0.month))
            months.append(f'<text x="{10 + i * slot + slot / 2:.0f}" y="{h - 9}" text-anchor="middle" font-size="10" fill="{SOFT}" opacity="0.7" class="mono">{AYLAR_KISA[d0.month - 1]}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Katkı şehri: son bir yılda {total} katkı; her bina bir hafta, her yanan pencere bir katkı">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#05020f"/><stop offset="0.5" stop-color="#12062a"/><stop offset="1" stop-color="#2a0a33"/>
    </linearGradient>
    <linearGradient id="bld" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#140a2b"/><stop offset="1" stop-color="#07030f"/>
    </linearGradient>
    <linearGradient id="bbk" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1f1240"/><stop offset="1" stop-color="#110826"/>
    </linearGradient>
    <linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{MAGENTA}" stop-opacity="0"/><stop offset="1" stop-color="{MAGENTA}" stop-opacity="0.22"/>
    </linearGradient>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{VIOLET}"/><stop offset="0.35" stop-color="{MAGENTA}"/><stop offset="0.7" stop-color="{ORANGE}"/><stop offset="1" stop-color="{GOLD}"/>
    </linearGradient>
    <linearGradient id="ttl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GOLD}"/><stop offset="0.5" stop-color="{ORANGE}"/><stop offset="1" stop-color="{MAGENTA}"/></linearGradient>
    <linearGradient id="trail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
    <filter id="soft" {R}><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="neon" {R}><feGaussianBlur in="SourceGraphic" stdDeviation="9" result="b1"/><feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b2"/><feMerge><feMergeNode in="b1"/><feMergeNode in="b2"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="blur6" {R}><feGaussianBlur stdDeviation="6"/></filter>
    <filter id="blur30" {R}><feGaussianBlur stdDeviation="30"/></filter>
    <clipPath id="card"><rect x="3" y="3" width="{w - 6}" height="{h - 6}" rx="20"/></clipPath>
    <style>
      .tw {{ animation: tw 3s ease-in-out infinite; }}
      @keyframes tw {{ 0%,100% {{ opacity: .2 }} 50% {{ opacity: 1 }} }}
      .shoot {{ animation: shoot 7s linear infinite; opacity: 0; }}
      @keyframes shoot {{ 0% {{ transform: translate(0,0); opacity: 0 }} 3% {{ opacity: 1 }} 15% {{ transform: translate(var(--dx),var(--dy)); opacity: 0 }} 100% {{ transform: translate(var(--dx),var(--dy)); opacity: 0 }} }}
      .flow {{ animation: flow 6s linear infinite; }}
      @keyframes flow {{ to {{ stroke-dashoffset: var(--L) }} }}
      .breath {{ animation: breath 4s ease-in-out infinite; }}
      @keyframes breath {{ 0%,100% {{ opacity: .65 }} 50% {{ opacity: 1 }} }}
      .flk {{ animation: flk 5s steps(1) infinite; }}
      @keyframes flk {{ 0%,100% {{ opacity: 1 }} 40% {{ opacity: .15 }} 70% {{ opacity: 1 }} }}
      .beacon {{ animation: beacon 1.6s ease-in-out infinite; }}
      .today {{ animation: beacon 2s ease-in-out infinite; }}
      @keyframes beacon {{ 0%,100% {{ opacity: .15 }} 50% {{ opacity: 1 }} }}
      text {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; }} .mono {{ font-family: 'Cascadia Code', Consolas, 'Courier New', monospace; }}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{w}" height="{h}" fill="url(#sky)"/>
    <ellipse cx="200" cy="110" rx="330" ry="150" fill="{VIOLET}" opacity="0.32" filter="url(#blur30)"/>
    <ellipse cx="1000" cy="80" rx="320" ry="130" fill="{MAGENTA}" opacity="0.18" filter="url(#blur30)"/>
    {stars(rng, w, h - 120, 150, 26)}
    {meteors(rng, w, 200, 7)}
    {black_hole(175, 105, 26, outer=4.3, incl=0.1, tilt=-7, n=26)}
    <rect y="{h - 200}" width="{w}" height="200" fill="url(#haze)"/>
    {"".join(back)}
    {"".join(front)}
    {"".join(months)}
  </g>
  <rect x="3" y="3" width="{w - 6}" height="{h - 6}" rx="20" fill="none" stroke="url(#edge)" stroke-width="2.5" filter="url(#soft)"/>
  <text x="{w / 2}" y="52" text-anchor="middle" font-size="16" fill="{SOFT}" letter-spacing="8" class="mono">K A T K I ✦ Ş E H R İ</text>
  <text x="{w / 2}" y="112" text-anchor="middle" font-size="56" font-weight="900" fill="url(#ttl)" filter="url(#neon)" opacity="0.85">{total} katkı</text>
  <text x="{w / 2}" y="112" text-anchor="middle" font-size="56" font-weight="900" fill="url(#ttl)">{total} katkı</text>
  <text x="{w / 2}" y="146" text-anchor="middle" font-size="18" fill="{GOLD}">{active} aktif gün · en yoğun gün {bd.day} {AYLAR_UZUN[bd.month - 1]}: {busiest["contributionCount"]} katkı</text>
  <text x="{w / 2}" y="172" text-anchor="middle" font-size="13" fill="{SOFT}" opacity="0.8" class="mono">{first_d:%d.%m.%Y} – {last_d:%d.%m.%Y} · her bina bir hafta · her yanan pencere bir katkı</text>
</svg>
"""


# --- seri kartı -----------------------------------------------------------------

def streak(cal):
    """Toplam katkı, güncel seri ve en uzun seri; şehirle aynı veriden çizilir."""
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for wk in cal["weeks"] for d in wk["contributionDays"]]
    runs, run = [], []
    for d, c in days:
        if c:
            run.append(d)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    # bugün henüz katkı yoksa dün biten seri de sürüyor sayılır
    current = runs[-1] if runs and (days[-1][0] - runs[-1][-1]).days <= 1 else []
    longest = max(runs, key=len, default=[])

    def gun(d):
        return f"{d.day} {AYLAR_KISA[d.month - 1]}"

    def aralik(r):
        return "–" if not r else gun(r[0]) if len(r) == 1 else f"{gun(r[0])} – {gun(r[-1])}"

    def panel(x, value, label, sub):
        return (f'<text x="{x}" y="80" font-size="28" font-weight="700" fill="{MAGENTA}">{value}</text>'
                f'<text x="{x}" y="114" font-size="14" fill="{TEXT}">{label}</text>'
                f'<text x="{x}" y="144" font-size="12" fill="{SOFT}">{sub}</text>')

    total = cal["totalContributions"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 195" width="495" height="195" role="img" aria-label="Son bir yılda {total} katkı, güncel seri {len(current)} gün, en uzun seri {len(longest)} gün">
  <defs>
    <linearGradient id="bg" gradientTransform="rotate(30)"><stop offset="0" stop-color="#000000"/><stop offset="1" stop-color="#1a0624"/></linearGradient>
    <mask id="gap"><rect width="495" height="195" fill="#fff"/><ellipse cx="247.5" cy="32" rx="13" ry="18" fill="#000"/></mask>
    <style>text {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; text-anchor: middle; }}</style>
  </defs>
  <rect width="495" height="195" rx="4.5" fill="url(#bg)"/>
  <path d="M165 28V170M330 28V170" stroke="{MAGENTA}" opacity="0.8"/>
  {panel(82.5, total, "Toplam Katkı", "son bir yıl")}
  {panel(412.5, len(longest), "En Uzun Seri", aralik(longest))}
  <circle cx="247.5" cy="71" r="40" fill="none" stroke="{ORANGE}" stroke-width="5" mask="url(#gap)"/>
  <path d="M249 19.5c.7 2.7.7 4.8.7 4.8 0 2.6-1.7 4.7-4.3 4.7-2.600 0-4.600-2.100-4.600-4.700l0-.5c-2.500 3-4 6.900-4 11.100 0 5.500 4.500 10 10 10s10-4.500 10-10c0-6.700-3.200-12.800-7.800-15.400zM246.500 41c-2.200 0-4-1.700-4-3.900 0-2 1.300-3.400 3.500-3.900 2.200-.4 4.500-1.500 5.800-3.200.5 1.600.7 3.300.7 5 0 3.300-2.700 6-6 6z" fill="{GOLD}"/>
  <text x="247.5" y="81" font-size="28" font-weight="700" fill="{GOLD}">{len(current)}</text>
  <text x="247.5" y="140" font-size="14" font-weight="700" fill="{ORANGE}">Güncel Seri</text>
  <text x="247.5" y="164" font-size="12" fill="{SOFT}">{aralik(current)}</text>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user")
    ap.add_argument("--json", help="önceden indirilmiş takvim (çevrimdışı deneme)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seri", help="seri kartının yazılacağı dosya")
    a = ap.parse_args()
    if a.json:
        data = json.loads(Path(a.json).read_text(encoding="utf-8"))
    else:
        data = fetch(a.user, os.environ["GITHUB_TOKEN"])
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(city(calendar(data)), encoding="utf-8")
    print("yazıldı:", out)
    if a.seri:
        Path(a.seri).write_text(streak(calendar(data)), encoding="utf-8")
        print("yazıldı:", a.seri)


if __name__ == "__main__":
    main()
