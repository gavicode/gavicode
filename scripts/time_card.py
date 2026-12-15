"""Quadro "onde vai meu tempo": cada dia do calendário pintado pela área do que
foi commitado (automação, segurança, dados), com dados reais do GitHub.

Só olha repositórios públicos. Dias com contribuição só em código fechado ou
na vitrine (perfil, portfólio) aparecem num verde neutro e não entram nas
porcentagens. Gera time.svg (inglês) e time-pt.svg (português).

Uso:  GITHUB_TOKEN=... python scripts/time_card.py --user gavicode --out dist
      python scripts/time_card.py --sample --out dist
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import random
import urllib.request
from pathlib import Path

SANS = "font-family:ui-monospace,SFMono-Regular,'Cascadia Code','JetBrains Mono',Menlo,Consolas,monospace"
MUTED, DIM, LINE = "#93a99a", "#5d7364", "#1d2b22"
GREEN, AMBER, CYAN = "#4ade80", "#fbbf24", "#67e8f9"
OTHER = "#6b9a7c"
AREAS = ["auto", "sec", "data"]
COLOR = {"auto": GREEN, "sec": AMBER, "data": CYAN}
WEEKS = 26
CYCLE = 18  # segundos: 6 por área

# repositório -> área (o que não está aqui cai pelos tópicos)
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

L = {
    "en": {
        "bar": 'gabriel@gavicode:~$ git log --since="6 months" --format=area',
        "title": "Where my time goes", "sub": "every day colored by what I committed to, straight from GitHub",
        "area": {"auto": "Automation", "sec": "Security", "data": "Data"},
        "daily": "Daily contributions", "less": "Less", "more": "More", "other": "closed source / portfolio",
        "days": ["Mon", "Wed", "Fri"], "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "split": "Commits by area", "scope": "public repos · last 6 months",
        "cards": {
            "auto": ("Automation", ["Bots that watch queues, resend stuck", "sales and open the ticket themselves."]),
            "sec": ("Security", ["Incident triage, access reviews and", "LGPD/GDPR done for real, not on paper."]),
            "data": ("Data", ["SQL that doesn't freeze, invoices that", "add up, syncs that never drop a row."]),
        },
        "snips": {
            "auto": ("watchdog.ps1", ["$queue = Get-QueueStatus -Site $site", "if ($queue.StuckMinutes -gt 15) {",
                                      "  Send-Alert -Channel WhatsApp", "  Restart-Service 'Retransmitter'", "}"],
                     "✓ queue moving again"),
            "sec": ("triage.py", ['events = read_evtx("Security.evtx")', "for e in events:",
                                  "    if e.id == 4769 and e.rc4:", '        flag(e, "T1558.003")', 'report.save("triage.html")'],
                    "✓ 3 findings · nothing changed"),
            "data": ("sales.sql", ["SELECT site, SUM(total) AS sales", "FROM sales", "WHERE sold_at >= @start",
                                   "GROUP BY site", "OPTION (RECOMPILE);"], "✓ 6.8s → 0.1s"),
        },
        "t": "Where my time goes: GitHub contributions colored by area (automation, security, data)",
    },
    "pt": {
        "bar": 'gabriel@gavicode:~$ git log --since="6 meses" --format=area',
        "title": "Onde vai meu tempo", "sub": "cada dia pintado pela área do que eu commitei, direto do GitHub",
        "area": {"auto": "Automação", "sec": "Segurança", "data": "Dados"},
        "daily": "Contribuições por dia", "less": "Menos", "more": "Mais", "other": "código fechado / portfólio",
        "days": ["Seg", "Qua", "Sex"], "months": ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
        "split": "Commits por área", "scope": "repos públicos · últimos 6 meses",
        "cards": {
            "auto": ("Automação", ["Robôs que vigiam fila, reenviam venda", "parada e abrem o chamado sozinhos."]),
            "sec": ("Segurança", ["Triagem de incidente, revisão de acesso", "e LGPD de verdade, não só no papel."]),
            "data": ("Dados", ["SQL que não trava, nota fiscal que bate", "e sincronização que não perde linha."]),
        },
        "snips": {
            "auto": ("vigia.ps1", ["$fila = Get-StatusFila -Loja $loja", "if ($fila.MinutosParada -gt 15) {",
                                   "  Send-Alerta -Canal WhatsApp", "  Restart-Service 'Retransmissor'", "}"],
                     "✓ a fila voltou a andar"),
            "sec": ("triagem.py", ['eventos = ler_evtx("Security.evtx")', "for e in eventos:",
                                   "    if e.id == 4769 and e.rc4:", '        marcar(e, "T1558.003")', 'relatorio.salvar("triagem.html")'],
                    "✓ 3 achados · nada alterado"),
            "data": ("vendas.sql", ["SELECT loja, SUM(total) AS vendas", "FROM vendas", "WHERE vendido_em >= @inicio",
                                    "GROUP BY loja", "OPTION (RECOMPILE);"], "✓ 6,8s → 0,1s"),
        },
        "t": "Onde vai meu tempo: contribuições do GitHub pintadas por área (automação, segurança, dados)",
    },
}

LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
ALPHA = {1: .34, 2: .56, 3: .78, 4: 1}


# ------------------------------------------------------------------ dados
QUERY = """query($login:String!){user(login:$login){contributionsCollection{
  contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}
  commitContributionsByRepository(maxRepositories:100){
    repository{name isPrivate repositoryTopics(first:30){nodes{topic{name}}}}
    contributions(first:100){nodes{occurredAt commitCount}}}}}}"""


def area_of(name: str, topics: set[str]) -> str | None:
    if name in REPO_AREA:
        return REPO_AREA[name]
    for area, keys in TOPIC_AREA:
        if topics & keys:
            return area
    return None  # vitrine, prévias e afins


def fetch(user: str, token: str) -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": user}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "profile-time-card"})
    with urllib.request.urlopen(req, timeout=60) as r:
        cc = json.load(r)["data"]["user"]["contributionsCollection"]
    weeks = [[(d["date"], LEVEL.get(d["contributionLevel"], 0)) for d in w["contributionDays"]]
             for w in cc["contributionCalendar"]["weeks"]]
    per_day: dict[str, dict[str, int]] = {}
    for item in cc["commitContributionsByRepository"]:
        repo = item["repository"]
        if repo["isPrivate"]:
            continue
        topics = {n["topic"]["name"] for n in repo["repositoryTopics"]["nodes"]}
        area = area_of(repo["name"], topics)
        if not area:
            continue
        for n in item["contributions"]["nodes"]:
            day = n["occurredAt"][:10]
            per_day.setdefault(day, {}).setdefault(area, 0)
            per_day[day][area] += n["commitCount"]
    return {"weeks": weeks, "per_day": per_day}


def sample() -> dict:
    rnd = random.Random(7)
    start = dt.date.today() - dt.timedelta(days=dt.date.today().weekday() + 1 + 7 * (WEEKS - 1))
    weeks, per_day = [], {}
    for w in range(WEEKS):
        week = []
        for d in range(7):
            day = start + dt.timedelta(days=w * 7 + d)
            lvl = rnd.choice([0, 0, 1, 2, 2, 3, 4])
            week.append((day.isoformat(), lvl))
            if lvl and rnd.random() < .75:
                per_day[day.isoformat()] = {rnd.choice(AREAS): lvl}
        weeks.append(week)
    return {"weeks": weeks, "per_day": per_day}


# ------------------------------------------------------------------ desenho
def esc(s: str) -> str:
    return html.escape(s, quote=True)


def tw(text: str, size: float) -> float:
    return len(text) * size * 0.61


def icon(area: str, c: str) -> str:
    if area == "auto":  # engrenagem com raio
        teeth = "".join(f'<rect x="10.6" y="0.6" width="2.8" height="5" rx="1" fill="{c}" transform="rotate({a} 12 12)"/>' for a in range(0, 360, 45))
        return (f'{teeth}<circle cx="12" cy="12" r="7.4" fill="none" stroke="{c}" stroke-width="2.4"/>'
                f'<path d="M12.8 8 L9.8 12.6 H12.4 L11.2 16 L14.4 11.2 H11.8 Z" fill="{c}"/>')
    if area == "sec":  # escudo com check
        return (f'<path d="M12 1.5 L20.5 5 V11 C20.5 16.6 17 20.8 12 22.5 C7 20.8 3.5 16.6 3.5 11 V5 Z" fill="none" stroke="{c}" stroke-width="2.2"/>'
                f'<path d="M8 12 L11 15 L16.4 9" fill="none" stroke="{c}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
    return (f'<rect x="3" y="13" width="4" height="8" rx="1.4" fill="{c}"/><rect x="10" y="8" width="4" height="13" rx="1.4" fill="{c}"/>'
            f'<rect x="17" y="3" width="4" height="18" rx="1.4" fill="{c}"/>')


def build(d: dict, lang: str) -> str:
    t = L[lang]
    W, H = 1600, 870
    weeks = d["weeks"][-WEEKS:]
    per_day = d["per_day"]
    window = {day for wk in weeks for day, _ in wk}

    # porcentagem por área, só nos dias mostrados
    tot = {a: 0 for a in AREAS}
    for day, areas in per_day.items():
        if day in window:
            for a, n in areas.items():
                tot[a] += n
    s = sum(tot.values())
    pct = {a: (tot[a] / s * 100 if s else 0) for a in AREAS}
    # arredonda fechando em 100
    rounded = {a: round(pct[a]) for a in AREAS}
    if s:
        rounded[max(AREAS, key=lambda a: pct[a])] += 100 - sum(rounded.values())

    out = []

    # ---------------- janela de código (esquerda)
    lx, ly, lw, lh = 60, 176, 520, 312
    out.append(f'''
  <g>
    <rect class="aura a0" x="{lx-40}" y="{ly-30}" width="{lw+80}" height="{lh+80}" rx="60" fill="url(#ga)"/>
    <rect class="aura a1" x="{lx-40}" y="{ly-30}" width="{lw+80}" height="{lh+80}" rx="60" fill="url(#gs)"/>
    <rect class="aura a2" x="{lx-40}" y="{ly-30}" width="{lw+80}" height="{lh+80}" rx="60" fill="url(#gd)"/>
    <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="18" fill="#0b120e" stroke="#2c4234" stroke-width="1.6"/>
    <path d="M{lx+1} {ly+18} A17 17 0 0 1 {lx+18} {ly+1} H{lx+lw-18} A17 17 0 0 1 {lx+lw-1} {ly+18} V{ly+40} H{lx+1} Z" fill="#0e1511"/>
    <line x1="{lx}" y1="{ly+40}" x2="{lx+lw}" y2="{ly+40}" stroke="{LINE}"/>
    <circle cx="{lx+22}" cy="{ly+20}" r="5.5" fill="#fb7185"/><circle cx="{lx+40}" cy="{ly+20}" r="5.5" fill="#fbbf24"/><circle cx="{lx+58}" cy="{ly+20}" r="5.5" fill="#4ade80"/>
  </g>
  <rect x="{lx+40}" y="{ly+lh+14}" width="{lw-80}" height="12" rx="6" fill="#16241b"/>
  <rect x="{lx+lw/2-60}" y="{ly+lh+14}" width="120" height="5" rx="2.5" fill="#22352a"/>''')
    for g, area in enumerate(AREAS):
        fname, lines, status = t["snips"][area]
        c = COLOR[area]
        rows = []
        for i, ln in enumerate(lines):
            y = ly + 84 + i * 36
            rows.append(f'<clipPath id="c{g}{i}"><rect class="ty t{i}" x="{lx+24}" y="{y-24}" width="460" height="34" style="animation-delay:{g*6}s"/></clipPath>'
                        f'<text class="sans" x="{lx+30}" y="{y}" font-size="18" fill="#d8e6dc" clip-path="url(#c{g}{i})">{colorize(ln, c)}</text>')
        out.append(f'''
  <g class="snip g{g}" style="animation-delay:{g*6}s">
    <text class="sans" x="{lx+86}" y="{ly+26}" font-size="15" font-weight="700" fill="#e6f3ea">{esc(fname)}</text>
    <rect x="{lx+80}" y="{ly+36}" width="{tw(fname, 15)+14:.0f}" height="3" rx="1.5" fill="{c}"/>
    {''.join(rows)}
    <rect x="{lx+16}" y="{ly+lh-46}" width="{lw-32}" height="32" rx="9" fill="{c}" fill-opacity=".08"/>
    <text class="sans st" x="{lx+30}" y="{ly+lh-24}" font-size="15" font-weight="700" fill="{c}" style="animation-delay:{g*6}s">{esc(status)}</text>
  </g>''')

    # ---------------- calendário (direita)
    gx, gy, cs, gap = 676, 236, 27, 6
    pitch = cs + gap
    out.append(f'<text class="sans" x="{gx-62}" y="196" font-size="21" font-weight="800" fill="#e6f3ea">{t["daily"]}</text>')
    lg_x = gx + WEEKS * pitch - gap  # borda direita do calendário
    more_w = tw(t["more"], 14)
    sq0 = lg_x - more_w - 10 - 5 * 22
    out.append(f'<text class="sans" x="{sq0-10:.0f}" y="196" font-size="14" fill="{MUTED}" text-anchor="end">{t["less"]}</text>')
    for k in range(5):
        fill = "#132019" if k == 0 else GREEN
        op = 1 if k == 0 else ALPHA[k]
        out.append(f'<rect x="{sq0+k*22:.0f}" y="183" width="16" height="16" rx="4" fill="{fill}" fill-opacity="{op}"/>')
    out.append(f'<text class="sans" x="{lg_x}" y="196" font-size="14" fill="{MUTED}" text-anchor="end">{t["more"]}</text>')
    for r, name in zip((1, 3, 5), t["days"]):
        out.append(f'<text class="sans" x="{gx-14}" y="{gy+r*pitch+19}" font-size="14" fill="{DIM}" text-anchor="end">{name}</text>')
    last_m = None
    for c, wk in enumerate(weeks):
        m = int(wk[0][0][5:7])
        if m != last_m and c < WEEKS - 1:
            if last_m is not None or c == 0:
                out.append(f'<text class="sans" x="{gx+c*pitch}" y="{gy-12}" font-size="14" fill="{DIM}">{t["months"][m-1]}</text>')
            last_m = m
        for r, (day, lvl) in enumerate(wk):
            x, y = gx + c * pitch, gy + r * pitch
            if not lvl:
                out.append(f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="#121c16"/>')
                continue
            areas = per_day.get(day)
            fill = COLOR[max(areas, key=areas.get)] if areas else OTHER
            out.append(f'<rect class="cell" x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="{fill}" fill-opacity="{ALPHA[lvl]}" '
                       f'style="animation-delay:{0.2+c*0.035:.2f}s"/>')
    grid_w = WEEKS * pitch - gap
    out.append(f'<clipPath id="gridc"><rect x="{gx}" y="{gy}" width="{grid_w}" height="{7*pitch-gap}" rx="8"/></clipPath>'
               f'<g clip-path="url(#gridc)"><rect class="scan" x="{gx-80}" y="{gy}" width="80" height="{7*pitch-gap}" fill="url(#sw)"/></g>')
    # legenda das áreas (topo)
    lx2 = W - 60
    leg = [(t["area"][a], COLOR[a]) for a in AREAS] + [(t["other"], OTHER)]
    for name, c in reversed(leg):
        w = tw(name, 15) + 30
        lx2 -= w
        out.append(f'<circle cx="{lx2+8}" cy="{96}" r="7" fill="{c}"/><text class="sans" x="{lx2+22}" y="{101}" font-size="15" fill="#c4d6c9">{esc(name)}</text>')
        lx2 -= 14

    # ---------------- barra por área
    bx, by, bw = gx - 62, 512, grid_w + 62
    out.append(f'<text class="sans" x="{bx}" y="{by-14}" font-size="21" font-weight="800" fill="#e6f3ea">{t["split"]}</text>'
               f'<text class="sans" x="{bx+bw}" y="{by-14}" font-size="14" fill="{DIM}" text-anchor="end">{t["scope"]}</text>'
               f'<rect x="{bx}" y="{by}" width="{bw}" height="22" rx="11" fill="#132019"/>')
    acc = 0.0
    for i, a in enumerate(AREAS):
        w = bw * pct[a] / 100
        if w <= 0:
            continue
        out.append(f'<rect class="grow" x="{bx+acc:.1f}" y="{by}" width="{max(w-4, 2):.1f}" height="22" rx="11" fill="{COLOR[a]}" style="animation-delay:{0.4+i*0.25:.2f}s"/>'
                   f'<text class="sans" x="{bx+acc:.1f}" y="{by+50}" font-size="16" fill="{MUTED}">{t["area"][a]} '
                   f'<tspan font-weight="800" fill="{COLOR[a]}">{rounded[a]}%</tspan></text>')
        acc += w

    # ---------------- linha do tempo + cartões
    ty = 610
    cw, cg = (W - 120 - 2 * 24) / 3, 24
    centers = [60 + i * (cw + cg) + cw / 2 for i in range(3)]
    out.append(f'<line x1="60" y1="{ty}" x2="{W-60}" y2="{ty}" stroke="#1d2b22" stroke-width="3" stroke-linecap="round"/>'
               f'<rect class="fill" x="60" y="{ty-1.5}" width="{W-120}" height="3" rx="1.5" fill="url(#edge)"/>')
    for i, a in enumerate(AREAS):
        cx = centers[i]
        out.append(f'<line x1="{cx}" y1="{ty}" x2="{cx}" y2="{ty+26}" stroke="#2c4234" stroke-dasharray="3 4"/>'
                   f'<circle cx="{cx}" cy="{ty}" r="10" fill="#070a08" stroke="{COLOR[a]}" stroke-width="3"/>'
                   f'<circle class="node" cx="{cx}" cy="{ty}" r="18" fill="{COLOR[a]}" fill-opacity=".25" style="animation-delay:{i*6}s"/>')
    for i, a in enumerate(AREAS):
        x, y = 60 + i * (cw + cg), ty + 34
        c = COLOR[a]
        title, lines = t["cards"][a]
        body = "".join(f'<text class="sans" x="{x+30}" y="{y+100+k*28}" font-size="16.5" fill="{MUTED}">{esc(l)}</text>' for k, l in enumerate(lines))
        out.append(f'''
  <g>
    <rect x="{x}" y="{y}" width="{cw:.0f}" height="172" rx="20" fill="#0e1511" stroke="#1d2b22" stroke-width="1.6"/>
    <rect class="card k{i}" x="{x}" y="{y}" width="{cw:.0f}" height="172" rx="20" fill="{c}" fill-opacity=".07" stroke="{c}" stroke-width="2.2" style="animation-delay:{i*6}s"/>
    <g transform="translate({x+30} {y+30}) scale(1.4)">{icon(a, c)}</g>
    <text class="sans" x="{x+80}" y="{y+56}" font-size="25" font-weight="800" fill="#e6f3ea">{esc(title)}</text>
    <text class="sans" x="{x+cw-30:.0f}" y="{y+56}" font-size="22" font-weight="800" fill="{c}" text-anchor="end">{rounded[a]}%</text>
    {body}
  </g>''')

    per = 2 * (W + H)
    style = f"""
      .sans {{ {SANS}; }}
      .snip, .aura {{ opacity: 0; animation: show {CYCLE}s infinite; }}
      @keyframes show {{ 0% {{ opacity: 0; }} 2%, 31% {{ opacity: 1; }} 33.3%, 100% {{ opacity: 0; }} }}
      .aura {{ animation-name: aura; }}
      @keyframes aura {{ 0% {{ opacity: 0; }} 4%, 29% {{ opacity: .9; }} 33.3%, 100% {{ opacity: 0; }} }}
      {''.join(f".t{i} {{ animation: t{i} {CYCLE}s steps(28) infinite; }} @keyframes t{i} {{ 0%, {2+i*2.6:.1f}% {{ width: 0; }} {5.2+i*2.6:.1f}%, 31% {{ width: 460px; }} 33.3%, 100% {{ width: 0; }} }}" for i in range(6))}
      .st {{ opacity: 0; animation: st {CYCLE}s infinite; }}
      @keyframes st {{ 0%, 18% {{ opacity: 0; }} 20%, 31% {{ opacity: 1; }} 33.3%, 100% {{ opacity: 0; }} }}
      .card, .node {{ opacity: 0; animation: show {CYCLE}s infinite; }}
      .node {{ animation-name: node; transform-box: fill-box; transform-origin: center; }}
      @keyframes node {{ 0% {{ opacity: 0; transform: scale(.4); }} 4% {{ opacity: 1; transform: scale(1.15); }} 10%, 31% {{ opacity: .7; transform: scale(1); }} 33.3%, 100% {{ opacity: 0; }} }}
      .fill {{ transform-box: fill-box; transform-origin: left; animation: fill {CYCLE}s infinite; }}
      @keyframes fill {{ 0% {{ transform: scaleX(0); }} 4%, 31% {{ transform: scaleX(.17); }} 37%, 64% {{ transform: scaleX(.5); }} 70%, 96% {{ transform: scaleX(.83); }} 100% {{ transform: scaleX(1); }} }}
      .cell {{ transform-box: fill-box; transform-origin: center; animation: pop .55s cubic-bezier(.2,.8,.2,1) both; }}
      @keyframes pop {{ from {{ opacity: 0; transform: scale(.3); }} to {{ opacity: 1; transform: none; }} }}
      .grow {{ transform-box: fill-box; transform-origin: left; animation: grow 1.1s cubic-bezier(.2,.8,.2,1) both; }}
      @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
      .scan {{ animation: scan 6s linear infinite; }}
      @keyframes scan {{ from {{ transform: translateX(0); }} to {{ transform: translateX({grid_w+80}px); }} }}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .g0, .g0 .st, .a0, .k0 {{ opacity: 1 !important; }} }}"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
  <title id="t">{esc(t['t'])}</title>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070a08"/><stop offset="1" stop-color="#0b100d"/></linearGradient>
    <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{GREEN}"/><stop offset=".5" stop-color="{AMBER}"/><stop offset="1" stop-color="{CYAN}"/></linearGradient>
    <linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".09"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <radialGradient id="ga"><stop offset="0" stop-color="{GREEN}" stop-opacity=".28"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
    <radialGradient id="gs"><stop offset="0" stop-color="{AMBER}" stop-opacity=".26"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></radialGradient>
    <radialGradient id="gd"><stop offset="0" stop-color="{CYAN}" stop-opacity=".26"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
    <radialGradient id="top" cx=".2" cy="0" r=".7"><stop offset="0" stop-color="#22c55e" stop-opacity=".18"/><stop offset="1" stop-color="#22c55e" stop-opacity="0"/></radialGradient>
    <pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#86efac" fill-opacity=".07"/></pattern>
    <style>{style}</style>
  </defs>
  <rect width="{W}" height="{H}" rx="28" fill="url(#bg)"/>
  <rect width="{W}" height="{H}" rx="28" fill="url(#dots)"/>
  <rect width="{W}" height="{H}" rx="28" fill="url(#top)"/>
  <path d="M1 28 A27 27 0 0 1 28 1 H{W-28} A27 27 0 0 1 {W-1} 28 V44 H1 Z" fill="#0e1511"/>
  <line x1="1" y1="44" x2="{W-1}" y2="44" stroke="{LINE}"/>
  <circle cx="30" cy="23" r="6.5" fill="#fb7185"/><circle cx="52" cy="23" r="6.5" fill="#fbbf24"/><circle cx="74" cy="23" r="6.5" fill="#4ade80"/>
  <text class="sans" x="{W/2}" y="28" font-size="15" fill="{MUTED}" text-anchor="middle">{esc(t['bar'])}</text>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="27" fill="none" stroke="{LINE}" stroke-width="2"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="27" fill="none" stroke="url(#edge)" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="{per*0.1:.0f} {per*0.9:.0f}">
    <animate attributeName="stroke-dashoffset" from="0" to="-{per}" dur="12s" repeatCount="indefinite"/></rect>
  <text class="sans" x="60" y="106" font-size="38" font-weight="800" fill="#e6f3ea"><tspan fill="{GREEN}">#</tspan> {esc(t['title'])}</text>
  <text class="sans" x="60" y="140" font-size="16" fill="{MUTED}">{esc(t['sub'])}</text>
  {''.join(out)}
