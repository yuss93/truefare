"""
run_eval.py – Automated evaluation runner for TrueFare /api/ask endpoint.

Usage:
    python backend/eval/run_eval.py

Paths are resolved relative to this file, so the script works regardless of
the terminal's working directory.
"""

import csv
import sys
import time
from pathlib import Path

import requests
import yaml

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = SCRIPT_DIR / "questions.yaml"
RESULTS_FILE = SCRIPT_DIR / "results.csv"

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
API_URL = "http://localhost:8000/api/ask"
REQUEST_TIMEOUT = 180          # seconds
INTER_REQUEST_DELAY = 3        # seconds between requests
REMOVED_PHRASE = "some details were removed"

# ---------------------------------------------------------------------------
# CSV columns
# ---------------------------------------------------------------------------
CSV_COLUMNS = [
    "question_index",
    "question",
    "lang",
    "http_status",
    "response_time_s",
    "model",
    "facts_pass",
    "missing_keywords",
    "source_pass",
    "expected_source",
    "returned_sources",
    "removed",
    "removed_phrase_in_answer",
    "answer",
    "error",
    "manual_pass",      # filled by human reviewer
    "review_notes",     # filled by human reviewer
]


def load_questions(path: Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, list):
        raise ValueError(f"Expected a YAML list in {path}")
    return data


def call_api(question: str, lang: str) -> tuple[dict | None, float, int | None, str | None]:
    """
    POST to /api/ask.

    Returns (parsed_json_or_None, elapsed_seconds, http_status_or_None, error_message_or_None).
    """
    payload = {"question": question, "lang": lang}
    start = time.monotonic()
    try:
        resp = requests.post(API_URL, json=payload, timeout=REQUEST_TIMEOUT)
        elapsed = time.monotonic() - start
        status = resp.status_code
        try:
            body = resp.json()
        except Exception:
            return None, elapsed, status, f"Invalid JSON response (status {status})"
        return body, elapsed, status, None
    except requests.exceptions.Timeout:
        elapsed = time.monotonic() - start
        return None, elapsed, None, f"Request timed out after {elapsed:.1f}s"
    except requests.exceptions.RequestException as exc:
        elapsed = time.monotonic() - start
        return None, elapsed, None, f"HTTP error: {exc}"


def check_facts(answer: str, facts: list[str]) -> tuple[bool, list[str]]:
    """Return (all_present, missing_keywords) using case-insensitive substring match."""
    answer_lower = answer.lower()
    missing = [kw for kw in facts if kw.lower() not in answer_lower]
    return (len(missing) == 0), missing


def check_source(expected: str, sources: list) -> bool:
    """Return True when expected URL appears in the returned sources list."""
    return any(expected in str(s) for s in sources)


def run_eval(questions: list[dict]) -> list[dict]:
    rows = []
    total = len(questions)

    for idx, q in enumerate(questions, start=1):
        question_text = q.get("question", "")
        lang = q.get("lang", "en")
        facts = q.get("facts") or []
        expected_source = q.get("source", "")

        print(f"[{idx}/{total}] {question_text[:72]}{'…' if len(question_text) > 72 else ''}")

        body, elapsed, status, error = call_api(question_text, lang)

        row: dict = {
            "question_index": idx,
            "question": question_text,
            "lang": lang,
            "http_status": status if status is not None else "",
            "response_time_s": f"{elapsed:.2f}",
            "model": "",
            "facts_pass": "",
            "missing_keywords": "",
            "source_pass": "",
            "expected_source": expected_source,
            "returned_sources": "",
            "removed": "",
            "removed_phrase_in_answer": "",
            "answer": "",
            "error": error or "",
            "manual_pass": "",
            "review_notes": "",
        }

        if error or body is None:
            # Count as failed request; leave pass fields empty.
            print(f"  ERROR: {error}")
        else:
            answer = body.get("answer", "")
            sources = body.get("sources") or []
            model = body.get("model", "")
            removed = body.get("removed", "")

            facts_pass, missing = check_facts(answer, facts)
            source_pass = check_source(expected_source, sources)
            removed_phrase = REMOVED_PHRASE in answer.lower()

            row["model"] = model
            row["facts_pass"] = "PASS" if facts_pass else "FAIL"
            row["missing_keywords"] = "; ".join(missing)
            row["source_pass"] = "PASS" if source_pass else "FAIL"
            row["returned_sources"] = " | ".join(str(s) for s in sources)
            row["removed"] = str(removed)
            row["removed_phrase_in_answer"] = "YES" if removed_phrase else "NO"
            row["answer"] = answer

            status_icon = "✓" if facts_pass and source_pass else "✗"
            print(
                f"  {status_icon} facts={'PASS' if facts_pass else 'FAIL'}"
                f"  source={'PASS' if source_pass else 'FAIL'}"
                f"  model={model}  {elapsed:.1f}s"
                + (f"  missing=[{', '.join(missing)}]" if missing else "")
                + ("  [removed]" if removed_phrase else "")
            )

        rows.append(row)

        if idx < total:
            time.sleep(INTER_REQUEST_DELAY)

    return rows


def save_csv(rows: list[dict], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nResults saved → {path}")


def print_summary(rows: list[dict]) -> None:
    total = len(rows)
    successful = sum(1 for r in rows if r["error"] == "")
    facts_pass = sum(1 for r in rows if r["facts_pass"] == "PASS")
    source_pass = sum(1 for r in rows if r["source_pass"] == "PASS")
    combined_pass = sum(
        1 for r in rows if r["facts_pass"] == "PASS" and r["source_pass"] == "PASS"
    )
    removed_count = sum(1 for r in rows if r["removed_phrase_in_answer"] == "YES")

    model_counts: dict[str, int] = {}
    for r in rows:
        m = r["model"]
        if m:
            model_counts[m] = model_counts.get(m, 0) + 1

    sep = "─" * 50
    print(f"\n{sep}")
    print("AUTOMATED CHECK SUMMARY")
    print("(These are automated keyword/source checks, not verified answer accuracy.)")
    print(sep)
    print(f"  Successful requests     : {successful} / {total}")
    print(f"  Keyword pass rate       : {facts_pass} / {total} ({facts_pass/total*100:.1f}%)")
    print(f"  Expected-source match   : {source_pass} / {total} ({source_pass/total*100:.1f}%)")
    print(f"  Combined pass rate      : {combined_pass} / {total} ({combined_pass/total*100:.1f}%)")
    print(f"  Answers with removed    : {removed_count}")
    if model_counts:
        print("  Answers by model:")
        for model, count in sorted(model_counts.items(), key=lambda x: -x[1]):
            print(f"    {model}: {count}")
    print(sep)


def main() -> None:
    print(f"Loading questions from {QUESTIONS_FILE}")
    questions = load_questions(QUESTIONS_FILE)
    print(f"Loaded {len(questions)} question(s)\n")

    rows = run_eval(questions)
    save_csv(rows, RESULTS_FILE)
    print_summary(rows)


if __name__ == "__main__":
    main()
