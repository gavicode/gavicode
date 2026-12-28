"""Gera as imagens animadas fixas do perfil (abertura, faixa, cartões, mapa).

Tudo é SVG com CSS + SMIL, sem fonte nem imagem externa (o GitHub serve as
imagens por um proxy que bloqueia recursos de fora). O avatar vai embutido.

Uso:  python scripts/profile_svgs.py --avatar caminho/avatar.jpg --out assets
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import math
import random
from pathlib import Path

SANS = "font-family:ui-monospace,SFMono-Regular,'Cascadia Code','JetBrains Mono',Menlo,Consolas,monospace"
MONO = "font-family:ui-monospace,SFMono-Regular,'Cascadia Code','JetBrains Mono',Menlo,Consolas,monospace"

BG0, BG1 = "#070a08", "#0b100d"
LINE = "#1d2b22"
MUTED = "#93a99a"
DIM = "#5d7364"
INDIGO, INDIGO_L = "#4ade80", "#86efac"
CYAN, PINK, GREEN = "#67e8f9", "#fbbf24", "#4ade80"


# Textos de cada língua. Não é tradução linha a linha: cada versão foi escrita
# para quem lê naquela língua.
TXT = {
    "en": {
        "pill": "open to remote projects",
        "role": "IT Automation · DevOps · Security &amp; Privacy (DPO)",
        "roles": ["automating what breaks twice", "watching ~400 machines, 24/7",
                  "shipping open-source tools", "privacy by design · LGPD / GDPR"],
        "stats": ["open-source tools", "machines monitored", "sites in production"],
        "hero_t": "Gabriel Souza (@GaviCode): IT automation, DevOps, security and privacy",
        "focus": "AUTOMATION · SECURITY · DATA", "focus_t": "Automation, security and data",
        "infra_bar": "gabriel@gavicode:~$ cat production.map · private code, names and data removed",
        "infra_h": "How the pieces talk",
        "nodes": {"pos": ("Store servers / POS", "~400 machines"), "wh": ("Warehouse", "picking stages"),
                  "dvr": ("Store DVRs", "CCTV footage"), "agent": ("Fleet agent", "WebSocket + mTLS"),
                  "sales": ("Sales Retransmission", "finds the stuck batch, resends"),
                  "kpi": ("Warehouse Picking KPIs", "throughput per stage"),
                  "cctv": ("Tickets + CCTV bot", "footage attached to the ticket"),
                  "alert": ("Alerts", "WhatsApp · e-mail"), "desk": ("Service desk", "ticket with root cause")},
        "hub": ("CONTROL PLANE", "Topology Map", "sites · hosts · services"),
        "more": ["Replication watchdog", "NF-e intake hub", "Time-boxed DB access", "Rollouts as PO · ~80 sites"],
        "infra_t": "Infrastructure Topology Map: fleet agent, Sales Retransmission, Warehouse Picking KPIs, CCTV tickets, alerts",
        "follow": "Follow @GaviCode",
        "follow_sub": "IT from the trenches: automation, security and the stuff that only breaks in production",
        "follow_t": "Follow @GaviCode on social media",
        "port": "Explore my portfolio", "port_sub": "live demos · real cases · terminal · Ctrl+K",
        "port_t": "Open my portfolio at gavicode.github.io",
        "stack_h": "What I work with", "tools": "tools", "techs": "technologies",
        "cats": ["Languages", "Web &amp; back-end", "Data", "Infra &amp; ops", "Security &amp; privacy"],
        "labels": {},
    },
    "pt": {
        "pill": "aberto a projetos remotos",
        "role": "Automação de TI · DevOps · Segurança e Privacidade (DPO)",
        "roles": ["automatizo o que quebra duas vezes", "de olho em ~400 máquinas, 24/7",
                  "ferramentas abertas pra quem quiser", "privacidade desde o projeto · LGPD"],
        "stats": ["ferramentas abertas", "máquinas monitoradas", "unidades no ar"],
        "hero_t": "Gabriel Souza (@GaviCode): automação de TI, DevOps, segurança e privacidade",
        "focus": "AUTOMAÇÃO · SEGURANÇA · DADOS", "focus_t": "Automação, segurança e dados",
        "infra_bar": "gabriel@gavicode:~$ cat producao.map · código fechado, nomes e dados removidos",
        "infra_h": "Como as peças conversam",
        "nodes": {"pos": ("Servidores e PDVs", "~400 máquinas"), "wh": ("Centro de distrib.", "etapas da separação"),
                  "dvr": ("DVRs das lojas", "imagens do CFTV"), "agent": ("Agente da frota", "WebSocket + mTLS"),
                  "sales": ("Retransmissão de vendas", "acha o lote parado e reenvia"),
                  "kpi": ("Indicadores do CD", "quanto cada etapa separa"),
                  "cctv": ("Chamados + robô do CFTV", "a imagem já vai no chamado"),
                  "alert": ("Alertas", "WhatsApp · e-mail"), "desk": ("Service desk", "chamado com a causa")},
        "hub": ("PAINEL CENTRAL", "Mapa da rede", "unidades · máquinas · serviços"),
        "more": ["Vigia da replicação", "Central de XML de NF-e", "Acesso ao banco com prazo", "Implantações como PO · ~80 unidades"],
        "infra_t": "Mapa da infraestrutura: agente da frota, retransmissão de vendas, indicadores do CD, chamados de CFTV e alertas",
        "follow": "Siga @GaviCode",
        "follow_sub": "bastidores de TI de verdade: automação, segurança e o que só aparece em produção",
        "follow_t": "Siga @GaviCode nas redes sociais",
        "port": "Conheça meu portfólio", "port_sub": "demos ao vivo · casos reais · terminal · Ctrl+K",
        "port_t": "Abrir meu portfólio em gavicode.github.io",
        "stack_h": "Com o que eu trabalho", "tools": "ferramentas", "techs": "tecnologias",
        "cats": ["Linguagens", "Web e back-end", "Dados", "Infra e operação", "Segurança &amp; LGPD"],
        "labels": {"OData APIs": "APIs OData", "Least privilege": "Menor privilégio", "Zero-trust DLP": "DLP zero-trust"},
    },
}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def tw(text: str, size: float, k: float = 0.61) -> float:
    """Largura aproximada de um texto (sem medir fonte)."""
    return len(text) * size * k


def base_defs() -> str:
    return f"""
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/>
    </linearGradient>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="{INDIGO}"/><stop offset="1" stop-color="{PINK}"/>
    </linearGradient>
    <pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.1" fill="{INDIGO_L}" fill-opacity=".08"/>
    </pattern>"""


def titlebar(w: int, title: str) -> str:
    """Barra de janela de terminal: três bolinhas e o título no meio."""
    return f"""
  <path d="M1 28 A27 27 0 0 1 28 1 H{w-28} A27 27 0 0 1 {w-1} 28 V44 H1 Z" fill="#0e1511"/>
  <line x1="1" y1="44" x2="{w-1}" y2="44" stroke="{LINE}"/>
  <circle cx="30" cy="23" r="6.5" fill="#fb7185"/><circle cx="52" cy="23" r="6.5" fill="#fbbf24"/><circle cx="74" cy="23" r="6.5" fill="#4ade80"/>
  <text class="mono" x="{w/2}" y="28" font-size="15" fill="{MUTED}" text-anchor="middle">{esc(title)}</text>"""


def frame(w: int, h: int, period: float = 9, title: str | None = None) -> str:
    """Fundo, pontinhos, borda fixa, barra de terminal e um traço de luz correndo pela borda."""
    per = 2 * (w + h)
    bar = titlebar(w, title) if title else ""
    return bar and f"""
  <rect width="{w}" height="{h}" rx="28" fill="url(#bg)"/>
  <rect width="{w}" height="{h}" rx="28" fill="url(#dots)"/>{bar}
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="27" fill="none" stroke="{LINE}" stroke-width="2"/>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="27" fill="none" stroke="url(#edge)" stroke-width="2.5"
        stroke-linecap="round" stroke-dasharray="{per*0.12:.0f} {per*0.88:.0f}">
    <animate attributeName="stroke-dashoffset" from="0" to="-{per}" dur="{period}s" repeatCount="indefinite"/>
  </rect>""" or f"""
  <rect width="{w}" height="{h}" rx="28" fill="url(#bg)"/>
  <rect width="{w}" height="{h}" rx="28" fill="url(#dots)"/>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="27" fill="none" stroke="{LINE}" stroke-width="2"/>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="27" fill="none" stroke="url(#edge)" stroke-width="2.5"
        stroke-linecap="round" stroke-dasharray="{per*0.12:.0f} {per*0.88:.0f}">
    <animate attributeName="stroke-dashoffset" from="0" to="-{per}" dur="{period}s" repeatCount="indefinite"/>
  </rect>"""


def constellation(w: int, h: int, n: int, seed: int, opacity: float = 1.0, avoid: tuple | None = None) -> str:
    rnd = random.Random(seed)
    pts = [(rnd.uniform(30, w - 30), rnd.uniform(30, h - 30)) for _ in range(n)]
    if avoid:  # não deixa ponto cair em cima do texto
        ax0, ay0, ax1, ay1 = avoid
        pts = [(x, y) for x, y in pts if not (ax0 < x < ax1 and ay0 < y < ay1)]
    out = []
    for i, (x1, y1) in enumerate(pts):
        for x2, y2 in pts[i + 1:]:
            if math.dist((x1, y1), (x2, y2)) < 175:
                out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{INDIGO}" stroke-opacity=".11"/>')
    for i, (x, y) in enumerate(pts):
        c = rnd.choice([INDIGO_L, CYAN, PINK, INDIGO_L])
        out.append(f'<circle class="tw" cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(1.4, 2.6):.1f}" fill="{c}" '
                   f'style="animation-delay:{rnd.uniform(0, 5):.2f}s"/>')
    return f'<g opacity="{opacity}">' + "".join(out) + "</g>"


def svg(w: int, h: int, title: str, defs: str, style: str, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">
  <title id="t">{esc(title)}</title>
  <defs>{base_defs()}{defs}
    <style>
      .sans {{ {SANS}; }} .mono {{ {MONO}; }}
      .tw {{ animation: tw 5s ease-in-out infinite; }}
      @keyframes tw {{ 0%,100% {{ opacity:.25; }} 50% {{ opacity:1; }} }}
      .pulse {{ animation: pulse 1.8s ease-in-out infinite; }}
      @keyframes pulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.3; }} }}
      {style}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .rise, .in, .role:first-of-type {{ opacity: 1 !important; }} }}
    </style>
  </defs>{body}
</svg>
"""


