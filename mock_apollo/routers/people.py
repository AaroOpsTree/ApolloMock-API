import json
import logging
from typing import Any, Dict

from fastapi import APIRouter, Body, Request, Query
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger("mock_apollo")

def get_people_search_fixture(request: Request) -> Dict[str, Any]:
    return request.app.state.fixtures.get("people_search", {})

def get_people_match_fixture(request: Request) -> Dict[str, Any]:
    return request.app.state.fixtures.get("people_match_email", {})

@router.post("/mixed_people/api_search")
async def search_people(
    request: Request,
    simulate_error: bool = Query(False),
    body: Dict[str, Any] = Body(default_factory=dict)
):
    body_str = json.dumps(body)
    
    if simulate_error:
        logger.info(f"[MOCK APOLLO] POST /api/v1/mixed_people/api_search\nBody: {body_str}\nResponse: 429 Too Many Requests")
        return JSONResponse(
            status_code=429,
            content={"error": "rate_limit_exceeded", "message": "Too many requests"}
        )

    fixture = get_people_search_fixture(request)
    response_data = dict(fixture)
    
    per_page = body.get("per_page", 25)
    
    if "people" in response_data:
        # Trim to per_page
        response_data["people"] = response_data["people"][:per_page]
        people_count = len(response_data["people"])
    else:
        people_count = 0
        
    logger.info(f"[MOCK APOLLO] POST /api/v1/mixed_people/api_search\nBody: {body_str}\nResponse: 200 OK — returned {people_count} people")
    return JSONResponse(status_code=200, content=response_data)


@router.post("/people/match")
async def match_people(
    request: Request,
    simulate_error: bool = Query(False),
    body: Dict[str, Any] = Body(default_factory=dict)
):
    body_str = json.dumps(body)
    
    if simulate_error:
        logger.info(f"[MOCK APOLLO] POST /api/v1/people/match\nBody: {body_str}\nResponse: 429 Too Many Requests")
        return JSONResponse(
            status_code=429,
            content={"error": "rate_limit_exceeded", "message": "Too many requests"}
        )

    fixture = get_people_match_fixture(request)
    response_data = dict(fixture)
    
    reveal_phone_number = body.get("reveal_phone_number", False)
    person = response_data.get("person", {})
    
    if reveal_phone_number:
        person["phone_numbers"] = [{
            "raw_number": "+91-9876543210",
            "type": "mobile",
            "status": "verified"
        }]
    else:
        # Ensure it's not present or empty
        if "phone_numbers" in person:
            person.pop("phone_numbers", None)
            
    response_data["person"] = person

    # Log 1 person since match returns a single person object
    logger.info(f"[MOCK APOLLO] POST /api/v1/people/match\nBody: {body_str}\nResponse: 200 OK — returned 1 person")
    return JSONResponse(status_code=200, content=response_data)
