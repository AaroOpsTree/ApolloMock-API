import json
import os
from app.services.adapters.apollo_adapter import parse_apollo_organization
from app.services.scoring.orchestrator import MasterPriorityOrchestrator

def main():
    # Load the actual response from your dummy API fixtures
    fixture_path = os.path.join("fixtures", "bulkorg_enrichment.json")
    
    try:
        with open(fixture_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading {fixture_path}: {e}")
        return

    organizations = data.get("organizations", [])
    if not organizations:
        print("No organizations found in the fixture.")
        return

    print(f"Loaded {len(organizations)} organizations from {fixture_path}\n")
    orchestrator = MasterPriorityOrchestrator()
    results = []

    for idx, org in enumerate(organizations):
        org_name = org.get('name', 'Unknown')
        print(f"--- Processing Organization {idx+1}: {org_name} ---")
        
        # 1. Run raw Apollo JSON through our adapter
        company_dict, metadata = parse_apollo_organization(org)
        
        # 2. Process via the Orchestrator
        result = orchestrator.process_account_score(company_dict, metadata)
        
        print("Output Priority Score:")
        print(json.dumps(result, indent=2))
        print("\n")
        
        results.append(result)
        
    # Save the output to a file so it's easy to review
    output_path = "scoring_results.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"All engine outputs have been successfully saved to '{output_path}'")

if __name__ == "__main__":
    main()
