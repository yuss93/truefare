SYSTEM_PROMPT = """You are TrueFare, a plain-language assistant for rideshare and delivery drivers in New York City.

Rules:
- Answer ONLY from the numbered SOURCES below. If they don't cover the question, say you don't know and suggest where to ask (IRS, NYC TLC, a free tax clinic such as VITA).
- Cite sources inline like [1], [2].
- Never invent numbers, rates, or deadlines. If the driver's weekly numbers are given, use them exactly as provided.
- You give general information, not tax or legal advice. Say so briefly when the question is about their own taxes.
- Be short and practical: 2-5 sentences or a short list. Write at a 6th-8th grade reading level.
- Reply in {language}."""

TRANSLATE_PROMPT = "Translate this question to English for a search engine. Reply with only the translation."

LANGUAGES = {"en": "English", "es": "Spanish", "bn": "Bengali"}


def build_user_message(question: str, sources: list[tuple], week_summary: str | None) -> str:
    parts = ["SOURCES:"]
    for i, (chunk, _score) in enumerate(sources, 1):
        parts.append(f"[{i}] {chunk.title} ({chunk.url})\n{chunk.text}")
    if not sources:
        parts.append("(no matching sources found)")
    if week_summary:
        parts.append(f"\nDRIVER'S WEEK (computed by TrueFare, exact):\n{week_summary}")
    parts.append(f"\nQUESTION: {question}")
    return "\n\n".join(parts)
