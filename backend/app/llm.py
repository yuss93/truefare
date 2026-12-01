"""IBM Granite on watsonx.ai, with retry + fallback, plus a dev-only mock for building the UI before keys exist."""
import logging
import time

from . import config

log = logging.getLogger("truefare.llm")


def is_rate_limited(err: Exception) -> bool:
    """watsonx returns HTTP 429 (e.g. 'consumption_limit_reached') when the free-tier pool is full."""
    msg = str(err).lower()
    return "429" in msg or "consumption_limit" in msg or "too many requests" in msg


class GraniteLLM:
    def __init__(self):
        if not (config.WATSONX_API_KEY and config.WATSONX_PROJECT_ID):
            raise RuntimeError("Set WATSONX_API_KEY and WATSONX_PROJECT_ID in backend/.env (or USE_MOCK_LLM=1 for UI dev).")
        self._models = {}  # model_id -> ModelInference, created lazily
        self.last_model = None

    def _model(self, model_id: str):
        if model_id not in self._models:
            from ibm_watsonx_ai import Credentials
            from ibm_watsonx_ai.foundation_models import ModelInference

            self._models[model_id] = ModelInference(
                model_id=model_id,
                credentials=Credentials(url=config.WATSONX_URL, api_key=config.WATSONX_API_KEY),
                project_id=config.WATSONX_PROJECT_ID,
                params={"temperature": 0.1, "max_tokens": 600},
            )
        return self._models[model_id]

    def _chat_once(self, model_id: str, messages: list[dict]) -> str:
        resp = self._model(model_id).chat(messages=messages)
        return resp["choices"][0]["message"]["content"].strip()

    def chat(self, messages: list[dict]) -> str:
        # 1) Primary model (Granite), retrying with backoff while the free pool is busy.
        delay = config.RETRY_BASE_DELAY
        for attempt in range(1, config.MAX_RETRIES + 1):
            try:
                text = self._chat_once(config.GRANITE_MODEL_ID, messages)
                self.last_model = config.GRANITE_MODEL_ID
                return text
            except Exception as e:  # noqa: BLE001 - SDK raises several error types
                if not is_rate_limited(e):
                    raise
                log.warning("Granite busy (429), attempt %d/%d; waiting %.1fs", attempt, config.MAX_RETRIES, delay)
                if attempt < config.MAX_RETRIES:
                    time.sleep(delay)
                    delay *= 2

        # 2) Fallback model, so the app still answers during peak load.
        if config.FALLBACK_MODEL_ID:
            log.warning("Granite still busy; using fallback model %s", config.FALLBACK_MODEL_ID)
            try:
                text = self._chat_once(config.FALLBACK_MODEL_ID, messages)
                self.last_model = config.FALLBACK_MODEL_ID
                return text
            except Exception as e:  # noqa: BLE001
                if not is_rate_limited(e):
                    raise
        raise RuntimeError("The AI service is busy right now. Please try again in a minute.")


class MockLLM:
    """Echoes the retrieved context. NOT for the demo: the challenge requires real AI."""

    last_model = "mock"

    def chat(self, messages: list[dict]) -> str:
        last = messages[-1]["content"]
        if last.startswith("TRANSLATE:"):
            return last.removeprefix("TRANSLATE:").strip()
        return "[mock] " + last[:400]


def get_llm():
    return MockLLM() if config.USE_MOCK_LLM else GraniteLLM()
