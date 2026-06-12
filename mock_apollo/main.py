import json
import logging
import time
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from mock_apollo.routers import organizations, people

# Configure basic logging for the app
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("mock_apollo")

FIXTURES_DIR = Path("fixtures")

def load_fixture(filename: str, default: dict) -> dict:
    filepath = FIXTURES_DIR / filename
    if filepath.exists():
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            logger.warning(f"Warning: Failed to parse {filename}. Serving empty response.")
            return default
    else:
        logger.warning(f"Warning: {filename} not found. Serving empty response.")
        return default

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load fixtures into memory
    app.state.fixtures = {
        "org_search": load_fixture("org_search.json", {"organizations": [], "pagination": {}}),
        "people_search": load_fixture("people_search.json", {"people": [], "pagination": {}}),
        "people_match_email": load_fixture("people_match_email.json", {"person": {}}),
        "bulk_org_enrichment": load_fixture("bulkorg_enrcihment.json", {"organizations": []}),
        "org_enrichment": load_fixture("org_encrichment.json", {"organization": {}})
    }
    
    org_count = len(app.state.fixtures["org_search"].get("organizations", []))
    people_count = len(app.state.fixtures["people_search"].get("people", []))
    match_person = 1 if "person" in app.state.fixtures["people_match_email"] and app.state.fixtures["people_match_email"]["person"] else 0
    bulk_org_count = len(app.state.fixtures["bulk_org_enrichment"].get("organizations", []))
    enrich_org_present = 1 if "organization" in app.state.fixtures["org_enrichment"] and app.state.fixtures["org_enrichment"]["organization"] else 0

    print("=" * 48)
    print("MOCK APOLLO SERVER — OpsTree GTM Platform")
    print("Running on: http://localhost:8001")
    print("Fixtures loaded:")
    print(f"  ✓ org_search.json          ({org_count} organizations)")
    print(f"  ✓ people_search.json       ({people_count} people)")
    print(f"  ✓ people_match_email.json  ({match_person} person)")
    print(f"  ✓ bulkorg_enrcihment.json  ({bulk_org_count} organizations)")
    print(f"  ✓ org_encrichment.json     ({enrich_org_present} organization)")
    print("=" * 48)

    yield

app = FastAPI(lifespan=lifespan)

# Include routers
app.include_router(organizations.router)
app.include_router(people.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("mock_apollo.main:app", host="0.0.0.0", port=8001, reload=True)
