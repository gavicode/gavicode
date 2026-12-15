"""gavicode-top: um "htop" de mim mesmo, com dados reais do GitHub.

As áreas (automação, segurança, dados) viram medidores de CPU, a atividade
semanal vira o gráfico de carga e os repositórios viram a lista de processos.
Só repositórios públicos entram nas áreas e na lista. Gera top.svg (inglês) e
top-pt.svg (português).

Uso:  GITHUB_TOKEN=... python scripts/top_card.py --user gavicode --out dist
      python scripts/top_card.py --sample --out dist
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import random
import urllib.request
import zlib
from pathlib import Path

MONO = "font-family:ui-monospace,SFMono-Regular,'Cascadia Code','JetBrains Mono',Menlo,Consolas,monospace"
MUTED, DIM, LINE = "#93a99a", "#5d7364", "#1d2b22"
GREEN, AMBER, CYAN, WHITE = "#4ade80", "#fbbf24", "#67e8f9", "#e6f3ea"
AREAS = ["auto", "sec", "data"]
COLOR = {"auto": GREEN, "sec": AMBER, "data": CYAN}
WEEKS = 13
BRT = dt.timezone(dt.timedelta(hours=-3))

REPO_AREA = {
    "queue-health-watchdog": "auto", "OtimizaPC": "auto", "Thunderbird-Outlook": "auto", "infra-ops-playbook": "auto",
    "win-event-triage": "sec", "agent-mcp-guard": "sec", "pii-screenshot-guard": "sec", "lgpd-ropa-kit": "sec",
    "ad-access-audit": "sec",
    "tsql-retail-ops-analytics": "data", "auditor-ibs-cbs": "data", "nfe-toolkit": "data",
    "odata-incremental-sync": "data", "cnpj-alfanumerico": "data",
}
TOPIC_AREA = [
    ("sec", {"security", "seguranca-da-informacao", "ciberseguranca", "cybersecurity", "lgpd", "gdpr", "privacy", "dfir", "devsecops"}),
    ("data", {"sql", "sql-server", "etl", "data-sync", "nfe", "nota-fiscal", "data-analytics", "postgresql"}),
    ("auto", {"automation", "automacao", "devops", "monitoring", "sysadmin", "powershell", "watchdog"}),
]
RUNNER = {"Python": "python3 {r}", "PowerShell": "pwsh ./{r}.ps1", "TypeScript": "node {r}", "JavaScript": "node {r}",
          "TSQL": "sqlcmd -i {r}.sql", "C#": "dotnet {r}.dll"}

L = {
    "en": {
        "bar": "gabriel@gavicode:~$ gavicode-top --since 3mo",
        "meter": {"auto": "automation", "sec": "security", "data": "data"},
        "tasks": "Tasks", "tasks_v": "{r} repos, {a} areas", "load": "Load avg", "load_n": "(contribs/day · 7d 30d 90d)",
        "uptime": "Uptime", "uptime_v": "{n} days straight", "uptime_0": "rebooting · next commit counts",
        "commits": "Commits", "commits_v": "{n} in 3 months · public repos",
        "chart": "commits per week · last 3 months",
        "cols": ["PID", "USER", "AREA", "%CPU", "COMMITS", "LAST", "COMMAND"],
        "keys": [("F1", "Portfolio"), ("F2", "Projects"), ("F3", "Social"), ("F5", "Tree"), ("F6", "SortBy"), ("F9", "Kill bugs"), ("F10", "Quit")],
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "updated": "updated {d}",
        "t": "gavicode-top: an htop-style monitor of my GitHub, with commits split by automation, security and data",
    },
    "pt": {
        "bar": "gabriel@gavicode:~$ gavicode-top --desde 3m",
        "meter": {"auto": "automação", "sec": "segurança", "data": "dados"},
        "tasks": "Tarefas", "tasks_v": "{r} repos, {a} áreas", "load": "Carga", "load_n": "(contribuições/dia · 7d 30d 90d)",
        "uptime": "No ar", "uptime_v": "{n} dias seguidos", "uptime_0": "reiniciando · o próximo commit conta",
        "commits": "Commits", "commits_v": "{n} em 3 meses · repos públicos",
        "chart": "commits por semana · últimos 3 meses",
        "cols": ["PID", "USER", "ÁREA", "%CPU", "COMMITS", "ÚLTIMO", "COMANDO"],
        "keys": [("F1", "Portfólio"), ("F2", "Projetos"), ("F3", "Redes"), ("F5", "Árvore"), ("F6", "Ordenar"), ("F9", "Matar bug"), ("F10", "Sair")],
        "months": ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
        "updated": "atualizado {d}",
        "t": "gavicode-top: um monitor no estilo htop do meu GitHub, com os commits divididos em automação, segurança e dados",
    },
}

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
  contributionCalendar{weeks{contributionDays{date contributionCount}}}
  commitContributionsByRepository(maxRepositories:100){
    repository{name isPrivate primaryLanguage{name} repositoryTopics(first:30){nodes{topic{name}}}}
    contributions(first:100){nodes{occurredAt commitCount}}}}}}"""


