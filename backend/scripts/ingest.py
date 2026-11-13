"""Fetch each source page, strip it to text, split into chunks -> data/chunks.jsonl.
Run from backend/:  python scripts/ingest.py"""
import json
import pathlib
import re

import requests
import yaml
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = ROOT / "data" / "sources.yaml"
OUT = ROOT / "data" / "chunks.jsonl"
CHUNK_WORDS, OVERLAP = 180, 40


def page_text(url: str) -> str:
    html = requests.get(url, timeout=30, headers={"User-Agent": "TrueFare-ingest/0.1"}).text
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()
    main = soup.find("main") or soup.body or soup
    return re.sub(r"\s+", " ", main.get_text(" ")).strip()


def chunk(words: list[str]):
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, max(1, len(words) - OVERLAP), step):
        yield " ".join(words[i : i + CHUNK_WORDS])


def main():
    sources = yaml.safe_load(SOURCES.read_text())
    n = 0
    with OUT.open("w", encoding="utf-8") as out:
        for s in sources:
            try:
                words = page_text(s["url"]).split()
            except Exception as e:  # keep going if one page fails
                print(f"SKIP {s['url']}: {e}")
                continue
            for j, text in enumerate(chunk(words)):
                out.write(json.dumps({"id": f"{s['title']}#{j}", "title": s["title"], "url": s["url"], "text": text}) + "\n")
                n += 1
            print(f"ok  {s['title']}: {len(words)} words")
    print(f"wrote {n} chunks -> {OUT}")


if __name__ == "__main__":
    main()
