import csv
import io
import math
import re
from typing import Literal, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError

from . import config
from .calculator import Source, WeekInput, WeekResult, compute_week
from .llm import get_llm
from .prompts import GROUNDING_NOTICE, LANGUAGES, NO_SOURCE_ANSWERS, SYSTEM_PROMPT, TRANSLATE_PROMPT, build_user_message
from .rag import Retriever

app = FastAPI(title="TrueFare API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

retriever = Retriever.from_jsonl(config.CHUNKS_PATH)

# Rate-fact chunks (id starts with "rate#") cached at startup for query-boost injection.
_rate_chunks: list = [c for c in retriever.chunks if c.id.startswith("rate#")]

# Trigger keywords: if the English query contains any of these, inject rate-fact chunks.
_RATE_BOOST_RE = re.compile(
    r'\b(?:deduct(?:ions?|ible)?|write\s+off|expenses?|mileage|miles?\b|car|vehicle|taxes?)\b',
    re.IGNORECASE,
)

_llm = None


def llm():
    global _llm
    if _llm is None:
        _llm = get_llm()
    return _llm


class AskInput(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    lang: Literal["en", "es", "bn"] = "en"
    week: Optional[WeekResult] = None


class AskResult(BaseModel):
    answer: str
    sources: list[Source]
    model: Optional[str] = None  # which model answered (Granite or fallback)
    removed: Optional[int] = None  # lines dropped by grounding check (None = none dropped)


@app.get("/api/health")
def health():
    return {"ok": True, "chunks": len(retriever.chunks), "mock_llm": config.USE_MOCK_LLM}


@app.post("/api/week", response_model=WeekResult)
def week(w: WeekInput):
    return compute_week(w)


# ---------------------------------------------------------------------------
# Required CSV columns for /api/week/csv
# ---------------------------------------------------------------------------
_CSV_REQUIRED = {"date", "earnings", "tips", "miles", "minutes"}
_CSV_NUMERIC = {"earnings", "tips", "miles", "minutes"}


def _parse_csv_totals(raw_bytes: bytes) -> dict[str, float]:
    """Parse a CSV upload and return summed trip totals as a plain dict.

    Keys: earnings, tips, miles, minutes.
    Raises HTTPException(422) for any client-detectable problem.
    """
    try:
        text = raw_bytes.decode("utf-8-sig")  # strip UTF-8 BOM if present
    except UnicodeDecodeError as exc:
        raise HTTPException(422, f"CSV is not valid UTF-8: {exc}")

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise HTTPException(422, "CSV file is empty.")

    cols = {c.strip().lower() for c in reader.fieldnames}
    missing = _CSV_REQUIRED - cols
    if missing:
        raise HTTPException(422, f"CSV is missing required column(s): {', '.join(sorted(missing))}.")

    totals: dict[str, float] = {c: 0.0 for c in _CSV_NUMERIC}
    rows_seen = 0

    for lineno, row in enumerate(reader, start=2):
        # Normalise column names (strip whitespace)
        row = {k.strip().lower(): v.strip() for k, v in row.items()}
        for col in _CSV_NUMERIC:
            raw_val = row.get(col, "")
            if raw_val == "":
                raise HTTPException(422, f"Row {lineno}: column '{col}' is empty.")
            try:
                val = float(raw_val)
            except ValueError:
                raise HTTPException(422, f"Row {lineno}: column '{col}' value {raw_val!r} is not a number.")
            if not math.isfinite(val):
                raise HTTPException(422, f"Row {lineno}: column '{col}' must be a finite number.")
            if val < 0:
                raise HTTPException(422, f"Row {lineno}: column '{col}' must not be negative.")
            totals[col] += val
        rows_seen += 1

    if rows_seen == 0:
        raise HTTPException(422, "CSV contains no data rows.")

    return totals


def _validate_form_numbers(hours_online: float, gas_cost: float, other_expenses: float) -> None:
    """Validate CSV-upload form fields against WeekInput's constraints.

    Raises HTTPException(422) for any invalid value so the caller never
    receives an unhandled Pydantic ValidationError.
    """
    if not math.isfinite(hours_online):
        raise HTTPException(422, "hours_online must be a finite number.")
    if hours_online <= 0:
        raise HTTPException(422, "hours_online must be greater than zero.")
    for name, val in (("gas_cost", gas_cost), ("other_expenses", other_expenses)):
        if not math.isfinite(val):
            raise HTTPException(422, f"{name} must be a finite number.")
        if val < 0:
            raise HTTPException(422, f"{name} must not be negative.")


@app.post("/api/week/csv", response_model=WeekResult)
async def week_csv(
    file: UploadFile = File(...),
    hours_online: float = Form(...),
    gas_cost: float = Form(default=0),
    other_expenses: float = Form(default=0),
):
    _validate_form_numbers(hours_online, gas_cost, other_expenses)
    raw = await file.read()
    totals = _parse_csv_totals(raw)
    try:
        week_input = WeekInput(
            gross_earnings=totals["earnings"],
            tips=totals["tips"],
            hours_online=hours_online,
            total_miles=totals["miles"],
            passenger_miles=totals["miles"],
            passenger_minutes=totals["minutes"],
            gas_cost=gas_cost,
            other_expenses=other_expenses,
        )
    except ValidationError as exc:
        # Surface the first Pydantic constraint failure as a client error.
        first = exc.errors()[0]
        field = ".".join(str(loc) for loc in first["loc"])
        raise HTTPException(422, f"Invalid value for {field}: {first['msg']}") from exc
    return compute_week(week_input)


def _dedup_sources(hits: list) -> list[Source]:
    seen: set[str] = set()
    out: list[Source] = []
    for c, _ in hits:
        if c.url not in seen:
            seen.add(c.url)
            out.append(Source(label=c.title, url=c.url))
    return out


def sanitize_answer(answer: str, num_sources: int) -> str:
    """Remove hallucinated URLs and out-of-range citation markers from the model answer."""
    # Strip bare http/https URLs (with or without surrounding punctuation).
    answer = re.sub(r'https?://\S+', '', answer)
    # Remove citation markers [n] where n > num_sources or n < 1.
    def _drop_bad_cite(m: re.Match) -> str:
        return m.group(0) if 1 <= int(m.group(1)) <= num_sources else ''
    answer = re.sub(r'\[(\d+)\]', _drop_bad_cite, answer)
    # Collapse any double-spaces left by removals.
    answer = re.sub(r'  +', ' ', answer).strip()
    return answer


# Numeric fact patterns: dollar amounts, percentages, "N cents", plain decimals, 4-digit years.
_NUMERIC_RE = re.compile(
    r'\$[\d,]+(?:\.\d+)?'       # $1,234.56
    r'|\d+(?:\.\d+)?%'          # 15.3%
    r'|\d+(?:\.\d+)?\s+cents'   # 65.5 cents
    r'|\b\d+\.\d+\b'            # 0.67 / 65.5
    r'|\b\d{4}\b'               # 2023
)

# Sub-pattern to extract the numeric part from a "N cents" token.
_CENTS_RE = re.compile(r'^(\d+(?:\.\d+)?)\s+cents$')

# Bullet / numbered-list prefix: "- ", "* ", "• ", "1. ", "2) ", etc.
_LIST_PREFIX_RE = re.compile(r'^(\s*(?:[-*•]|\d+[.):])\s+)')


def _parse_numeric(token: str) -> float | None:
    """Parse a token matched by _NUMERIC_RE into a float for fuzzy comparison.

    Conversion rules:
      "$1,234.56"      →  1234.56
      "15.3%"          →  15.3
      "76 cents"       →  0.76   (÷ 100)
      "0.725" / "2023" →  as-is float
    Returns None if the token cannot be parsed (should not normally happen).
    """
    t = token.strip()
    if t.startswith("$"):
        try:
            return float(t[1:].replace(",", ""))
        except ValueError:
            return None
    if t.endswith("%"):
        try:
            return float(t[:-1])
        except ValueError:
            return None
    m = _CENTS_RE.match(t)
    if m:
        try:
            return float(m.group(1)) / 100.0
        except ValueError:
            return None
    try:
        return float(t.replace(",", ""))
    except ValueError:
        return None


def _ground_floats(text: str) -> list[float]:
    """Return all parseable numeric values found in *text*."""
    result = []
    for tok in _NUMERIC_RE.findall(text):
        v = _parse_numeric(tok)
        if v is not None:
            result.append(v)
    return result


def ground_answer(
    answer: str,
    hits: list,
    week_summary: str | None,
    lang: str,
) -> tuple[str, int]:
    """Drop any line whose numeric facts aren't all present in the source ground text.

    Comparison is value-based with tolerance 0.005, so "$380.00" matches "380.0"
    in a JSON week summary and "76 cents" matches "$0.76" in a source chunk.
    The line is the atomic unit — never split into sub-sentences.
    Returns (cleaned_answer, num_lines_dropped).
    """
    # Build the ground text: all raw chunk texts + the week summary JSON.
    ground_parts = [chunk.text for chunk, _ in hits]
    if week_summary:
        ground_parts.append(week_summary)
    ground_text = " ".join(ground_parts)
    ground_values = _ground_floats(ground_text)

    def _fact_verified(token: str) -> bool:
        val = _parse_numeric(token)
        if val is None:
            # Fallback: verbatim substring check.
            return token.strip() in ground_text
        return any(abs(val - gv) < 0.005 for gv in ground_values)

    kept: list[str] = []
    dropped = 0
    for line in answer.split("\n"):
        stripped = line.strip()
        if not stripped:
            # Preserve blank lines between sections.
            kept.append(line)
            continue
        facts = _NUMERIC_RE.findall(stripped)
        if not facts:
            # No numeric claims on this line — always keep.
            kept.append(line)
            continue
        if all(_fact_verified(f) for f in facts):
            kept.append(line)
        else:
            dropped += 1
            # If this was a list item, leave nothing (not even the prefix).

    # Strip any trailing blank lines introduced by the drops.
    while kept and not kept[-1].strip():
        kept.pop()

    cleaned = "\n".join(kept)
    if dropped:
        notice = GROUNDING_NOTICE[lang]
        cleaned = (cleaned + "\n" + notice).strip()
    return cleaned, dropped


def _inject_rate_chunks(hits: list, query: str) -> list:
    """Prepend rate-fact chunks to *hits* when the query touches finance/mileage topics.

    Rate-fact chunks (mileage first, then others) are inserted at the front,
    deduplicating by chunk id so a chunk already in hits isn't added twice.
    """
    if not _rate_chunks or not _RATE_BOOST_RE.search(query):
        return hits
    existing_ids = {c.id for c, _ in hits}
    # mileage chunks first, then remaining rate chunks
    mileage = [c for c in _rate_chunks if "mileage" in c.id]
    others  = [c for c in _rate_chunks if "mileage" not in c.id]
    injected = []
    for c in mileage + others:
        if c.id not in existing_ids:
            injected.append((c, 1.0))   # score 1.0 → sorted before TF-IDF hits
            existing_ids.add(c.id)
    return injected + hits


@app.post("/api/ask", response_model=AskResult)
def ask(body: AskInput):
    try:
        query = body.question
        if body.lang != "en":  # docs are English; translate the query for retrieval
            query = llm().chat([
                {"role": "system", "content": TRANSLATE_PROMPT},
                {"role": "user", "content": f"TRANSLATE: {body.question}"},
            ])
        hits = retriever.search(query)
        hits = _inject_rate_chunks(hits, query)
        deduped_sources = _dedup_sources(hits)

        # Short-circuit: no sources → fixed answer, no LLM call.
        if not deduped_sources:
            return AskResult(
                answer=NO_SOURCE_ANSWERS[body.lang],
                sources=[],
                model=None,
            )

        week_summary = body.week.model_dump_json(exclude={"sources"}) if body.week else None
        answer = llm().chat([
            {"role": "system", "content": SYSTEM_PROMPT.format(language=LANGUAGES[body.lang])},
            {"role": "user", "content": build_user_message(body.question, hits, week_summary)},
        ])
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    answer = sanitize_answer(answer, len(deduped_sources))
    answer, removed = ground_answer(answer, hits, week_summary, body.lang)
    return AskResult(
        answer=answer,
        sources=deduped_sources,
        model=getattr(llm(), "last_model", None),
        removed=removed if removed else None,
    )