</svg>
"""


def colorize(line: str, accent: str) -> str:
    """Realce simples: strings em âmbar, números em ciano, palavras-chave na cor da área."""
    import re
    keys = {"if", "for", "in", "and", "SELECT", "FROM", "WHERE", "GROUP", "BY", "AS", "OPTION", "SUM"}
    parts = re.split(r'("[^"]*"|\'[^\']*\'|\b\d[\d.]*\b|\$\w+|[A-Za-z_][\w-]*)', line)
    out = []
    for p in parts:
        if not p:
            continue
        e = esc(p)
        if p[0] in "\"'":
            out.append(f'<tspan fill="{AMBER}">{e}</tspan>')
        elif p[0].isdigit():
            out.append(f'<tspan fill="{CYAN}">{e}</tspan>')
        elif p.startswith("$"):
            out.append(f'<tspan fill="#86efac">{e}</tspan>')
        elif p in keys:
            out.append(f'<tspan fill="{accent}" font-weight="700">{e}</tspan>')
        elif "-" in p and p[0].isupper():  # cmdlet do PowerShell
            out.append(f'<tspan fill="{CYAN}">{e}</tspan>')
        else:
            out.append(e)
    return "".join(out).replace("  ", "&#160; ")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="gavicode")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    data = sample() if a.sample else fetch(a.user, os.environ["GITHUB_TOKEN"])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "time.svg").write_text(build(data, "en"), encoding="utf-8")
    (out / "time-pt.svg").write_text(build(data, "pt"), encoding="utf-8")
    print("time.svg / time-pt.svg ok")


if __name__ == "__main__":
    main()
