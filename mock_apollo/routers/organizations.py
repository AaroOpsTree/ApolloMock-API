import json
import logging
from typing import Any, Dict

from fastapi import APIRouter, Body, Request, Query
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("mock_apollo")

def get_org_fixture(request: Request) -> Dict[str, Any]:
    return request.app.state.fixtures.get("org_search", {})

def get_bulk_org_fixture(request: Request) -> Dict[str, Any]:
    return request.app.state.fixtures.get("bulk_org_enrichment", {})

def get_org_enrich_fixture(request: Request) -> Dict[str, Any]:
    return request.app.state.fixtures.get("org_enrichment", {})

@router.post("/mixed_companies/search")
async def search_organizations(
    request: Request,
    simulate_error: bool = Query(False),
    simulate_empty: bool = Query(False),
    body: Dict[str, Any] = Body(default_factory=dict)
):
    # Logging the exact format requested
    body_str = json.dumps(body)
    
    if simulate_error:
        logger.info(f"[MOCK APOLLO] POST /api/v1/mixed_companies/search\nBody: {body_str}\nResponse: 429 Too Many Requests")
        return JSONResponse(
            status_code=429,
            content={"error": "rate_limit_exceeded", "message": "Too many requests"}
        )

    fixture = get_org_fixture(request)
    
    # Handle simulated empty via query param or page > 1
    page = body.get("page", 1)
    if simulate_empty or page > 1:
        empty_response = {
            "organizations": [],
            "pagination": {
                "page": page,
                "per_page": body.get("per_page", 10),
                "total_entries": 0,
                "total_pages": 0
            }
        }
        logger.info(f"[MOCK APOLLO] POST /api/v1/mixed_companies/search\nBody: {body_str}\nResponse: 200 OK — returned 0 organizations")
        return JSONResponse(status_code=200, content=empty_response)

    # Reflect pagination
    per_page = body.get("per_page", 10)
    response_data = dict(fixture)
    org_count = len(response_data.get("organizations", []))
    
    if "pagination" in response_data:
        response_data["pagination"]["page"] = page
        response_data["pagination"]["per_page"] = per_page
    
    logger.info(f"[MOCK APOLLO] POST /api/v1/mixed_companies/search\nBody: {body_str}\nResponse: 200 OK — returned {org_count} organizations")
    return JSONResponse(status_code=200, content=response_data)

@router.post("/dummy/organizations/bulk_enrich")
async def bulk_enrich_organizations(
    request: Request,
    body: Dict[str, Any] = Body(default_factory=dict)
):
    body_str = json.dumps(body)
    logger.info(f"[MOCK APOLLO] POST /api/v1/dummy/organizations/bulk_enrich\nBody: {body_str}")
    fixture = get_bulk_org_fixture(request)
    return JSONResponse(status_code=200, content=fixture)

@router.get("/dummy/organizations/enrich")
async def enrich_organization(
    request: Request,
    domain: str = Query(None)
):
    logger.info(f"[MOCK APOLLO] GET /api/v1/dummy/organizations/enrich?domain={domain}")
    fixture = get_org_enrich_fixture(request)
    return JSONResponse(status_code=200, content=fixture)