# ---------------------------------------------------------------- abertura
def hero(avatar_b64: str, t: dict) -> str:
    W, H = 1600, 640
    roles = ["&gt; " + esc(r) for r in t["roles"]]
    role_cycle = 4 * len(roles)
    role_txt = "".join(
        f'<text class="role mono" x="92" y="352" font-size="25" fill="{CYAN}" style="animation-delay:{i*4}s">{r}</text>'
        for i, r in enumerate(roles)
    )

    chips = [("Python", "#60a5fa"), ("TypeScript", "#3b82f6"), ("C# / .NET", "#a78bfa"), ("SQL Server", "#f87171"),
             ("PowerShell", "#38bdf8"), ("Docker", CYAN), ("Active Directory", INDIGO), ("LGPD / GDPR", GREEN)]
    chip_svg, x, y = [], 92, 392
    for i, (name, color) in enumerate(chips):
        cw = tw(name, 18) + 52
        if x + cw > 960:
            x, y = 92, y + 54
        chip_svg.append(f"""
    <g>
      <rect x="{x}" y="{y}" width="{cw:.0f}" height="40" rx="20" fill="#0e1511" stroke="#2c4234"/>
      <rect class="hl" x="{x}" y="{y}" width="{cw:.0f}" height="40" rx="20" fill="{color}" fill-opacity=".12" stroke="{color}" stroke-width="1.6" style="animation-delay:{i*0.8:.1f}s"/>
      <circle cx="{x+22}" cy="{y+20}" r="5" fill="{color}"/>
      <text class="sans" x="{x+36}" y="{y+26}" font-size="18" fill="#d8e6dc">{esc(name)}</text>
    </g>""")
        x += cw + 12

    stats = [("15+", t["stats"][0], INDIGO, "&lt;/&gt;"), ("~400", t["stats"][1], CYAN, "▣"),
             ("~80", t["stats"][2], PINK, "◎")]
    st_svg = []
    for i, (num, label, color, glyph) in enumerate(stats):
        sx = 92 + i * 290
        st_svg.append(f"""
    <g class="rise" style="animation-delay:{0.3+i*0.2:.1f}s">
      <rect x="{sx}" y="528" width="58" height="58" rx="16" fill="{color}" fill-opacity=".13" stroke="{color}" stroke-opacity=".7"/>
      <text class="mono" x="{sx+29}" y="565" font-size="20" font-weight="700" fill="{color}" text-anchor="middle">{glyph}</text>
      <text class="sans" x="{sx+76}" y="560" font-size="38" font-weight="800" fill="#e6f3ea">{num}</text>
      <text class="sans" x="{sx+78}" y="584" font-size="16" fill="{MUTED}">{label}</text>
    </g>""")

    cx, cy, r = 1255, 300, 178
    style = f"""
      .role {{ opacity:0; animation: role {role_cycle}s infinite; }}
      @keyframes role {{ 0%,23% {{ opacity:1; }} 25%,100% {{ opacity:0; }} }}
      .type {{ animation: type 4s steps(36) infinite; }}
      @keyframes type {{ 0% {{ width:0; }} 40%,88% {{ width:760px; }} 100% {{ width:0; }} }}
      .caret {{ animation: blink 1s steps(1) infinite; }}
      @keyframes blink {{ 50% {{ opacity:0; }} }}
      .hl {{ opacity:0; animation: hl 6.4s ease-in-out infinite; }}
      @keyframes hl {{ 0%,100% {{ opacity:0; }} 6%,14% {{ opacity:1; }} 24% {{ opacity:0; }} }}
      .rise {{ opacity:0; animation: rise .9s ease-out forwards; }}
      @keyframes rise {{ from {{ opacity:0; transform: translateY(14px); }} to {{ opacity:1; transform:none; }} }}
      .float {{ animation: float 6s ease-in-out infinite; }}
      @keyframes float {{ 0%,100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-8px); }} }}"""

    defs = f"""
    <radialGradient id="glowR" cx="{cx/W:.3f}" cy="{cy/H:.3f}" r=".42">
      <stop offset="0" stop-color="#22c55e" stop-opacity=".42"/><stop offset="1" stop-color="#22c55e" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowL" cx="0" cy="1" r=".6">
      <stop offset="0" stop-color="{CYAN}" stop-opacity=".16"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="name" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#dcfce7"/><stop offset="1" stop-color="{INDIGO_L}"/>
    </linearGradient>
    <clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
    <clipPath id="typing"><rect class="type" x="88" y="322" width="0" height="42"/></clipPath>"""

    body = f"""{frame(W, H, 10, "gabriel@gavicode: ~")}
  <rect width="{W}" height="{H}" rx="28" fill="url(#glowR)"/>
  <rect width="{W}" height="{H}" rx="28" fill="url(#glowL)"/>
  {constellation(W, H, 44, 7, .9, (60, 60, 1000, 610))}

  <g class="rise">
    <rect x="92" y="70" width="{tw(t['pill'], 17) + 70:.0f}" height="40" rx="20" fill="{GREEN}" fill-opacity=".1" stroke="{GREEN}" stroke-opacity=".6"/>
    <circle class="pulse" cx="116" cy="90" r="6" fill="{GREEN}"/>
    <text class="sans" x="132" y="96" font-size="17" font-weight="600" fill="#d1fae5">{esc(t['pill'])}</text>
  </g>

  <text class="mono" x="92" y="150" font-size="19" fill="{GREEN}">gabriel@gavicode<tspan fill="{MUTED}">:~$</tspan> <tspan fill="#e6f3ea">whoami</tspan></text>
  <text class="sans" x="88" y="234" font-size="90" font-weight="800" fill="url(#name)" letter-spacing="-3">Gabriel Souza</text>
  <text class="sans" x="92" y="284" font-size="24" fill="{INDIGO_L}">{t['role']}</text>

  <g clip-path="url(#typing)">{role_txt}</g>
  {''.join(chip_svg)}
  {''.join(st_svg)}

  <g class="float">
    <circle cx="{cx}" cy="{cy}" r="{r+48}" fill="none" stroke="{INDIGO}" stroke-opacity=".35" stroke-dasharray="3 11">
      <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="60s" repeatCount="indefinite"/>
    </circle>
    <circle cx="{cx}" cy="{cy}" r="{r+24}" fill="none" stroke="url(#edge)" stroke-width="4" stroke-linecap="round"
            stroke-dasharray="{2*math.pi*(r+24)*0.28:.0f} {2*math.pi*(r+24)*0.72:.0f}">
      <animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="9s" repeatCount="indefinite"/>
    </circle>
    <g><circle cx="{cx+r+48}" cy="{cy}" r="7" fill="{CYAN}"/><circle cx="{cx+r+48}" cy="{cy}" r="14" fill="{CYAN}" fill-opacity=".2"/>
      <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="14s" repeatCount="indefinite"/></g>
    <g><circle cx="{cx-r-48}" cy="{cy}" r="5" fill="{PINK}"/>
      <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="-360 {cx} {cy}" dur="20s" repeatCount="indefinite"/></g>
    <circle cx="{cx}" cy="{cy}" r="{r+3}" fill="#070a08" stroke="#2c4234" stroke-width="6"/>
    <image href="data:image/jpeg;base64,{avatar_b64}" x="{cx-r}" y="{cy-r}" width="{2*r}" height="{2*r}" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>
  </g>
  <g class="rise" style="animation-delay:.6s">
    <rect x="{cx-118}" y="548" width="236" height="48" rx="24" fill="#0e1511" stroke="{INDIGO}" stroke-opacity=".7"/>
    <circle class="pulse" cx="{cx-90}" cy="572" r="6" fill="{PINK}"/>
    <text class="sans" x="{cx+8}" y="579" font-size="21" font-weight="700" fill="#e6f3ea" text-anchor="middle">@GaviCode</text>
  </g>"""
    return svg(W, H, t["hero_t"], defs, style, body)


