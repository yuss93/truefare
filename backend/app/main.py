from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import config
from .calculator import Source, WeekInput, WeekResult, compute_week
from .llm import get_llm
from .prompts import LANGUAGES, SYSTEM_PROMPT, TRANSLATE_PROMPT, build_user_message
from .rag import Retriever

app = FastAPI(title="TrueFare API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

retriever = Retriever.from_jsonl(config.CHUNKS_PATH)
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


@app.get("/api/health")
def health():
    return {"ok": True, "chunks": len(retriever.chunks), "mock_llm": config.USE_MOCK_LLM}


@app.post("/api/week", response_model=WeekResult)
def week(w: WeekInput):
    return compute_week(w)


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
        week_summary = body.week.model_dump_json(exclude={"sources"}) if body.week else None
        answer = llm().chat([
            {"role": "system", "content": SYSTEM_PROMPT.format(language=LANGUAGES[body.lang])},
            {"role": "user", "content": build_user_message(body.question, hits, week_summary)},
        ])
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    seen_urls: set[str] = set()
    deduped_sources: list[Source] = []
    for c, _ in hits:
        if c.url not in seen_urls:
            seen_urls.add(c.url)
            deduped_sources.append(Source(label=c.title, url=c.url))
    return AskResult(answer=answer, sources=deduped_sources, model=getattr(llm(), "last_model", None))
