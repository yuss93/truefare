import json
import os

os.environ["USE_MOCK_LLM"] = "1"


def test_api_flow(tmp_path, monkeypatch):
    chunks = tmp_path / "chunks.jsonl"
    rows = [
        {"id": "a", "title": "Estimated taxes", "url": "https://example.test/est",
         "text": "Self-employed people generally pay estimated tax quarterly."},
        {"id": "b", "title": "Mileage", "url": "https://example.test/miles",
         "text": "The standard mileage rate covers the cost of operating a car for business."},
    ]
    chunks.write_text("\n".join(json.dumps(r) for r in rows))
    monkeypatch.setenv("CHUNKS_PATH", str(chunks))

    import importlib
    import app.config, app.main
    importlib.reload(app.config)
    importlib.reload(app.main)
    from fastapi.testclient import TestClient

    c = TestClient(app.main.app)
    assert c.get("/api/health").json()["chunks"] == 2

    wk = c.post("/api/week", json={"gross_earnings": 800, "hours_online": 35, "total_miles": 500}).json()
    assert wk["true_hourly"] > 0

    res = c.post("/api/ask", json={"question": "do I pay estimated tax quarterly?", "week": wk}).json()
    assert res["sources"][0]["url"] == "https://example.test/est"