# ---------------------------------------------------------------- faixa
def focus(t: dict) -> str:
    W, H = 1600, 300
    title = t["focus"]
    sub = "PYTHON  /  TYPESCRIPT  /  SQL SERVER  /  POWERSHELL  /  ACTIVE DIRECTORY  /  LGPD"
    defs = f"""
    <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="700" y2="0" spreadMethod="reflect">
      <stop offset="0" stop-color="{INDIGO_L}"/><stop offset=".45" stop-color="#ffffff"/><stop offset=".55" stop-color="#ffffff"/><stop offset="1" stop-color="{CYAN}"/>
      <animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="1400 0" dur="6s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="sweep" x1="0" x2="1">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="{CYAN}" stop-opacity=".22"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="mid" cx=".5" cy=".5" r=".55">
      <stop offset="0" stop-color="#22c55e" stop-opacity=".3"/><stop offset="1" stop-color="#22c55e" stop-opacity="0"/>
    </radialGradient>"""

    circuits = []
    left = ["M0 70 H110 L150 110 H250", "M0 150 H230", "M0 230 H120 L160 190 H250"]
    for i, d in enumerate(left):
        mirrored = d.replace("M0", f"M{W}")
        # espelha: x -> W - x
        parts = []
        for tok in d.split():
            if tok[0] in "MHL":
                cmd, nums = tok[0], tok[1:]
                if cmd == "H":
                    parts.append(f"H{W-float(nums):.0f}")
                else:
                    parts.append(f"{cmd}{W-float(nums):.0f}")
            else:
                parts.append(tok)
        mirrored = " ".join(parts)
        for j, path in enumerate((d, mirrored)):
            pid = f"c{i}{j}"
            color = [CYAN, PINK, INDIGO_L][i]
            circuits.append(f"""
    <path id="{pid}" d="{path}" fill="none" stroke="{color}" stroke-opacity=".28" stroke-width="2"/>
    <circle r="4.5" fill="{color}"><animateMotion dur="{2.4+i*0.5:.1f}s" begin="{j*0.7+i*0.3:.1f}s" repeatCount="indefinite"><mpath href="#{pid}"/></animateMotion></circle>""")
    ends = []
    for y in (110, 150, 190):
        ends.append(f'<circle cx="252" cy="{y}" r="5" fill="none" stroke="{INDIGO_L}" stroke-width="2"/>'
                    f'<circle cx="{W-252}" cy="{y}" r="5" fill="none" stroke="{INDIGO_L}" stroke-width="2"/>')

    style = ".scan { animation: scan 5s linear infinite; } @keyframes scan { from { transform: translateX(-200px); } to { transform: translateX(1700px); } }"
    body = f"""{frame(W, H, 12, "gabriel@gavicode:~$ cat focus.txt")}
  <rect width="{W}" height="{H}" rx="28" fill="url(#mid)"/>
  {constellation(W, H, 22, 3, .6)}
  {''.join(circuits)}{''.join(ends)}
  <rect class="scan" x="0" y="0" width="180" height="{H}" fill="url(#sweep)"/>
  <text class="sans" x="{W/2}" y="168" font-size="62" font-weight="800" fill="url(#shine)" text-anchor="middle" letter-spacing="1">{esc(title)}</text>
  <text class="mono" x="{W/2}" y="220" font-size="17" fill="{MUTED}" text-anchor="middle" letter-spacing="2">{esc(sub)}</text>
  <rect x="{W/2-90}" y="242" width="180" height="3" rx="1.5" fill="url(#edge)"/>"""
    return svg(W, H, t["focus_t"], defs, style, body)


