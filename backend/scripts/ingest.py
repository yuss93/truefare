"""Fetch each source page, strip it to text, split into chunks -> data/chunks.jsonl.
Run from backend/:  python scripts/ingest.py"""
import json
import pathlib
import re
import sys

import requests
import yaml
from bs4 import BeautifulSoup

# Allow `from app.config import …` when run as a script from backend/.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config  # noqa: E402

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


def _fmt_cents(rate: float) -> str:
    """Convert a dollar-per-mile/minute rate to a whole-or-decimal cents string, e.g. 0.725 -> '72.5'."""
    return f"{round(rate * 100, 4):g}"


def _fmt_dollars(rate: float) -> str:
    """Format a rate as a compact dollar string, e.g. 0.725 -> '$0.725'."""
    return f"${rate:g}"


def rate_fact_chunks() -> list[dict]:
    """Return synthetic chunks derived from config's authoritative rate constants.

    Each chunk carries the number in both cents and dollar format so the
    grounding check can match either representation.
    """
    chunks = []

    # --- IRS Standard Mileage Rates ---
    # Group periods by calendar year; build one chunk per year.
    from collections import defaultdict
    by_year: dict[int, list] = defaultdict(list)
    for start_date, rate in config.IRS_MILEAGE_RATES:
        by_year[start_date.year].append((start_date, rate))

    for year, periods in sorted(by_year.items()):
        parts = []
        for start_date, rate in periods:
            cents = _fmt_cents(rate)
            dollars = _fmt_dollars(rate)
            month_day = f"{start_date.strftime('%B')} {start_date.day}"
            parts.append(
                f"{cents} cents per mile ({dollars}) for miles driven from {month_day}, {year}"
            )
        rate_sentence = (
            f"The IRS business standard mileage rate for {year} is {', and '.join(parts)}. "
            f"Parking fees and tolls for business are deductible in addition to the standard mileage rate."
        )
        chunks.append({
            "id": f"rate#mileage#{year}",
            "title": "IRS Standard Mileage Rates",
            "url": config.IRS_MILEAGE_SOURCE,
            "text": rate_sentence,
        })

    # --- NYC TLC Driver Pay Rates ---
    mile_cents = _fmt_cents(config.TLC_RATE_PER_MILE)
    mile_dollars = _fmt_dollars(config.TLC_RATE_PER_MILE)
    min_cents = _fmt_cents(config.TLC_RATE_PER_MINUTE)
    min_dollars = _fmt_dollars(config.TLC_RATE_PER_MINUTE)
    chunks.append({
        "id": "rate#tlc",
        "title": "NYC TLC Driver Pay Rates",
        "url": config.TLC_SOURCE,
        "text": (
            f"The NYC TLC minimum pay rate for high-volume FHV (rideshare) drivers is "
            f"{mile_cents} cents per mile ({mile_dollars} per mile) and "
            f"{min_cents} cents per minute ({min_dollars} per minute). "
            f"These are the minimum rates drivers must be paid per trip."
        ),
    })

    # --- IRS Self-Employment Tax ---
    se_pct = f"{round(config.SE_TAX_RATE * 100, 4):g}%"
    taxable_pct = f"{round(config.SE_TAXABLE_PORTION * 100, 4):g}%"
    chunks.append({
        "id": "rate#se_tax",
        "title": "IRS Self-Employment Tax",
        "url": config.SE_TAX_SOURCE,
        "text": (
            f"Self-employment (SE) tax is {se_pct} of net self-employment earnings. "
            f"You multiply your net earnings by {taxable_pct} to account for the deductible half "
            f"of SE tax, then apply the {se_pct} rate. "
            f"SE tax covers Social Security (12.4%) and Medicare (2.9%)."
        ),
    })

    return chunks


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
        # --- Rate-fact chunks from config (no network required) ---
        rate_facts = rate_fact_chunks()
        for rc in rate_facts:
            out.write(json.dumps(rc) + "\n")
            n += 1
        print(f"wrote {len(rate_facts)} rate-fact chunks from config")
    print(f"wrote {n} chunks -> {OUT}")


if __name__ == "__main__":
    main()
