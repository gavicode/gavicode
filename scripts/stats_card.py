"""Painel de estatísticas do perfil (SVG animado) com dados reais do GitHub.

Só olha repositórios PÚBLICOS do usuário (nunca lista nome de repo privado).
Mostra: contribuições do ano, sequência atual e maior, commits por hora
(horário de Brasília), linguagens e o que o ano teve (commits, PRs, issues...).

Uso:
  python scripts/stats_card.py --user gavicode --out dist   (lê GITHUB_TOKEN)
  python scripts/stats_card.py --sample --out dist          (dados fictícios)
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import random
import urllib.parse
import urllib.request
from pathlib import Path

BRT = dt.timezone(dt.timedelta(hours=-3))
SANS = "font-family:ui-monospace,SFMono-Regular,'Cascadia Code','JetBrains Mono',Menlo,Consolas,monospace"
MONO = "font-family:ui-monospace,SFMono-Regular,'Cascadia Code',Menlo,Consolas,monospace"
INDIGO, INDIGO_L, CYAN, PINK, GREEN, MUTED = "#4ade80", "#86efac", "#67e8f9", "#fbbf24", "#4ade80", "#93a99a"


# ------------------------------------------------------------------ dados
def _req(url: str, token: str, body: dict | None = None):
    headers = {"Authorization": f"bearer {token}", "User-Agent": "profile-stats", "Accept": "application/vnd.github+json"}
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as r:
        return json.loads(r.read())


QUERY = """query($login:String!){ user(login:$login){
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    totalPullRequestReviewContributions totalRepositoryContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
  }
  repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false){
    totalCount
    nodes{ name stargazerCount languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } }
  }
}}"""


def fetch(user: str, token: str) -> dict:
    data = _req("https://api.github.com/graphql", token, {"query": QUERY, "variables": {"login": user}})
    if data.get("errors"):
        raise SystemExit(data["errors"])
    u = data["data"]["user"]
    cc = u["contributionsCollection"]
    days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]

    langs: dict[str, list] = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or INDIGO])[0] += e["size"]

    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    hours = [0] * 24
    for repo in u["repositories"]["nodes"]:
        for page in range(1, 11):
            q = urllib.parse.urlencode({"author": user, "since": since, "per_page": 100, "page": page})
            try:
                commits = _req(f"https://api.github.com/repos/{user}/{repo['name']}/commits?{q}", token)
            except Exception:
                break  # repo vazio ou sem acesso: ignora
            for c in commits:
                when = dt.datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00"))
                hours[when.astimezone(BRT).hour] += 1
            if len(commits) < 100:
                break

    return {
        "days": days,
        "total": cc["contributionCalendar"]["totalContributions"],
        "mix": [("Commits", cc["totalCommitContributions"]), ("Pull requests", cc["totalPullRequestContributions"]),
                ("New repositories", cc["totalRepositoryContributions"]), ("Issues", cc["totalIssueContributions"]),
                ("Code reviews", cc["totalPullRequestReviewContributions"])],
        "langs": sorted(((n, s, c) for n, (s, c) in langs.items()), key=lambda x: -x[1]),
        "hours": hours,
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
    }


def sample() -> dict:
    rnd = random.Random(4)
    start = dt.date.today() - dt.timedelta(days=364)
    days = [((start + dt.timedelta(days=i)).isoformat(), rnd.choice([0, 0, 1, 3, 5, 8, 12])) for i in range(365)]
    for i in range(1, 30):
        days[-i] = (days[-i][0], days[-i][1] or 2)
    return {"days": days, "total": sum(c for _, c in days),
            "mix": [("Commits", 1450), ("Pull requests", 64), ("New repositories", 21), ("Issues", 9), ("Code reviews", 4)],
            "langs": [("Python", 900, "#3572A5"), ("TypeScript", 600, "#3178c6"), ("PowerShell", 300, "#012456"),
                      ("JavaScript", 200, "#f1e05a"), ("C#", 150, "#178600"), ("TSQL", 90, "#e38c00")],
            "hours": [rnd.randint(0, 60) for _ in range(24)], "repos": 21, "stars": 12}


def streaks(days: list[tuple[str, int]]):
    longest = cur = 0
    best = (None, None)
    run_start = None
    for date, n in days:
        if n > 0:
            if cur == 0:
                run_start = date
            cur += 1
            if cur > longest:
                longest, best = cur, (run_start, date)
        else:
            cur = 0
    # sequência atual: conta para trás; hoje zerado não quebra (o dia ainda não acabou)
    seq = list(days)
    if seq and seq[-1][1] == 0:
        seq = seq[:-1]
    current, cur_start = 0, None
    for date, n in reversed(seq):
        if n == 0:
            break
        current, cur_start = current + 1, date
    return current, cur_start, longest, best


# ------------------------------------------------------------------ desenho
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
L = {  # cada língua escrita do seu jeito, não traduzida linha a linha
    "en": {"title": "GitHub activity", "sub": "@gavicode · last 12 months · updated {d}", "repos": "{n} public repos",
           "stars": "★ {n} stars", "langs_n": "{n} languages", "total": "Total contributions", "today": "today",
           "days": "days", "cur": "Current streak", "since": "since {d}", "none": "starts with the next commit",
           "best": "matches the longest one", "togo": "{n} days to beat the record", "long": "Longest streak",
           "hours": "Commits by hour", "tz": "Brasília time (UTC−3)", "peak": "peak", "top": "Top languages",
           "languages": "languages", "mix": "What the year was made of",
           "mix_l": ["Commits", "Pull requests", "New repositories", "Issues", "Code reviews"],
           "t": "GitHub activity of @gavicode: {a} contributions in the last year, current streak {b} days, longest {c} days"},
    "pt": {"title": "Atividade no GitHub", "sub": "@gavicode · últimos 12 meses · atualizado em {d}", "repos": "{n} repos públicos",
           "stars": "★ {n} estrelas", "langs_n": "{n} linguagens", "total": "Contribuições no ano", "today": "hoje",
           "days": "dias", "cur": "Sequência atual", "since": "desde {d}", "none": "começa no próximo commit",
           "best": "empatada com a maior", "togo": "faltam {n} dias pro recorde", "long": "Maior sequência",
           "hours": "Commits por hora", "tz": "horário de Brasília (UTC−3)", "peak": "pico", "top": "Linguagens mais usadas",
           "languages": "linguagens", "mix": "Do que o ano foi feito",
           "mix_l": ["Commits", "Pull requests", "Repos novos", "Issues", "Revisões de PR"],
           "t": "Atividade de @gavicode no GitHub: {a} contribuições no último ano, sequência atual de {b} dias, maior de {c} dias"},
}
LANG = "en"


def num(n: int) -> str:
    return f"{n:,}".replace(",", ".") if LANG == "pt" else f"{n:,}"


def fmt_date(iso: str | None) -> str:
    if not iso:
        return "-"
    d = dt.date.fromisoformat(iso) if isinstance(iso, str) else iso
    if LANG == "pt":
        return f"{d.day} {MESES[d.month-1]} {d.year}"
    return d.strftime("%b %d, %Y").replace(" 0", " ")


def panel(x, y, w, h, title=None, sub=None):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="#0e1511" fill-opacity=".85" stroke="#1d2b22"/>'
    if title:
        s += f'<text class="sans" x="{x+30}" y="{y+44}" font-size="20" font-weight="700" fill="#e6f3ea">{html.escape(title)}</text>'
    if sub:
        s += f'<text class="sans" x="{x+w-30}" y="{y+44}" font-size="15" fill="{MUTED}" text-anchor="end">{html.escape(sub)}</text>'
    return s


def build(d: dict, lang: str = "en") -> str:
    global LANG
    LANG = lang
    t = L[lang]
    W, H = 1600, 1010
    days = d["days"]
    current, cur_start, longest, (l_start, l_end) = streaks(days)
    first = days[0][0] if days else None
    today = fmt_date(dt.datetime.now(BRT).date())

    # sparkline semanal
    weekly = [sum(c for _, c in days[i:i + 7]) for i in range(0, len(days), 7)]
    mx = max(weekly) or 1
    sx0, sx1, sy0, sy1 = 90, 490, 330, 268
    pts = [(sx0 + i * (sx1 - sx0) / max(len(weekly) - 1, 1), sy0 - (v / mx) * (sy0 - sy1)) for i, v in enumerate(weekly)]
    spark = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = spark + f" L{sx1} {sy0} L{sx0} {sy0} Z"
    spark_len = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) + 10

    # anel da sequência
    rcx, rcy, rr = 680, 245, 74
    circ = 2 * math.pi * rr
    frac = min(current / longest, 1) if longest else 0

    # barras por hora
    hours = d["hours"]
    hmax = max(hours) or 1
    peak = sorted(range(24), key=lambda h: -hours[h])[:3]
    bx0, bw, bgap, base, bh = 110, 44, 14.5, 640, 170
    bars = []
    for h, v in enumerate(hours):
        x = bx0 + h * (bw + bgap)
        hh = max(4, v / hmax * bh)
        hot = h in peak and v > 0
        fill = "url(#hot)" if hot else "url(#cool)"
        bars.append(f'<rect class="bar" x="{x:.1f}" y="{base-hh:.1f}" width="{bw}" height="{hh:.1f}" rx="7" fill="{fill}" '
                    f'style="animation-delay:{h*0.04:.2f}s"/>')
        if h % 3 == 0:
            bars.append(f'<text class="mono" x="{x+bw/2:.1f}" y="{base+28}" font-size="14" fill="{MUTED}" text-anchor="middle">{h:02d}h</text>')
    for g in range(4):
        gy = base - bh * g / 3
        bars.append(f'<line x1="{bx0-10}" x2="{bx0+24*(bw+bgap)-bgap+10}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="#1d2b22" stroke-dasharray="3 6"/>')
    if peak and hours[peak[0]] > 0:
        p = min(peak)
        q = max(peak)
        px = bx0 + p * (bw + bgap)
        pw = (q - p) * (bw + bgap) + bw
        bars.append(f'<rect x="{px-6:.1f}" y="{base-bh-44}" width="{pw+12:.1f}" height="{bh+50}" rx="12" fill="{CYAN}" fill-opacity=".06" stroke="{CYAN}" stroke-opacity=".25"/>'
                    f'<text class="sans" x="{px+pw/2:.1f}" y="{base-bh-20}" font-size="14" font-weight="700" fill="{CYAN}" text-anchor="middle">{t['peak']}</text>')

    # donut de linguagens
    langs = d["langs"][:6]
    tot = sum(s for _, s, _ in langs) or 1
    dcx, dcy, drr = 620, 855, 86
    dc = 2 * math.pi * drr
    seg, acc = [], 0.0
    legend = []
    for i, (name, size, color) in enumerate(langs):
        frac_l = size / tot
        ln = frac_l * dc
        seg.append(f'<circle cx="{dcx}" cy="{dcy}" r="{drr}" fill="none" stroke="{color}" stroke-width="26" '
                   f'stroke-dasharray="0 {dc:.1f}" stroke-dashoffset="{-acc:.1f}" transform="rotate(-90 {dcx} {dcy})">'
                   f'<animate attributeName="stroke-dasharray" from="0 {dc:.1f}" to="{max(ln-3,0.5):.1f} {dc-ln+3:.1f}" dur=".9s" begin="{0.3+i*0.12:.2f}s" fill="freeze"/></circle>')
        acc += ln
        ly = 790 + i * 30
        legend.append(f'<circle cx="100" cy="{ly-5}" r="7" fill="{color}"/>'
                      f'<text class="sans" x="118" y="{ly}" font-size="17" fill="#d8e6dc">{html.escape(name)}</text>'
                      f'<text class="mono" x="410" y="{ly}" font-size="16" fill="{MUTED}" text-anchor="end">{frac_l*100:.0f}%</text>')
    top_lang = langs[0][0] if langs else "-"
    top_pct = langs[0][1] / tot * 100 if langs else 0

    # o que o ano teve
    mix = [(t["mix_l"][i], v) for i, (_, v) in enumerate(d["mix"])]
    mmax = max(v for _, v in mix) or 1
    colors = [INDIGO, CYAN, GREEN, "#fbbf24", PINK]
    mix_svg = []
    for i, (label, v) in enumerate(mix):
        y = 790 + i * 34
        w = max(6, (math.log1p(v) / math.log1p(mmax)) * 330)
        mix_svg.append(f'<text class="sans" x="850" y="{y}" font-size="17" fill="#d8e6dc">{label}</text>'
                       f'<rect x="1030" y="{y-14}" width="340" height="16" rx="8" fill="#132019"/>'
                       f'<rect class="grow" x="1030" y="{y-14}" width="{w:.0f}" height="16" rx="8" fill="{colors[i]}" style="animation-delay:{0.2+i*0.12:.2f}s"/>'
                       f'<text class="mono" x="1500" y="{y}" font-size="17" font-weight="700" fill="#e6f3ea" text-anchor="end">{num(v)}</text>')

    style = f"""
      .sans {{ {SANS}; }} .mono {{ {MONO}; }}
      .bar {{ transform-box: fill-box; transform-origin: bottom; animation: up 1s cubic-bezier(.2,.8,.2,1) both; }}
      @keyframes up {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
      .grow {{ transform-box: fill-box; transform-origin: left; animation: grow 1.1s cubic-bezier(.2,.8,.2,1) both; }}
      @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      .fade {{ animation: fade 1s ease-out both; }}
      @keyframes fade {{ from {{ opacity:0; transform: translateY(10px); }} to {{ opacity:1; transform:none; }} }}
      .spark {{ stroke-dasharray: {spark_len:.0f}; animation: draw 2s ease-out both; }}
      @keyframes draw {{ from {{ stroke-dashoffset: {spark_len:.0f}; }} to {{ stroke-dashoffset: 0; }} }}
      .pulse {{ animation: pulse 1.8s ease-in-out infinite; }}
      @keyframes pulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.3; }} }}
      .shine {{ animation: shine 3s ease-in-out infinite; }}
      @keyframes shine {{ 0%,100% {{ opacity:.5; }} 50% {{ opacity:1; }} }}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}"""

    per = 2 * (W + H)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
  <title id="t">{t['t'].format(a=d['total'], b=current, c=longest)}</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070a08"/><stop offset="1" stop-color="#0b1a10"/></linearGradient>
    <radialGradient id="glow" cx=".5" cy="0" r=".7"><stop offset="0" stop-color="#22c55e" stop-opacity=".25"/><stop offset="1" stop-color="#22c55e" stop-opacity="0"/></radialGradient>
    <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="{INDIGO}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>
    <linearGradient id="cool" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#16a34a"/><stop offset="1" stop-color="{INDIGO_L}"/></linearGradient>
    <linearGradient id="hot" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#0e7490"/><stop offset="1" stop-color="#67e8f9"/></linearGradient>
    <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{INDIGO}" stop-opacity=".45"/><stop offset="1" stop-color="{INDIGO}" stop-opacity="0"/></linearGradient>
    <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{PINK}"/></linearGradient>
    <pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="{INDIGO_L}" fill-opacity=".07"/></pattern>
    <style>{style}</style>
  </defs>
  <rect width="{W}" height="{H}" rx="28" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" rx="28" fill="url(#dots)"/>
  <rect width="{W}" height="{H}" rx="28" fill="url(#glow)"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="27" fill="none" stroke="#1d2b22" stroke-width="2"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="27" fill="none" stroke="url(#edge)" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="{per*0.1:.0f} {per*0.9:.0f}">
    <animate attributeName="stroke-dashoffset" from="0" to="-{per}" dur="12s" repeatCount="indefinite"/></rect>

  <path d="M1 28 A27 27 0 0 1 28 1 H{W-28} A27 27 0 0 1 {W-1} 28 V44 H1 Z" fill="#0e1511"/>
  <line x1="1" y1="44" x2="{W-1}" y2="44" stroke="#1d2b22"/>
  <circle cx="30" cy="23" r="6.5" fill="#fb7185"/><circle cx="52" cy="23" r="6.5" fill="#fbbf24"/><circle cx="74" cy="23" r="6.5" fill="#4ade80"/>
  <text class="mono" x="{W/2}" y="28" font-size="15" fill="{MUTED}" text-anchor="middle">gabriel@gavicode:~$ git log --since="1 year" --stat</text>
  <text class="sans" x="60" y="90" font-size="30" font-weight="800" fill="#e6f3ea"><tspan fill="{GREEN}">#</tspan> {t['title']}</text>
  <text class="sans" x="60" y="118" font-size="15" fill="{MUTED}">{t['sub'].format(d=today)}</text>
  <g class="fade">
    <rect x="1180" y="66" width="180" height="40" rx="20" fill="{INDIGO}" fill-opacity=".12" stroke="{INDIGO}" stroke-opacity=".6"/>
    <text class="sans" x="1270" y="92" font-size="15" font-weight="700" fill="#dcfce7" text-anchor="middle">{t['repos'].format(n=d['repos'])}</text>
    <rect x="1374" y="66" width="166" height="40" rx="20" fill="#fbbf24" fill-opacity=".12" stroke="#fbbf24" stroke-opacity=".6"/>
    <text class="sans" x="1457" y="92" font-size="15" font-weight="700" fill="#fde68a" text-anchor="middle">{t['stars'].format(n=d['stars']) if d['stars'] else t['langs_n'].format(n=len(d['langs']))}</text>
  </g>

  {panel(60, 140, 460, 230)}
  <g class="fade">
    <text class="sans" x="90" y="184" font-size="17" fill="{MUTED}">{t['total']}</text>
    <text class="sans" x="88" y="256" font-size="72" font-weight="800" fill="#e6f3ea">{num(d['total'])}</text>
  </g>
  <path d="{area}" fill="url(#area)" class="fade" style="animation-delay:.8s"/>
  <path class="spark" d="{spark}" fill="none" stroke="{INDIGO_L}" stroke-width="2.5" stroke-linejoin="round"/>
  <text class="sans" x="90" y="356" font-size="14" fill="{GREEN}">{fmt_date(first)} → {t['today']}</text>

  {panel(540, 140, 520, 230)}
  <circle cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="#173323" stroke-width="14"/>
  <circle cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="url(#ring)" stroke-width="14" stroke-linecap="round"
          stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}" transform="rotate(-90 {rcx} {rcy})">
    <animate attributeName="stroke-dashoffset" from="{circ:.1f}" to="{circ*(1-frac):.1f}" dur="1.6s" begin=".2s" fill="freeze"/></circle>
  <circle class="shine" cx="{rcx}" cy="{rcy}" r="{rr+20}" fill="none" stroke="{INDIGO}" stroke-opacity=".3" stroke-dasharray="2 8"/>
  <text class="sans" x="{rcx}" y="{rcy+14}" font-size="48" font-weight="800" fill="#e6f3ea" text-anchor="middle">{current}</text>
  <text class="sans" x="{rcx}" y="{rcy+40}" font-size="14" fill="{MUTED}" text-anchor="middle">{t['days']}</text>
  <g class="fade" style="animation-delay:.3s">
    <circle class="pulse" cx="800" cy="210" r="6" fill="{GREEN if current else MUTED}"/>
    <text class="sans" x="816" y="217" font-size="21" font-weight="800" fill="#e6f3ea">{t['cur']}</text>
    <text class="sans" x="800" y="250" font-size="16" fill="{CYAN}">{t['since'].format(d=fmt_date(cur_start)) if current else t['none']}</text>
    <text class="sans" x="800" y="280" font-size="15" fill="{MUTED}">{t['best'] if current and current >= longest else t['togo'].format(n=max(longest-current, 0))}</text>
  </g>

  {panel(1080, 140, 460, 230)}
  <g class="fade" style="animation-delay:.2s">
    <text class="sans" x="1110" y="184" font-size="17" fill="{MUTED}">{t['long']}</text>
    <text class="sans" x="1108" y="270" font-size="80" font-weight="800" fill="#e6f3ea">{longest}<tspan font-size="26" fill="{MUTED}" font-weight="400"> {t['days']}</tspan></text>
    <text class="sans" x="1110" y="330" font-size="15" fill="{CYAN}">{fmt_date(l_start)} → {fmt_date(l_end)}</text>
  </g>

  {panel(60, 392, 1480, 300, t["hours"], t["tz"])}
  {''.join(bars)}

  {panel(60, 714, 720, 260, t["top"], f"{top_lang} {top_pct:.0f}%")}
  {''.join(legend)}
  {''.join(seg)}
  <text class="sans" x="{dcx}" y="{dcy+8}" font-size="28" font-weight="800" fill="#e6f3ea" text-anchor="middle">{len(d['langs'])}</text>
  <text class="sans" x="{dcx}" y="{dcy+30}" font-size="13" fill="{MUTED}" text-anchor="middle">{t['languages']}</text>

  {panel(800, 714, 740, 260, t["mix"])}
  {''.join(mix_svg)}
</svg>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="gavicode")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    data = sample() if a.sample else fetch(a.user, os.environ["GITHUB_TOKEN"])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "stats.svg").write_text(build(data, "en"), encoding="utf-8")
    (out / "stats-pt.svg").write_text(build(data, "pt"), encoding="utf-8")
    print(f"stats.svg: {data['total']} contribuições, {data['repos']} repos públicos")


if __name__ == "__main__":
    main()