# ---------------------------------------------------------------- cartões
def card(mono: str, title: str, lines: list[str], tags: list[str], pill: str, accent: str, live: bool) -> str:
    W, H = 780, 360
    per = 2 * (W + H)
    pill_w = tw(pill, 15) + 46
    tag_svg, x = [], 40
    for t in tags:
        cw = tw(t, 15) + 28
        tag_svg.append(f'<rect x="{x}" y="290" width="{cw:.0f}" height="34" rx="17" fill="#101a14" stroke="#2c4234"/>'
                       f'<text class="sans" x="{x+14}" y="312" font-size="15" fill="#c4d6c9">{esc(t)}</text>')
        x += cw + 10
    text_lines = "".join(
        f'<text class="sans" x="40" y="{212+i*32}" font-size="19" fill="{MUTED}">{esc(l)}</text>' for i, l in enumerate(lines)
    )
    dot = GREEN if live else accent
    defs = f"""
    <radialGradient id="g" cx="1" cy="0" r=".9">
      <stop offset="0" stop-color="{accent}" stop-opacity=".35"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070a08"/><stop offset="1" stop-color="#0b100d"/></linearGradient>"""
    style = """.breath { animation: breath 5s ease-in-out infinite; } @keyframes breath { 0%,100% { opacity:.55; } 50% { opacity:1; } }
      .cur { animation: blink 1s steps(1) infinite; } @keyframes blink { 50% { opacity:0; } }
      .nudge { animation: nudge 2s ease-in-out infinite; } @keyframes nudge { 0%,100% { transform: translateX(0); } 50% { transform: translateX(6px); } }"""
    body = f"""
  <rect width="{W}" height="{H}" rx="24" fill="url(#cbg)"/>
  <rect width="{W}" height="{H}" rx="24" fill="url(#dots)"/>
  <rect class="breath" width="{W}" height="{H}" rx="24" fill="url(#g)"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="23" fill="none" stroke="{LINE}" stroke-width="2"/>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="23" fill="none" stroke="{accent}" stroke-width="2.5" stroke-linecap="round"
        stroke-dasharray="{per*0.1:.0f} {per*0.9:.0f}">
    <animate attributeName="stroke-dashoffset" from="0" to="-{per}" dur="7s" repeatCount="indefinite"/>
  </rect>
  <rect x="40" y="38" width="76" height="76" rx="20" fill="{accent}" fill-opacity=".14" stroke="{accent}" stroke-opacity=".8"/>
  <text class="mono" x="78" y="{84 if len(mono) <= 3 else 82}" font-size="{24 if len(mono) <= 3 else 19}" font-weight="800" fill="{accent}" text-anchor="middle">{esc(mono)}</text>
  <rect x="{W-40-pill_w:.0f}" y="44" width="{pill_w:.0f}" height="34" rx="17" fill="{dot}" fill-opacity=".12" stroke="{dot}" stroke-opacity=".7"/>
  <circle class="pulse" cx="{W-40-pill_w+20:.0f}" cy="61" r="5" fill="{dot}"/>
  <text class="mono" x="{W-40-pill_w+32:.0f}" y="66" font-size="15" font-weight="700" fill="{dot}">{esc(pill)}</text>
  <text class="mono" x="40" y="166" font-size="30" font-weight="800" fill="#e6f3ea"><tspan fill="{accent}">~/</tspan>{esc(title)}<tspan class="cur" fill="{accent}">▋</tspan></text>
  {text_lines}
  {''.join(tag_svg)}
  <text class="sans nudge" x="{W-58}" y="318" font-size="30" fill="{accent}">→</text>"""
    return svg(W, H, f"{title}: {' '.join(lines)}", defs, style, body)


PROJECTS = [  # (slug, sigla, cor, ao vivo, {língua: (linhas, etiquetas, selo)})
    ("GaviTax", "IBS", "#4ade80", True, {
        "en": (["Catches IBS/CBS tax-reform errors in", "e-invoices before SEFAZ rejects them."],
               ["Python", "JavaScript", "SQL", "GitHub Action"], "LIVE DEMO"),
        "pt": (["Acha o erro de IBS/CBS na nota fiscal", "antes de a SEFAZ devolver."],
               ["Python", "JavaScript", "SQL", "GitHub Action"], "DEMO NO AR")}),
    ("GaviShield-AI", "MCP", "#4ade80", True, {
        "en": (["Finds hidden instructions and credential", "leaks in AI agent and MCP config files."],
               ["Python", "Zero deps", "SARIF"], "LIVE DEMO"),
        "pt": (["Pega instrução escondida e senha vazando", "nos arquivos de agentes de IA e MCP."],
               ["Python", "Sem dependências", "SARIF"], "DEMO NO AR")}),
    ("GaviHunt", "EVT", "#67e8f9", True, {
        "en": (["Read-only Windows log triage after an", "incident. 18 rules on MITRE ATT&CK."],
               ["PowerShell", "Python", "Pester"], "LIVE DEMO"),
        "pt": (["Primeira olhada nos logs do Windows depois", "do incidente, sem mexer em nada. 18 regras."],
               ["PowerShell", "Python", "MITRE ATT&CK"], "DEMO NO AR")}),
    ("GaviCNPJ", "CNPJ", "#fbbf24", False, {
        "en": (["Ready for the 2026 alphanumeric CNPJ.", "Finds old digit-only checks in your code."],
               ["TypeScript", "CLI", "Library"], "CLI + LIB"),
        "pt": (["O CNPJ vai ter letras em 2026. Isto acha", "no seu código a validação que vai quebrar."],
               ["TypeScript", "CLI", "Biblioteca"], "CLI + LIB")}),
    ("GaviMask", "PII", "#fbbf24", False, {
        "en": (["Masks CPF, cards, keys and internal IPs", "in logs and screenshots before you share."],
               ["Python", "OCR", "CI check"], "DOCS"),
        "pt": (["Esconde CPF, cartão, senha e IP interno", "do print e do log antes de você mandar."],
               ["Python", "OCR", "Roda no CI"], "DOCS")}),
    ("GaviSQL", "SQL", "#f87171", False, {
        "en": (["Real SQL Server fixes, rebuilt on fake", "data with the before and the after."],
               ["T-SQL", "SQL Server 2022", "CI"], "CI TESTED"),
        "pt": (["Consultas que travavam o SQL Server e como", "resolvi. Antes e depois, com dados fictícios."],
               ["T-SQL", "SQL Server 2022", "CI"], "TESTADO NO CI")}),
]


