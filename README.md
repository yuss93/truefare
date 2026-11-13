# TrueFare

**See what you really earn — and what you owe.**
A bilingual (English/Spanish) AI copilot for NYC rideshare and delivery drivers. IBM AI Builders Challenge, AI for Good track.

- **True pay calculator:** hourly pay after gas and after the full cost of the car (IRS mileage rate), a self-employment tax set-aside, and a check against NYC TLC minimum pay.
- **Ask anything:** IBM Granite (watsonx.ai) answers questions **only from official public sources** (IRS, NYC TLC) and cites them.
- **Responsible by design:** the math is plain code, so the AI explains numbers but never invents them. No accounts and no stored data. Clear "not tax advice" notice.

## Architecture
```
React (Vite)  ──/api/week──▶  FastAPI ── calculator.py (deterministic math, rates in config.py)
              ──/api/ask───▶          ── rag.py (retrieve chunks from IRS/TLC pages)
                                      ── llm.py (IBM Granite on watsonx.ai, cites sources)
```
Spanish questions are translated to English by Granite for retrieval, and Granite answers in Spanish.

## Run it
**Backend**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your watsonx API key + project ID
python scripts/ingest.py      # downloads the sources -> data/chunks.jsonl
uvicorn app.main:app --reload # http://localhost:8000/api/health
pytest -q
```
**Frontend**
```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173 (proxies /api to :8000)
```
No watsonx keys yet? Set `USE_MOCK_LLM=1` in `.env` to build the UI. The mock is for development only. The demo must use Granite.

## Keeping it accurate
- Rates (IRS mileage, TLC minimum pay, SE tax) live in `backend/app/config.py` with their source URLs. Update them when they change.
- Add sources in `backend/data/sources.yaml` and rerun `ingest.py`.

## Roadmap
- Evaluation set (~40 driver questions) with an accuracy score
- watsonx embeddings for better retrieval
- CSV/screenshot import of weekly earnings statements
- More sources: NYC delivery-worker minimum pay, benefits screening, free tax help (VITA)
