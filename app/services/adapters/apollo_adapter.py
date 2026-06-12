import datetime

def parse_apollo_organization(apollo_org: dict) -> tuple[dict, dict]:
    """
    Takes a raw Apollo dummy API response dictionary for a single organization
    and extracts it into the `company` dict and `metadata` dict formats required
    by the MasterPriorityOrchestrator.
    """
    domain = apollo_org.get("primary_domain") or apollo_org.get("website_url", "").replace("http://", "").replace("https://", "").replace("www.", "")
    industry = apollo_org.get("industry", "")
    
    # We will look for "gcc" in tags, keywords, or segment if it exists
    segment = "Enterprise"
    name_and_tags = str(apollo_org.get("name", "")) + " " + str(apollo_org.get("keywords", []))
    if "gcc" in name_and_tags.lower() or apollo_org.get("segment", "") == "GCC":
        segment = "GCC"
        
    tech_stack = []
    # Apollo's technologies structure
    technologies = apollo_org.get("current_technologies", [])
    if isinstance(technologies, list):
        for tech in technologies:
            if isinstance(tech, dict) and "name" in tech:
                tech_stack.append(tech["name"].lower())
            elif isinstance(tech, str):
                tech_stack.append(tech.lower())

    keywords = apollo_org.get("keywords", [])
    if isinstance(keywords, list):
        for kw in keywords:
            if isinstance(kw, str):
                tech_stack.append(kw.lower())
                
    founded_year = apollo_org.get("founded_year")
    current_year = datetime.datetime.now().year
    years_since_setup = current_year - founded_year if founded_year else 0
    
    company_dict = {
        "domain": domain,
        "industry": industry,
        "segment": segment,
        "tech_stack": tech_stack,
        "years_since_setup": years_since_setup
    }
    
    metadata = {
        "days_since_funding": apollo_org.get("days_since_funding", 999),
        "days_since_tech_leader_hire": apollo_org.get("days_since_tech_leader_hire", 999),
        "active_tech_job_postings_count": apollo_org.get("active_tech_job_postings_count", 0),
        "upcoming_compliance_deadline_6m": apollo_org.get("upcoming_compliance_deadline_6m", False),
        "has_active_engineering_blog_or_oss": apollo_org.get("has_active_engineering_blog_or_oss", False)
    }
    
    # If standard Apollo date fields are available, try computing dynamically
    funding_date_str = apollo_org.get("latest_funding_date")
    if funding_date_str:
        try:
            funding_date = datetime.datetime.strptime(funding_date_str, "%Y-%m-%d")
            days = (datetime.datetime.now() - funding_date).days
            metadata["days_since_funding"] = days
        except Exception:
            pass

    return company_dict, metadata