# ---------------------------------------------------------------- mapa
def infra(t: dict) -> str:
    W, H = 1600, 660
    geo = {
        "pos": (60, 150, 270, CYAN), "wh": (60, 305, 270, "#fbbf24"), "dvr": (60, 460, 270, PINK),
        "agent": (450, 110, 320, CYAN), "sales": (450, 235, 320, GREEN), "kpi": (450, 360, 320, "#fbbf24"),
        "cctv": (450, 485, 320, PINK), "alert": (1300, 175, 250, "#f87171"), "desk": (1300, 420, 250, INDIGO_L),
    }
    nodes = {k: (x, y, w, *t["nodes"][k], c) for k, (x, y, w, c) in geo.items()}
    hub = (890, 250, 300, 150)
    NH = 84

    def right(k):
        x, y, w, *_ = nodes[k]
        return x + w, y + NH / 2

    def left(k):
        x, y, *_ = nodes[k]
        return x, y + NH / 2

    hub_l = (hub[0], hub[1] + hub[3] / 2)
    hub_r = (hub[0] + hub[2], hub[1] + hub[3] / 2)

    def curve(a, b):
        mx = (a[0] + b[0]) / 2
        return f"M{a[0]:.0f} {a[1]:.0f} C{mx:.0f} {a[1]:.0f} {mx:.0f} {b[1]:.0f} {b[0]:.0f} {b[1]:.0f}"

    edges = [
        (right("pos"), left("agent"), CYAN, 2.6), (right("pos"), left("sales"), GREEN, 3.0),
        (right("wh"), left("kpi"), "#fbbf24", 2.8), (right("dvr"), left("cctv"), PINK, 3.2),
        (right("agent"), hub_l, CYAN, 2.4), (right("sales"), hub_l, GREEN, 2.2),
        (right("kpi"), hub_l, "#fbbf24", 2.6), (right("cctv"), left("desk"), PINK, 3.4),
        (hub_r, left("alert"), "#f87171", 2.0), (hub_r, left("desk"), INDIGO_L, 2.3),
    ]
    e_svg = []
    for i, (a, b, color, dur) in enumerate(edges):
        d = curve(a, b)
        e_svg.append(f"""
    <path id="e{i}" d="{d}" fill="none" stroke="#1d2b22" stroke-width="2.5"/>
    <path d="{d}" fill="none" stroke="{color}" stroke-opacity=".5" stroke-width="2" stroke-dasharray="5 11">
      <animate attributeName="stroke-dashoffset" from="32" to="0" dur="1.2s" repeatCount="indefinite"/></path>
    <circle r="5.5" fill="{color}"><animateMotion dur="{dur}s" begin="{i*0.37:.2f}s" repeatCount="indefinite"><mpath href="#e{i}"/></animateMotion></circle>
    <circle r="12" fill="{color}" fill-opacity=".18"><animateMotion dur="{dur}s" begin="{i*0.37:.2f}s" repeatCount="indefinite"><mpath href="#e{i}"/></animateMotion></circle>""")

    n_svg = []
    for i, (k, (x, y, w, label, sub, color)) in enumerate(nodes.items()):
        n_svg.append(f"""
    <g>
      <rect x="{x}" y="{y}" width="{w}" height="{NH}" rx="18" fill="#0e1511" stroke="{color}" stroke-opacity=".55" stroke-width="1.6"/>
      <rect x="{x}" y="{y+18}" width="4" height="{NH-36}" rx="2" fill="{color}"/>
      <circle class="pulse" cx="{x+w-22}" cy="{y+22}" r="5" fill="{color}" style="animation-delay:{i*0.2:.1f}s"/>
      <text class="sans" x="{x+22}" y="{y+37}" font-size="18" font-weight="700" fill="#e6f3ea">{esc(label)}</text>
      <text class="sans" x="{x+22}" y="{y+63}" font-size="14" fill="{MUTED}">{esc(sub)}</text>
    </g>""")

    hx, hy, hw, hh = hub
    hub_svg = f"""
    <rect class="hubglow" x="{hx-14}" y="{hy-14}" width="{hw+28}" height="{hh+28}" rx="32" fill="none" stroke="{INDIGO}" stroke-width="2"/>
    <rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="24" fill="#0f1f16" stroke="url(#edge)" stroke-width="2.5"/>
    <text class="mono" x="{hx+hw/2}" y="{hy+46}" font-size="14" fill="{INDIGO_L}" text-anchor="middle" letter-spacing="3">{t['hub'][0]}</text>
    <text class="sans" x="{hx+hw/2}" y="{hy+88}" font-size="28" font-weight="800" fill="#ffffff" text-anchor="middle">{t['hub'][1]}</text>
    <text class="sans" x="{hx+hw/2}" y="{hy+118}" font-size="15" fill="{MUTED}" text-anchor="middle">{t['hub'][2]}</text>"""

    more = t["more"]
    m_svg, x = [], 60
    for i, m in enumerate(more):
        cw = tw(m, 16) + 46
        m_svg.append(f'<rect x="{x}" y="600" width="{cw:.0f}" height="38" rx="19" fill="#0e1511" stroke="#2c4234"/>'
                     f'<circle class="pulse" cx="{x+20}" cy="619" r="4.5" fill="{GREEN}" style="animation-delay:{i*0.4:.1f}s"/>'
                     f'<text class="sans" x="{x+34}" y="625" font-size="16" fill="#c4d6c9">{esc(m)}</text>')
        x += cw + 12

    style = ".hubglow { animation: hg 2.6s ease-in-out infinite; } @keyframes hg { 0%,100% { opacity:.15; } 50% { opacity:.8; } }"
    body = f"""{frame(W, H, 11, t["infra_bar"])}
  {constellation(W, H, 20, 11, .5)}
  <text class="sans" x="60" y="92" font-size="24" font-weight="800" fill="#e6f3ea"><tspan fill="{GREEN}">#</tspan> {t['infra_h']}</text>
  {''.join(e_svg)}
  {''.join(n_svg)}
  {hub_svg}
  {''.join(m_svg)}"""
    return svg(W, H, t["infra_t"], "", style, body)


# ---------------------------------------------------------------- redes
# Ícones no estilo de app, com as cores oficiais. Desenhos: Simple Icons (CC0).
IG_GRAD = [("0", "#FEDA75"), (".3", "#FA7E1E"), (".55", "#D62976"), (".8", "#962FBF"), ("1", "#4F5BD5")]
SOCIALS = [  # (nome, fundo, cor do símbolo, cor do brilho)
    ("youtube", "#FF0000", "#ffffff", "#FF0000"), ("tiktok", "#000000", "tiktok", "#FE2C55"),
    ("instagram", "ig", "#ffffff", "#D62976"), ("threads", "#000000", "#ffffff", "#93a99a"),
    ("x", "#000000", "#ffffff", "#93a99a"), ("facebook", "#0866FF", "#ffffff", "#0866FF"),
    ("substack", "#FF6719", "#ffffff", "#FF6719"), ("linkedin", "#0A66C2", "#ffffff", "#0A66C2"),
]


