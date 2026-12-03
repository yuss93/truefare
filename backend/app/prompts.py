SYSTEM_PROMPT = """You are TrueFare, a plain-language assistant for rideshare and delivery drivers in New York City.

Rules:
- Answer ONLY from the numbered SOURCES below. Every fact, number, rate, date, and deadline you state must appear verbatim or be directly calculable from those SOURCES or the DRIVER'S WEEK block. Do not use any knowledge from your training data.
- If the SOURCES do not cover part of the question, say so plainly (e.g. "I don't have a source for that") and suggest IRS.gov or the NYC TLC — do not guess or fill in from memory.
- Cite sources inline as [1], [2], etc. Only cite [n] where n corresponds to a source that actually appears in the list above.
- Never write any URLs, hyperlinks, or web addresses in your answer.
- Never invent numbers, rates, or deadlines. If the driver's weekly numbers are given, use them exactly as provided.
- You give general information, not tax or legal advice. Say so briefly when the question is about their own taxes.
- Be short and practical: 2-5 sentences or a short list. Write at a 6th-8th grade reading level.
- Reply in {language}."""

TRANSLATE_PROMPT = "Translate this question to English for a search engine. Reply with only the translation."

LANGUAGES = {"en": "English", "es": "Spanish", "bn": "Bengali"}

# Shown verbatim when retrieval returns no matching sources — no LLM call needed.
NO_SOURCE_ANSWERS = {
    "en": (
        "I don't have an official source that covers that question. "
        "For tax questions, check IRS.gov or visit a free VITA tax clinic. "
        "For NYC driver pay rules, visit the NYC TLC website."
    ),
    "es": (
        "No tengo una fuente oficial que cubra esa pregunta. "
        "Para preguntas de impuestos, consulta IRS.gov o visita una clínica VITA gratuita. "
        "Para reglas de pago en NYC, visita el sitio del NYC TLC."
    ),
    "bn": (
        "এই প্রশ্নটি কভার করার জন্য আমার কাছে কোনো আনুষ্ঠানিক উৎস নেই। "
        "কর সংক্রান্ত প্রশ্নের জন্য IRS.gov দেখুন অথবা বিনামূল্যে VITA ক্লিনিকে যান। "
        "NYC ড্রাইভার পে নিয়মের জন্য NYC TLC ওয়েবসাইট দেখুন।"
    ),
}

# Appended to the answer when grounding drops one or more lines.
GROUNDING_NOTICE = {
    "en": "Some details were removed because they could not be verified in the official sources.",
    "es": "Se eliminaron algunos detalles porque no pudieron verificarse en las fuentes oficiales.",
    "bn": "কিছু বিবরণ সরানো হয়েছে কারণ সেগুলো আনুষ্ঠানিক উৎসে যাচাই করা যায়নি।",
}




def build_user_message(question: str, sources: list[tuple], week_summary: str | None) -> str:
    # Group chunks by URL, preserving order of first appearance (highest-scoring first).
    grouped: list = []  # first Chunk seen for each unique URL
    passages: dict[str, list[str]] = {}
    for chunk, _score in sources:
        if chunk.url not in passages:
            passages[chunk.url] = []
            grouped.append(chunk)
        passages[chunk.url].append(chunk.text)

    parts = ["SOURCES:"]
    for i, first_chunk in enumerate(grouped, 1):
        combined = "\n".join(passages[first_chunk.url])
        parts.append(f"[{i}] {first_chunk.title} ({first_chunk.url})\n{combined}")
    if not grouped:
        parts.append("(no matching sources found)")
    if week_summary:
        parts.append(f"\nDRIVER'S WEEK (computed by TrueFare, exact):\n{week_summary}")
    parts.append(f"\nQUESTION: {question}")
    return "\n\n".join(parts)
