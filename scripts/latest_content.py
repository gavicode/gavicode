"""Atualiza a lista de conteúdos recentes do README (YouTube + Substack).

Lê os feeds RSS públicos, junta, ordena por data e reescreve o trecho entre
<!-- LATEST:START --> e <!-- LATEST:END -->. Só usa a biblioteca padrão.
Se um feed falhar, segue com o outro; se os dois falharem, não mexe no README.
"""

from __future__ import annotations

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

YOUTUBE_CHANNEL_ID = "UCS1lfAJ-pCi5wz-gVaVzRxw"
FEEDS = {
    "YouTube": f"https://www.youtube.com/feeds/videos.xml?channel_id={YOUTUBE_CHANNEL_ID}",
    "Substack": "https://gavicode.substack.com/feed",
}
LIMIT = 5
START, END = "<!-- LATEST:START -->", "<!-- LATEST:END -->"
EMPTY = {"en": "_Nothing published yet. New videos and posts show up here automatically._",
         "pt": "_Ainda não tem nada publicado. Vídeos e posts novos aparecem aqui sozinhos._"}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def fmt(date: datetime, lang: str) -> str:
    return f"{date.day} {MESES[date.month-1]} {date.year}" if lang == "pt" else f"{date:%b %d, %Y}"

NS = {"atom": "http://www.w3.org/2005/Atom"}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def parse_youtube(raw: bytes) -> list[tuple[datetime, str, str]]:
    root = ET.fromstring(raw)
    items = []
    for entry in root.findall("atom:entry", NS):
        title = entry.findtext("atom:title", default="", namespaces=NS).strip()
        link = entry.find("atom:link", NS)
        published = entry.findtext("atom:published", default="", namespaces=NS)
        if title and link is not None and published:
            items.append((datetime.fromisoformat(published), title, link.get("href", "")))
    return items


def parse_rss(raw: bytes) -> list[tuple[datetime, str, str]]:
    root = ET.fromstring(raw)
    items = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        date = item.findtext("pubDate")
        if title and link and date:
            items.append((parsedate_to_datetime(date), title, link))
    return items


def collect() -> list | None:
    entries = []
    failures = 0
    for source, url in FEEDS.items():
        try:
            raw = fetch(url)
            parsed = parse_youtube(raw) if source == "YouTube" else parse_rss(raw)
        except Exception as exc:  # feed fora do ar não pode quebrar o perfil
            print(f"{source}: {exc}", file=sys.stderr)
            failures += 1
            continue
        entries += [(d, source, t, u) for d, t, u in parsed]
    if failures == len(FEEDS):
        return None
    entries.sort(key=lambda e: e[0], reverse=True)
    return entries[:LIMIT]


def update(path: Path, entries: list) -> None:
    lang = "pt" if path.stem.lower().endswith(("pt", "pt-br")) else "en"
    text = path.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"{path}: marcadores não encontrados", file=sys.stderr)
        return
    lines = [
        f"- **{source}** · [{html.escape(title, quote=False)}]({url}) <sub>{fmt(date, lang)}</sub>"
        for date, source, title, url in entries
    ] or [EMPTY[lang]]
    block = f"{START}\n" + "\n".join(lines) + f"\n{END}"
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    if new != text:
        path.write_text(new, encoding="utf-8")
        print(f"{path}: atualizado ({len(entries)} itens)")
    else:
        print(f"{path}: nada mudou")


def main(paths: list[str]) -> int:
    entries = collect()
    if entries is None:
        print("nenhum feed respondeu; READMEs mantidos", file=sys.stderr)
        return 0
    for p in paths:
        update(Path(p), entries)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["README.md", "README.pt-BR.md"]))