def social_icon(path_d: str, bg: str, fg: str, glow: str, delay: float) -> str:
    S, t, k = 140, 18, 104  # tamanho total, margem, lado do ícone
    fill_bg = "url(#ig)" if bg == "ig" else bg
    g = 58 / 24  # símbolo de 24 -> 58 px
    gx = t + (k - 58) / 2
    if fg == "tiktok":  # o efeito oficial: ciano e rosa deslocados atrás do branco
        glyph = (f'<g transform="translate({gx-2.2:.1f} {gx-1.6:.1f}) scale({g:.4f})"><path d="{path_d}" fill="#25F4EE"/></g>'
                 f'<g transform="translate({gx+2.2:.1f} {gx+1.6:.1f}) scale({g:.4f})"><path d="{path_d}" fill="#FE2C55"/></g>'
                 f'<g transform="translate({gx:.1f} {gx:.1f}) scale({g:.4f})"><path d="{path_d}" fill="#ffffff"/></g>')
    else:
        glyph = f'<g transform="translate({gx:.1f} {gx:.1f}) scale({g:.4f})"><path d="{path_d}" fill="{fg}"/></g>'
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in IG_GRAD)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}">
  <defs>
    <linearGradient id="ig" x1="0" y1="1" x2="1" y2="0">{stops}</linearGradient>
    <linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>
    <clipPath id="tile"><rect x="{t}" y="{t}" width="{k}" height="{k}" rx="28"/></clipPath>
    <style>
      .bob {{ animation: bob 3s ease-in-out {delay:.2f}s infinite; }}
      @keyframes bob {{ 0%,100% {{ transform: translateY(3px); }} 50% {{ transform: translateY(-5px); }} }}
      .glow {{ animation: glow 3s ease-in-out {delay:.2f}s infinite; }}
      @keyframes glow {{ 0%,100% {{ opacity:.25; }} 50% {{ opacity:.7; }} }}
      .sweep {{ animation: sweep 4s ease-in-out {delay:.2f}s infinite; }}
      @keyframes sweep {{ 0%,60% {{ transform: translateX(-140px) skewX(-20deg); }} 100% {{ transform: translateX(160px) skewX(-20deg); }} }}
      @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
    </style>
  </defs>
  <rect class="glow" x="{t+8}" y="{t+14}" width="{k-16}" height="{k-10}" rx="28" fill="{glow}" filter="url(#blur)"/>
  <g class="bob">
    <rect x="{t}" y="{t}" width="{k}" height="{k}" rx="28" fill="{fill_bg}"/>
    {'<rect x="%d" y="%d" width="%d" height="%d" rx="28" fill="none" stroke="#2c4234" stroke-width="2"/>' % (t, t, k, k) if bg == "#000000" else ""}
    {glyph}
    <g clip-path="url(#tile)">
      <rect x="{t}" y="{t}" width="{k}" height="{k/2}" fill="url(#gloss)"/>
      <rect class="sweep" x="{t}" y="{t-10}" width="40" height="{k+20}" fill="url(#shine)"/>
    </g>
  </g>
</svg>
"""


def follow_banner(t: dict) -> str:
    W, H = 1600, 230
    brand = ["#FF0000", "#FE2C55", "#25F4EE", "#D62976", "#FA7E1E", "#0866FF", "#FF6719", "#0A66C2"]
    rnd = random.Random(21)
    bubbles = []
    for i in range(26):
        x = rnd.uniform(40, W - 40)
        c = brand[i % len(brand)]
        r = rnd.uniform(3, 7)
        dur = rnd.uniform(5, 9)
        bubbles.append(f'<circle cx="{x:.0f}" cy="{H+10}" r="{r:.1f}" fill="{c}" fill-opacity=".8">'
                       f'<animate attributeName="cy" from="{H+10}" to="-10" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/>'
                       f'<animate attributeName="opacity" values="0;1;1;0" dur="{dur:.1f}s" begin="-{rnd.uniform(0, dur):.1f}s" repeatCount="indefinite"/></circle>')
    stops = "".join(f'<stop offset="{i/(len(brand)-1):.2f}" stop-color="{c}"/>' for i, c in enumerate(brand))
    defs = f"""
    <linearGradient id="brand" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="900" y2="0" spreadMethod="reflect">{stops}
      <animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="1800 0" dur="8s" repeatCount="indefinite"/>
    </linearGradient>"""
    style = """
      .pop { animation: pop 2.4s ease-in-out infinite; transform-origin: 800px 120px; }
      @keyframes pop { 0%,100% { transform: scale(1); } 50% { transform: scale(1.03); } }
      .arrow { animation: arrow 1.4s ease-in-out infinite; }
      @keyframes arrow { 0%,100% { transform: translateY(0); opacity:.5; } 50% { transform: translateY(8px); opacity:1; } }
      .cur { animation: cur 1.05s steps(1) infinite; }
      @keyframes cur { 50% { opacity: 0; } }"""
    body = f"""{frame(W, H, 8, "gabriel@gavicode:~$ follow --everywhere")}
  {''.join(bubbles)}
  <g class="pop">
    <text class="sans" x="{W/2-16}" y="122" font-size="64" font-weight="800" fill="url(#brand)" text-anchor="middle">{esc(t['follow'])}</text>
  </g>
  <rect class="cur" x="{W/2-16+tw(t['follow'], 64, .6)/2+16:.0f}" y="76" width="30" height="54" rx="3" fill="{GREEN}"/>
  <text class="sans" x="{W/2}" y="168" font-size="20" fill="{MUTED}" text-anchor="middle">{esc(t['follow_sub'])}</text>
  <g class="arrow">
    <path d="M{W/2-14} 192 L{W/2} 206 L{W/2+14} 192" fill="none" stroke="url(#edge)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  </g>"""
    return svg(W, H, t["follow_t"], defs, style, body)