SHOWCASE = {"gavicode", "gavicoding", "gavicode.github.io", "portfolio-3d"}  # vitrine não é processo


def area_of(name: str, topics: set[str]) -> str | None:
    if name in SHOWCASE:
        return None
    if name in REPO_AREA:
        return REPO_AREA[name]
    for area, keys in TOPIC_AREA:
        if topics & keys:
            return area
    return None


def fetch(user: str, token: str) -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": user}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "profile-top-card"})
    with urllib.request.urlopen(req, timeout=60) as r:
        cc = json.load(r)["data"]["user"]["contributionsCollection"]
    days = [(d["date"], d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    repos = []
    for item in cc["commitContributionsByRepository"]:
        repo = item["repository"]
        if repo["isPrivate"]:
            continue
        topics = {n["topic"]["name"] for n in repo["repositoryTopics"]["nodes"]}
        area = area_of(repo["name"], topics)
        if not area:
            continue
        repos.append({"name": repo["name"], "area": area, "lang": (repo["primaryLanguage"] or {}).get("name", ""),
                      "days": [(n["occurredAt"][:10], n["commitCount"]) for n in item["contributions"]["nodes"]]})
    return {"days": days, "repos": repos}


def sample() -> dict:
    rnd = random.Random(5)
    today = dt.date.today()
    days = [((today - dt.timedelta(days=i)).isoformat(), rnd.choice([0, 1, 2, 4, 7, 11])) for i in range(364, -1, -1)]
    repos = []
    for name, area in list(REPO_AREA.items())[:9]:
        ds = sorted({(today - dt.timedelta(days=rnd.randint(0, 170))).isoformat() for _ in range(rnd.randint(3, 25))})
        repos.append({"name": name, "area": area, "lang": rnd.choice(list(RUNNER)), "days": [(d, rnd.randint(1, 4)) for d in ds]})
    return {"days": days, "repos": repos}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def fmt_day(iso: str, t: dict, lang: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.day:02d} {t['months'][d.month-1]}" if lang == "pt" else f"{t['months'][d.month-1]} {d.day:02d}"


def streak(days: list[tuple[str, int]]) -> int:
    seq = list(days)
    if seq and seq[-1][1] == 0:  # hoje zerado não quebra: o dia ainda não acabou
        seq = seq[:-1]
    n = 0
    for _, c in reversed(seq):
        if c == 0:
            break
        n += 1
    return n


def build(d: dict, lang: str) -> str:
    t = L[lang]
    W, H = 1600, 850
    today = dt.datetime.now(BRT).date()
    start = today - dt.timedelta(weeks=WEEKS)

    # ---------- números
    per_area = {a: 0 for a in AREAS}
    weekly = {a: [0] * WEEKS for a in AREAS}
    rows = []
    for r in d["repos"]:
        inside = [(day, n) for day, n in r["days"] if dt.date.fromisoformat(day) > start]
        if not inside:
            continue
        total = sum(n for _, n in inside)
        per_area[r["area"]] += total
        for day, n in inside:
            wk = min(WEEKS - 1, (dt.date.fromisoformat(day) - start).days // 7)
            weekly[r["area"]][wk] += n
        rows.append({**r, "commits": total, "last": max(day for day, _ in inside)})
    total = sum(per_area.values())
    pct = {a: (per_area[a] / total * 100 if total else 0) for a in AREAS}
    rows.sort(key=lambda r: (-r["commits"], r["name"]))
    counts = [c for _, c in d["days"]]
    load = [sum(counts[-k:]) / k for k in (7, 30, 90)]
    up = streak(d["days"])

    out = []

    # ---------- medidores (estilo htop)
    SEG, SW, SG = 44, 13, 3
    mx0 = 212
    for i, a in enumerate(AREAS):
        y = 96 + i * 44
        c = COLOR[a]
        lit = round(pct[a] / 100 * SEG)
        segs = []
        for k in range(SEG):
            x = mx0 + k * (SW + SG)
            if k < lit:
                cls = "seg flick" if k >= lit - 2 else "seg"
                segs.append(f'<rect class="{cls}" x="{x}" y="{y-17}" width="{SW}" height="22" rx="2" fill="{c}" '
                            f'style="animation-delay:{0.3+i*0.2+k*0.025:.3f}s"/>')
            else:
                segs.append(f'<rect x="{x}" y="{y-17}" width="{SW}" height="22" rx="2" fill="#16241b"/>')
        end = mx0 + SEG * (SW + SG)
        out.append(f'<text class="m" x="60" y="{y}" font-size="19" font-weight="800" fill="{c}">{esc(t["meter"][a])}</text>'
                   f'<text class="m" x="{mx0-16}" y="{y}" font-size="20" fill="{DIM}">[</text>{"".join(segs)}'
                   f'<text class="m" x="{end+4}" y="{y}" font-size="20" fill="{DIM}">]</text>'
                   f'<text class="m" x="{end+86}" y="{y}" font-size="19" font-weight="700" fill="{WHITE}" text-anchor="end">{pct[a]:.1f}%</text>')

    # ---------- resumo à direita
    rx = 1010
    info = [
        (t["tasks"], t["tasks_v"].format(r=len(rows), a=len([a for a in AREAS if per_area[a]])), ""),
        (t["load"], " ".join(f"{v:.1f}" for v in load), t["load_n"]),
        (t["uptime"], t["uptime_v"].format(n=up) if up else t["uptime_0"], ""),
        (t["commits"], t["commits_v"].format(n=total), ""),
    ]
    for i, (k, v, note) in enumerate(info):
        y = 84 + i * 32
        out.append(f'<text class="m" x="{rx}" y="{y}" font-size="17"><tspan fill="{CYAN}" font-weight="700">{esc(k)}:</tspan> '
                   f'<tspan fill="{WHITE}" font-weight="700">{esc(v)}</tspan> <tspan fill="{DIM}" font-size="14">{esc(note)}</tspan></text>')

    # ---------- gráfico de carga por semana
    cx0, cy0, cw, ch = 60, 250, W - 120, 190
    out.append(f'<rect x="{cx0}" y="{cy0-36}" width="{cw}" height="{ch+60}" rx="14" fill="#0b120e" stroke="{LINE}"/>'
               f'<text class="m" x="{cx0+18}" y="{cy0-12}" font-size="14" fill="{DIM}">{esc(t["chart"])}</text>')
    lx = cx0 + cw - 18
    for a in reversed(AREAS):
        w = len(t["meter"][a]) * 14 * 0.61 + 26
        lx -= w
        out.append(f'<rect x="{lx}" y="{cy0-23}" width="14" height="4" rx="2" fill="{COLOR[a]}"/>'
                   f'<text class="m" x="{lx+20}" y="{cy0-16}" font-size="14" fill="{MUTED}">{esc(t["meter"][a])}</text>')
        lx -= 8
    peak = max([max(v) for v in weekly.values()] + [1])
    px0, px1, py0, py1 = cx0 + 24, cx0 + cw - 24, cy0 + ch - 6, cy0 + 16
    for g in range(4):
        gy = py0 - (py0 - py1) * g / 3
        out.append(f'<line x1="{px0}" x2="{px1}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="#16241b" stroke-dasharray="2 6"/>')
    stepx = (px1 - px0) / (WEEKS - 1)
    last_m = None
    for k in range(WEEKS):
        m = (start + dt.timedelta(weeks=k, days=6)).month
        if m != last_m:
            out.append(f'<text class="m" x="{px0+k*stepx:.0f}" y="{cy0+ch+14}" font-size="13" fill="{DIM}">{t["months"][m-1]}</text>')
            last_m = m
    for i, a in enumerate(AREAS):
        pts = [(px0 + k * stepx, py0 - weekly[a][k] / peak * (py0 - py1)) for k in range(WEEKS)]
        path = "M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        length = sum(math.dist(pts[k], pts[k + 1]) for k in range(WEEKS - 1)) + 20
        c = COLOR[a]
        out.append(f'<path d="{path} L{px1:.1f} {py0} L{px0} {py0} Z" fill="{c}" fill-opacity=".07" class="fade" style="animation-delay:{1+i*0.3:.1f}s"/>'
                   f'<path class="draw" d="{path}" fill="none" stroke="{c}" stroke-width="2.6" stroke-linejoin="round" '
                   f'style="stroke-dasharray:{length:.0f};stroke-dashoffset:{length:.0f};animation-delay:{0.4+i*0.3:.1f}s"/>'
                   f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="5" fill="{c}" class="pulse"/>')
    out.append(f'<clipPath id="cc"><rect x="{px0}" y="{py1-10}" width="{px1-px0}" height="{py0-py1+12}"/></clipPath>'
               f'<g clip-path="url(#cc)"><rect class="scan" x="{px0-60}" y="{py1-10}" width="60" height="{py0-py1+12}" fill="url(#sw)"/>'
               f'<rect class="scan" x="{px0-1}" y="{py1-10}" width="2" height="{py0-py1+12}" fill="{GREEN}" fill-opacity=".5"/></g>')

    # ---------- lista de processos
    ty = 500
    xs = [60, 150, 270, 440, 560, 700, 850]
    out.append(f'<rect x="{xs[0]-8}" y="{ty-22}" width="{W-104}" height="30" fill="{GREEN}"/>')
    for x, name in zip(xs, t["cols"]):
        anchor = ' text-anchor="end"' if name in ("%CPU", "COMMITS") else ""
        xx = x + 80 if anchor else x
        out.append(f'<text class="m" x="{xx}" y="{ty}" font-size="16" font-weight="800" fill="#04140a"{anchor}>{name}</text>')
    shown = rows[:7]
    for i, r in enumerate(shown):
        y = ty + 36 + i * 34
        c = COLOR[r["area"]]
        pid = 1000 + zlib.crc32(r["name"].encode()) % 9000
        cmd = RUNNER.get(r["lang"], "./{r}").format(r=r["name"])
        share = r["commits"] / total * 100 if total else 0
        out.append(f'<g class="row" style="animation-delay:{0.6+i*0.12:.2f}s">'
                   f'<text class="m" x="{xs[0]}" y="{y}" font-size="16" fill="{DIM}">{pid}</text>'
                   f'<text class="m" x="{xs[1]}" y="{y}" font-size="16" fill="{MUTED}">gabriel</text>'
                   f'<circle cx="{xs[2]+6}" cy="{y-5}" r="5" fill="{c}"/>'
                   f'<text class="m" x="{xs[2]+20}" y="{y}" font-size="16" fill="{c}">{esc(t["meter"][r["area"]])}</text>'
                   f'<text class="m" x="{xs[3]+80}" y="{y}" font-size="16" font-weight="700" fill="{WHITE}" text-anchor="end">{share:.1f}</text>'
                   f'<text class="m" x="{xs[4]+80}" y="{y}" font-size="16" fill="{WHITE}" text-anchor="end">{r["commits"]}</text>'
                   f'<text class="m" x="{xs[5]}" y="{y}" font-size="16" fill="{MUTED}">{fmt_day(r["last"], t, lang)}</text>'
                   f'<text class="m" x="{xs[6]}" y="{y}" font-size="16" fill="{WHITE}">{esc(cmd)}</text></g>')
    n = max(len(shown), 1)
    sel_dur = n * 2.2
    out.append(f'<rect class="sel" x="{xs[0]-8}" y="{ty+14}" width="{W-104}" height="30" fill="{CYAN}" fill-opacity=".13" stroke="{CYAN}" stroke-opacity=".5"/>')

    # ---------- barra de teclas
    fy = H - 52
    fx = 52
    for key, label in t["keys"]:
        kw = len(key) * 15 * 0.61 + 10
        lw = len(label) * 15 * 0.61 + 16
        out.append(f'<text class="m" x="{fx}" y="{fy}" font-size="15" font-weight="800" fill="{WHITE}">{key}</text>'
                   f'<rect x="{fx+kw-4:.0f}" y="{fy-17}" width="{lw:.0f}" height="24" fill="{CYAN}" fill-opacity=".85"/>'
                   f'<text class="m" x="{fx+kw+4:.0f}" y="{fy}" font-size="15" fill="#04140a" font-weight="700">{esc(label)}</text>')
        fx += kw + lw + 10
    upd = t["updated"].format(d=fmt_day(today.isoformat(), t, lang))
    out.append(f'<text class="m" x="{W-60}" y="{fy}" font-size="14" fill="{DIM}" text-anchor="end">{esc(upd)} <tspan class="blink" fill="{GREEN}">█</tspan></text>')

    sel_keys = " ".join(
        f"{k/n*100:.2f}% {{ transform: translateY({k*34}px); }} {(k+0.85)/n*100:.2f}% {{ transform: translateY({k*34}px); }}"
        for k in range(n)) + f" 100% {{ transform: translateY(0); }}"
    style = f"""
      .m {{ {MONO}; }}
      .seg {{ animation: seg .25s ease-out both; }}
      @keyframes seg {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      .flick {{ animation: seg .25s ease-out both, flick 1.6s steps(2) 2s infinite; }}
      @keyframes flick {{ 50% {{ opacity: .35; }} }}
      .draw {{ animation: draw 2.4s ease-out forwards; }}
      @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
      .fade, .row {{ animation: fade .8s ease-out both; }}
      @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
      .row {{ animation-name: rowin; }}
      @keyframes rowin {{ from {{ opacity: 0; transform: translateX(-12px); }} to {{ opacity: 1; transform: none; }} }}
      .scan {{ animation: scan 5s linear infinite; }}
      @keyframes scan {{ from {{ transform: translateX(0); }} to {{ transform: translateX({px1-px0+60:.0f}px); }} }}
      .sel {{ animation: sel {sel_dur:.1f}s ease-in-out infinite; }}
      @keyframes sel {{ {sel_keys} }}
      .pulse {{ animation: pulse 1.6s ease-in-out infinite; }}
      @keyframes pulse {{ 50% {{ opacity: .3; }} }}
      .blink {{ animation: blink 1s steps(1) infinite; }}
      @keyframes blink {{ 50% {{ opacity: 0; }} }}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .draw {{ stroke-dashoffset: 0 !important; }} }}"""

    per = 2 * (W + H)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
  <title id="t">{esc(t['t'])}</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#050806"/><stop offset="1" stop-color="#0a0f0c"/></linearGradient>
    <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{GREEN}"/><stop offset=".5" stop-color="{AMBER}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
    <linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset="1" stop-color="{GREEN}" stop-opacity=".16"/></linearGradient>
    <pattern id="scanl" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".22"/></pattern>
    <style>{style}</style>
  </defs>
  <rect width="{W}" height="{H}" rx="28" fill="url(#bg)"/>
  <path d="M1 28 A27 27 0 0 1 28 1 H{W-28} A27 27 0 0 1 {W-1} 28 V44 H1 Z" fill="#0e1511"/>
  <line x1="1" y1="44" x2="{W-1}" y2="44" stroke="{LINE}"/>
  <circle cx="30" cy="23" r="6.5" fill="#fb7185"/><circle cx="52" cy="23" r="6.5" fill="#fbbf24"/><circle cx="74" cy="23" r="6.5" fill="#4ade80"/>
  <text class="m" x="{W/2}" y="28" font-size="15" fill="{MUTED}" text-anchor="middle">{esc(t['bar'])}</text>
  {''.join(out)}
  <rect width="{W}" height="{H}" rx="28" fill="url(#scanl)" pointer-events="none"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="27" fill="none" stroke="{LINE}" stroke-width="2"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="27" fill="none" stroke="url(#edge)" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="{per*0.1:.0f} {per*0.9:.0f}">
    <animate attributeName="stroke-dashoffset" from="0" to="-{per}" dur="12s" repeatCount="indefinite"/></rect>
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
    (out / "top.svg").write_text(build(data, "en"), encoding="utf-8")
    (out / "top-pt.svg").write_text(build(data, "pt"), encoding="utf-8")
    print("top.svg / top-pt.svg ok")


if __name__ == "__main__":
    main()
