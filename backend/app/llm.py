"""IBM Granite on watsonx.ai, plus a dev-only mock for building the UI before keys exist."""
from . import config


class GraniteLLM:
    def __init__(self):
        from ibm_watsonx_ai import Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        if not (config.WATSONX_API_KEY and config.WATSONX_PROJECT_ID):
            raise RuntimeError("Set WATSONX_API_KEY and WATSONX_PROJECT_ID in backend/.env (or USE_MOCK_LLM=1 for UI dev).")
        self.model = ModelInference(
            model_id=config.GRANITE_MODEL_ID,
            credentials=Credentials(url=config.WATSONX_URL, api_key=config.WATSONX_API_KEY),
            project_id=config.WATSONX_PROJECT_ID,
            params={"temperature": 0.1, "max_tokens": 600},
        )

    def chat(self, messages: list[dict]) -> str:
        resp = self.model.chat(messages=messages)
        return resp["choices"][0]["message"]["content"].strip()


class MockLLM:
    """Echoes the retrieved context. NOT for the demo: the challenge requires real AI."""

    def chat(self, messages: list[dict]) -> str:
        last = messages[-1]["content"]
        if last.startswith("TRANSLATE:"):
            return last.removeprefix("TRANSLATE:").strip()
        return "[mock] " + last[:400]


def get_llm():
    return MockLLM() if config.USE_MOCK_LLM else GraniteLLM()