def portfolio_button(t: dict) -> str:
    """Botão grande pro portfólio: janela de navegador, chamada e seta andando."""
    W, H = 1000, 160
    defs = f"""
    <linearGradient id="go" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{GREEN}"/>
    </linearGradient>
    <radialGradient id="halo" cx=".5" cy=".5" r=".5">
      <stop offset="0" stop-color="{GREEN}" stop-opacity=".35"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/>
    </radialGradient>"""
    style = """
      .nudge { animation: nudge 1.6s ease-in-out infinite; }
      @keyframes nudge { 0%,100% { transform: translateX(0); } 50% { transform: translateX(7px); } }
      .glow { animation: glow 2.6s ease-in-out infinite; transform-origin: 900px 80px; }
      @keyframes glow { 0%,100% { transform: scale(.85); opacity:.5; } 50% { transform: scale(1.15); opacity:1; } }
      .cur { animation: cur 1.05s steps(1) infinite; }
      @keyframes cur { 50% { opacity: 0; } }
      .scan { animation: scan 3.2s ease-in-out infinite; }
      @keyframes scan { 0%,100% { transform: translateY(0); opacity:.2; } 50% { transform: translateY(34px); opacity:.9; } }"""
    cmd = "$ open gavicode.github.io"
    body = f"""{frame(W, H, 7)}
  <g transform="translate(44 34)">
    <rect width="132" height="92" rx="14" fill="#0e1511" stroke="{LINE}" stroke-width="2"/>
    <path d="M0 14 A14 14 0 0 1 14 0 H118 A14 14 0 0 1 132 14 V24 H0 Z" fill="#14201a"/>
    <circle cx="14" cy="12" r="3.6" fill="#fb7185"/><circle cx="26" cy="12" r="3.6" fill="#fbbf24"/><circle cx="38" cy="12" r="3.6" fill="{GREEN}"/>
    <rect x="14" y="36" width="58" height="8" rx="4" fill="{CYAN}" fill-opacity=".8"/>
    <rect x="14" y="52" width="104" height="6" rx="3" fill="{DIM}"/>
    <rect x="14" y="64" width="84" height="6" rx="3" fill="{DIM}"/>
    <rect x="84" y="34" width="34" height="12" rx="6" fill="{GREEN}" fill-opacity=".9"/>
    <rect class="scan" x="6" y="30" width="120" height="2" fill="{GREEN}"/>
  </g>
  <text class="mono" x="210" y="58" font-size="19" fill="{GREEN}">{esc(cmd)}</text>
  <rect class="cur" x="{210+tw(cmd, 19, .6)+6:.0f}" y="42" width="11" height="20" rx="2" fill="{GREEN}"/>
  <text class="sans" x="210" y="104" font-size="44" font-weight="800" fill="#ecfdf5">{esc(t['port'])}</text>
  <text class="mono" x="210" y="134" font-size="17" fill="{MUTED}">{esc(t['port_sub'])}</text>
  <circle class="glow" cx="900" cy="80" r="62" fill="url(#halo)"/>
  <circle cx="900" cy="80" r="40" fill="url(#go)"/>
  <g class="nudge">
    <path d="M884 80 H914 M902 66 L916 80 L902 94" fill="none" stroke="{BG0}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
  </g>"""
    return svg(W, H, t["port_t"], defs, style, body)


