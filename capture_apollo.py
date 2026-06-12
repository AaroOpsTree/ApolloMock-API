import asyncio
import json
import os
from pathlib.Path import Path

import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")
if not APOLLO_API_KEY or APOLLO_API_KEY == "your_apollo_key_here":
    print("Error: Please set APOLLO_API_KEY in .env")
    exit(1)

FIXTURES_DIR = Path("fixtures")
FIXTURES_DIR.mkdir(exist_ok=True)

HEADERS = {
    "X-Api-Key": APOLLO_API_KEY,
    "Content-Type": "application/json"
}

async def fetch_and_save(client, url, payload, filename):
    print(f"Calling: {url}")
    response = await client.post(url, json=payload, headers=HEADERS)
    print(f"Status: {response.status_code}")
    
    data = response.json()
    
    filepath = FIXTURES_DIR / filename
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        
    print(f"SAVED: {filepath}")
    return response.status_code, data

async def main():
    print("Starting Apollo Data Capture...")
    print("=" * 40)
    
    async with httpx.AsyncClient() as client:
        # ENDPOINT 1 — Organization Search
        org_url = "https://api.apollo.io/api/v1/mixed_companies/search"
        org_payload = {
            "organization_locations": ["hyderabad"],
            "organization_num_employees_ranges": ["200,10000"],
            "q_organization_keyword_tags": ["gcc", "technology"],
            "per_page": 10,
            "page": 1
        }
        status_org, org_data = await fetch_and_save(client, org_url, org_payload, "org_search.json")
        
        if status_org != 200 or not org_data.get("organizations"):
            print("Failed to get valid organizations data, stopping.")
            return

        first_org_id = org_data["organizations"][0]["id"]
        first_org_domain = org_data["organizations"][0].get("primary_domain")
        print(f"Extracted Org ID: {first_org_id}")
        
        # ENDPOINT 2 — People API Search (FREE, no credits)
        people_url = "https://api.apollo.io/api/v1/mixed_people/api_search"
        people_payload = {
            "organization_ids": [first_org_id],
            "person_seniorities": ["vp", "head", "director", "c_suite"],
            "per_page": 25,
            "page": 1
        }
        status_people, people_data = await fetch_and_save(client, people_url, people_payload, "people_search.json")
        
        if status_people != 200 or not people_data.get("people"):
            print("Failed to get valid people data, stopping.")
            return

        first_person_name = people_data["people"][0]["name"]
        print(f"Extracted Person Name: {first_person_name}")
        
        # ENDPOINT 3 — People Match / Email Reveal
        match_url = "https://api.apollo.io/api/v1/people/match"
        match_payload = {
            "name": first_person_name,
            "domain": first_org_domain,
            "reveal_personal_emails": False,
            "reveal_phone_number": False
        }
        await fetch_and_save(client, match_url, match_payload, "people_match_email.json")
        
    print("=" * 40)
    print("Total credits consumed (estimate): 2 credits — search + match")

if __name__ == "__main__":
    asyncio.run(main())
