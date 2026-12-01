"""Central config. Rates live here (with sources) so the AI never invents numbers."""
import os
from datetime import date

from dotenv import load_dotenv

load_dotenv()

WATSONX_URL = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
WATSONX_API_KEY = os.getenv("WATSONX_API_KEY", "")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "")
# Check the models available in your watsonx project; Granite IDs change over time.
GRANITE_MODEL_ID = os.getenv("GRANITE_MODEL_ID", "ibm/granite-4-h-small")
# Used only if Granite stays rate-limited (429) after all retries. Set to empty to disable.
FALLBACK_MODEL_ID = os.getenv("FALLBACK_MODEL_ID", "meta-llama/llama-3-3-70b-instruct")
MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))
RETRY_BASE_DELAY = float(os.getenv("LLM_RETRY_BASE_DELAY", "2"))

# Dev-only switch so the UI can be built before watsonx keys are set up.
USE_MOCK_LLM = os.getenv("USE_MOCK_LLM", "0") == "1"

CHUNKS_PATH = os.getenv("CHUNKS_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "chunks.jsonl"))

# IRS business standard mileage rate, 2026 (revised mid-year).
# Source: IRS IR-2025-128 / Notice 2026-10 (72.5c), revised to 76c effective 2026-07-01.
IRS_MILEAGE_RATES = [
    (date(2026, 1, 1), 0.725),
    (date(2026, 7, 1), 0.76),
]
IRS_MILEAGE_SOURCE = "https://www.irs.gov/tax-professionals/standard-mileage-rates"

# NYC TLC high-volume FHV minimum pay (non-WAV), effective 2026-03-01.
TLC_RATE_PER_MILE = 1.283
TLC_RATE_PER_MINUTE = 0.681
TLC_SOURCE = "https://www.nyc.gov/site/tlc/about/driver-pay-rates.page"

# Self-employment tax: 15.3% on 92.35% of net SE earnings.
SE_TAX_RATE = 0.153
SE_TAXABLE_PORTION = 0.9235
SE_TAX_SOURCE = "https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes"


def mileage_rate_for(d: date) -> float:
    rate = IRS_MILEAGE_RATES[0][1]
    for start, r in IRS_MILEAGE_RATES:
        if d >= start:
            rate = r
    return rate