# ---------------------------------------------------------------- pilha
def _custom(kind: str, c: str) -> str:
    """Símbolos próprios (24x24) para o que não tem logo oficial."""
    if kind == "ad":
        return (f'<path d="M12 6.5 L5.5 17.5 M12 6.5 L18.5 17.5 M5.5 17.5 H18.5" stroke="{c}" stroke-width="1.8" fill="none"/>'
                f'<circle cx="12" cy="5" r="3.2" fill="{c}"/><circle cx="5" cy="18.5" r="3.2" fill="{c}"/><circle cx="19" cy="18.5" r="3.2" fill="{c}"/>')
    if kind == "lgpd":
        return (f'<path d="M12 1 L21 4.8 V11 C21 17 17.2 21.4 12 23 C6.8 21.4 3 17 3 11 V4.8 Z" fill="{c}"/>'
                '<path d="M7.5 12 L10.8 15.2 L16.8 8.8" stroke="#FFDF00" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "gdpr":
        dots = "".join(f'<circle cx="{12+7.6*math.cos(i*math.pi/6):.2f}" cy="{12+7.6*math.sin(i*math.pi/6):.2f}" r="1.35" fill="#FFCC00"/>' for i in range(12))
        return f'<circle cx="12" cy="12" r="11.5" fill="{c}"/>{dots}'
    if kind == "dpo":
        return (f'<path d="M12 1 L21 4.8 V11 C21 17 17.2 21.4 12 23 C6.8 21.4 3 17 3 11 V4.8 Z" fill="{c}"/>'
                '<circle cx="12" cy="10" r="2.6" fill="#070a08"/><path d="M10.8 11.5 H13.2 L14 17 H10 Z" fill="#070a08"/>')
    if kind == "lock":
        return (f'<path d="M7 10 V7.5 A5 5 0 0 1 17 7.5 V10" stroke="{c}" stroke-width="2.4" fill="none"/>'
                f'<rect x="4" y="10" width="16" height="12" rx="3" fill="{c}"/><circle cx="12" cy="15.5" r="1.9" fill="#070a08"/>')
    if kind == "key":
        return (f'<circle cx="7.5" cy="12" r="5" stroke="{c}" stroke-width="2.6" fill="none"/>'
                f'<path d="M12.5 12 H22 M18.5 12 V16 M21.5 12 V15" stroke="{c}" stroke-width="2.6" fill="none" stroke-linecap="round"/>')
    if kind == "dfir":
        return (f'<circle cx="10" cy="10" r="6.5" stroke="{c}" stroke-width="2.6" fill="none"/>'
                f'<path d="M15 15 L21.5 21.5" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
                f'<path d="M7 10 H8.5 L9.5 7.5 L11 12.5 L12 10 H13" stroke="{c}" stroke-width="1.4" fill="none"/>')
    # texto curto dentro de um quadro (GLPI, ATT&CK, OData)
    size = {"GLPI": 7.4, "ATT&CK": 5.4, "OData": 6.6}.get(kind, 7)
    return (f'<rect x="1" y="4" width="22" height="16" rx="4" fill="none" stroke="{c}" stroke-width="1.8"/>'
            f'<text x="12" y="{12+size*0.36:.1f}" font-size="{size}" font-weight="800" fill="{c}" text-anchor="middle" '
            f'style="{SANS}">{esc(kind)}</text>')


STACK = [
    ("Languages", "#60a5fa", [
        ("Python", "python", "#4B8BBE"), ("TypeScript", "typescript", "#3178C6"), ("JavaScript", "javascript", "#F7DF1E"),
        ("C#", "csharp", "#A179DC"), ("PowerShell", "powershell", "#5391FE"), ("Bash", "gnubash", "#4EAA25"),
        ("HTML5", "html5", "#E34F26"), ("CSS", "css", "#8b5cf6")]),
    ("Web & back-end", CYAN, [
        ("Node.js", "nodedotjs", "#5FA04E"), ("Next.js", "nextdotjs", "#ffffff"), ("React", "react", "#61DAFB"),
        ("FastAPI", "fastapi", "#009688"), (".NET 8", "dotnet", "#7C5CE0"), ("Prisma", "prisma", "#e2e8f0"),
        ("Playwright", "playwright", "#2EAD33")]),
    ("Data", "#f87171", [
        ("SQL Server", "microsoftsqlserver", "#CC2927"), ("PostgreSQL", "postgresql", "#4169E1"), ("MySQL", "mysql", "#00a8d6"),
        ("SQLite", "sqlite", "#3d9bd8"), ("OData APIs", "@OData", "#f59e0b")]),
    ("Infra & ops", GREEN, [
        ("Windows Server", "windows", "#0078D4"), ("Active Directory", "@ad", "#3b9cff"), ("Linux", "linux", "#FCC624"),
        ("Docker", "docker", "#2496ED"), ("Nginx", "nginx", "#009639"), ("GitHub Actions", "githubactions", "#2088FF"),
        ("Google Cloud", "googlecloud", "#4285F4"), ("GLPI · ITSM", "@GLPI", "#fb923c"), ("Git", "git", "#F05032")]),
    ("Security & privacy", PINK, [
        ("LGPD", "@lgpd", "#009C3B"), ("GDPR", "@gdpr", "#003399"), ("DPO", "@dpo", "#8b5cf6"),
        ("OWASP Top 10", "owasp", "#ffffff"), ("MITRE ATT&CK", "@ATT&CK", "#f43f5e"), ("Zero-trust DLP", "@lock", "#ef4444"),
        ("Least privilege", "@key", "#f59e0b"), ("DFIR", "@dfir", "#67e8f9")]),
]


def stack(icons: dict, t: dict) -> str:
    TW, TH, GAP = 126, 118, 10
    X0, LBL = 330, 60
    ROW = 150
    TOP = 140
    W = 1600
    H = TOP + ROW * len(STACK) + 20
    rows = []
    n = 0
    for r, (_, accent, items) in enumerate(STACK):
        cat = t["cats"][r]
        y = TOP + r * ROW
        rows.append(f"""
  <g class="in" style="animation-delay:{r*0.12:.2f}s">
    <rect x="40" y="{y-8}" width="{W-80}" height="{ROW-12}" rx="22" fill="#0b100d" fill-opacity=".7" stroke="#1d2b22"/>
    <rect x="40" y="{y+20}" width="4" height="{ROW-68}" rx="2" fill="{accent}"/>
    <text class="mono" x="{LBL+8}" y="{y+40}" font-size="15" fill="{accent}" letter-spacing="2">{r+1:02d}</text>
    <text class="sans" x="{LBL+8}" y="{y+74}" font-size="21" font-weight="800" fill="#e6f3ea">{cat}</text>
    <circle class="pulse" cx="{LBL+14}" cy="{y+101}" r="5" fill="{accent}" style="animation-delay:{r*0.3:.1f}s"/>
    <text class="sans" x="{LBL+28}" y="{y+107}" font-size="16" fill="{MUTED}">{len(items)} {t['tools']}</text>
    <clipPath id="rc{r}"><rect x="{X0}" y="{y}" width="{len(items)*(TW+GAP)-GAP}" height="{TH}" rx="18"/></clipPath>
    <g clip-path="url(#rc{r})"><rect class="sweep" x="{X0}" y="{y}" width="140" height="{TH}" fill="url(#sw)" style="animation-delay:{r*0.9:.1f}s"/></g>
  </g>""")
        for c, (label, key, color) in enumerate(items):
            label = t["labels"].get(label, label)
            x = X0 + c * (TW + GAP)
            if key.startswith("@"):
                glyph = _custom(key[1:], color)
            else:
                glyph = f'<path d="{icons[key]}" fill="{color}"/>'
            fs = min(15, (TW - 14) / (len(label) * 0.61))
            rows.append(f"""
  <g class="in" style="animation-delay:{0.15+n*0.035:.2f}s">
    <rect x="{x}" y="{y}" width="{TW}" height="{TH}" rx="18" fill="#0e1511" stroke="#2c4234"/>
    <rect class="hl" x="{x}" y="{y}" width="{TW}" height="{TH}" rx="18" fill="{color}" fill-opacity=".1" stroke="{color}" stroke-width="2"
          style="animation-delay:{c*0.32+r*0.5:.2f}s"/>
    <g class="bob" style="animation-delay:{(c*0.4+r*0.7)%3:.2f}s">
      <g transform="translate({x+TW/2-21} {y+20}) scale({42/24:.4f})">{glyph}</g>
    </g>
    <text class="sans" x="{x+TW/2}" y="{y+TH-18}" font-size="{fs}" font-weight="600" fill="#d8e6dc" text-anchor="middle">{esc(label)}</text>
  </g>""")
            n += 1

    defs = f"""
    <linearGradient id="sw" x1="0" x2="1">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="top" cx=".5" cy="0" r=".6"><stop offset="0" stop-color="#22c55e" stop-opacity=".25"/><stop offset="1" stop-color="#22c55e" stop-opacity="0"/></radialGradient>"""
    style = """
      .in { opacity:0; animation: in .7s cubic-bezier(.2,.8,.2,1) forwards; }
      @keyframes in { from { opacity:0; transform: translateY(14px); } to { opacity:1; transform:none; } }
      .hl { opacity:0; animation: hl 6s ease-in-out infinite; }
      @keyframes hl { 0%,100% { opacity:0; } 8%,16% { opacity:1; } 30% { opacity:0; } }
      .bob { animation: bob 3s ease-in-out infinite; }
      @keyframes bob { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
      .sweep { animation: sweep 5s ease-in-out infinite; }
      @keyframes sweep { 0% { transform: translateX(-160px); opacity:0; } 10% { opacity:1; } 70% { transform: translateX(1250px); opacity:1; } 71%,100% { opacity:0; } }"""
    total = sum(len(i) for _, _, i in STACK)
    body = f"""{frame(W, H, 13, "gabriel@gavicode:~$ stack --all")}
  <rect width="{W}" height="{H}" rx="28" fill="url(#top)"/>
  <text class="sans" x="60" y="102" font-size="30" font-weight="800" fill="#e6f3ea"><tspan fill="{GREEN}">#</tspan> {t['stack_h']}</text>
  <g>
    <rect x="{W-260}" y="66" width="200" height="42" rx="21" fill="{INDIGO}" fill-opacity=".12" stroke="{INDIGO}" stroke-opacity=".6"/>
    <circle class="pulse" cx="{W-236}" cy="87" r="6" fill="{GREEN}"/>
    <text class="sans" x="{W-218}" y="93" font-size="17" font-weight="700" fill="#dcfce7">{total} {t['techs']}</text>
  </g>
  {''.join(rows)}"""
    return svg(W, H, "Stack: " + ", ".join(l for _, _, it in STACK for l, _, _ in it), defs, style, body)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--avatar", required=True)
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    out = Path(a.out)
    av = base64.b64encode(Path(a.avatar).read_bytes()).decode()
    icons = json.loads((Path(__file__).parent / "social_icons.json").read_text(encoding="utf-8"))
    (out / "social").mkdir(exist_ok=True)
    for i, (name, bg, fg, glow) in enumerate(SOCIALS):
        (out / "social" / f"{name}.svg").write_text(social_icon(icons[name], bg, fg, glow, i * 0.25), encoding="utf-8")
    stack_icons = json.loads((Path(__file__).parent / "stack_icons.json").read_text(encoding="utf-8"))
    for lang, t in TXT.items():  # uma pasta por língua: assets/en, assets/pt
        d = out / lang
        (d / "projects").mkdir(parents=True, exist_ok=True)
        (d / "hero.svg").write_text(hero(av, t), encoding="utf-8")
        (d / "focus.svg").write_text(focus(t), encoding="utf-8")
        (d / "infra.svg").write_text(infra(t), encoding="utf-8")
        (d / "follow.svg").write_text(follow_banner(t), encoding="utf-8")
        (d / "portfolio.svg").write_text(portfolio_button(t), encoding="utf-8")
        (d / "stack.svg").write_text(stack(stack_icons, t), encoding="utf-8")
        for slug, mono, accent, live, by_lang in PROJECTS:
            lines, tags, pill = by_lang[lang]
            (d / "projects" / f"{slug}.svg").write_text(card(mono, slug, lines, tags, pill, accent, live), encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
