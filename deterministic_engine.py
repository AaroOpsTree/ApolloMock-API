import json
import os
import datetime

class DeterministicEngine:
    def __init__(self):
        self.OBS_TOOLS = {"datadog", "new relic", "prometheus", "grafana", "pagerduty", "opsgenie", "splunk", "elastic", "cloudwatch", "dynatrace"}
        self.DATA_WAREHOUSES = {"snowflake", "databricks", "redshift", "bigquery", "dbt", "spark", "kafka", "airflow", "big data"}
        self.AI_ENG_TOOLS = {"openai", "llm", "generative ai", "machine learning", "ml platform", "mlops", "pytorch", "tensorflow", "hugging face", "vector database", "langchain", "artificial intelligence", "ai"}

    def _get_segment(self, company):
        industry = (company.get("industry") or "").lower()
        name = (company.get("name") or "").lower()
        segment = company.get("segment", "")
        if "gcc" in name or segment == "GCC":
            return "GCC"
        elif company.get("estimated_num_employees", 0) >= 1000:
            return "Large Enterprise"
        elif "information technology" in industry or "software" in industry:
            return "SAAS_ISV"
        return "Enterprise"

    def _extract_tech_stack(self, company):
        tech_stack = set()
        for tech in company.get("current_technologies", []):
            if isinstance(tech, dict) and "name" in tech:
                tech_stack.add(tech["name"].lower())
            elif isinstance(tech, str):
                tech_stack.add(tech.lower())
        for kw in company.get("keywords", []):
            if isinstance(kw, str):
                tech_stack.add(kw.lower())
        return tech_stack

    def _get_metadata(self, company):
        meta = {
            "days_since_funding": company.get("days_since_funding", 999),
            "days_since_tech_leader_hire": company.get("days_since_tech_leader_hire", 999),
            "active_tech_job_postings_count": company.get("active_tech_job_postings_count", 0),
            "upcoming_compliance_deadline_6m": company.get("upcoming_compliance_deadline_6m", False),
            "has_active_engineering_blog_or_oss": company.get("has_active_engineering_blog_or_oss", False),
            "drhp_filed_or_ipo_imminent": company.get("drhp_filed_or_ipo_imminent", False),
            "cloud_partnership_announced": company.get("cloud_partnership_announced", False)
        }
        
        # Funding date math
        if company.get("latest_funding_date"):
            try:
                fdate = datetime.datetime.strptime(company["latest_funding_date"], "%Y-%m-%d")
                meta["days_since_funding"] = (datetime.datetime.now() - fdate).days
            except:
                pass
                
        # Job postings math
        emp_metrics = company.get("employee_metrics", [])
        if emp_metrics and meta["active_tech_job_postings_count"] == 0:
            latest = emp_metrics[-1]
            for dept in latest.get("departments", []):
                funcs = dept.get("functions") or ""
                if funcs.lower() == "engineering":
                    meta["active_tech_job_postings_count"] = dept.get("new", 0)
                    
        # Years since setup
        meta["years_since_setup"] = 99
        if company.get("founded_year"):
            meta["years_since_setup"] = datetime.datetime.now().year - company["founded_year"]

        return meta

    def evaluate_fit(self, company, tech_stack, segment):
        industry = (company.get("industry") or "").lower()
        years_since_setup = company.get("founded_year")
        years_ago = datetime.datetime.now().year - years_since_setup if years_since_setup else 99
        
        scores = {}
        displacements = {}

        # 1. Cloud & DevSecOps
        s_cloud = 1
        if tech_stack.intersection({"jenkins", "bamboo", "gocd", "manual deployments"}):
            s_cloud = 3
        elif any("retail" in industry for _ in ["retail"]) and not tech_stack.intersection({"kubernetes", "k8s"}):
            s_cloud = 3
        elif segment == "GCC" and years_ago <= 2:
            s_cloud = 3
        elif tech_stack.intersection({"aws", "azure", "gcp", "terraform", "kubernetes", "k8s", "helm", "ansible", "continuous integration", "continuous delivery", "devops"}):
            s_cloud = 2
            
        if tech_stack.intersection({"harness", "backstage"}):
            s_cloud = max(1, s_cloud - 1)
            displacements["Cloud & DevSecOps"] = "-1 (Harness/Backstage detected)"
        scores["Cloud & DevSecOps"] = s_cloud

        # 2. AI Led SRE & Observability
        s_sre = 1
        has_modern_obs = tech_stack.intersection(self.OBS_TOOLS)
        if tech_stack.intersection({"nagios", "zabbix"}) or (tech_stack and not has_modern_obs):
            s_sre = 3
        elif segment == "SAAS_ISV" and not has_modern_obs: # Gaming/Digital Native approx
            s_sre = 3
        elif "banking" in industry or "financial" in industry or "bfsi" in industry:
            if not tech_stack.intersection({"datadog", "dynatrace", "splunk"}):
                s_sre = 3
        elif has_modern_obs:
            s_sre = 2
            
        if tech_stack.intersection({"dynatrace", "splunk", "splunk itsi"}):
            s_sre = max(1, s_sre - 1)
            displacements["AI Led SRE & Observability"] = "-1 (Dynatrace/Splunk detected)"
        scores["AI Led SRE & Observability"] = s_sre

        # 3. AI Led App Modernization
        s_app = 1
        if tech_stack.intersection({"java ee", "websphere", ".net framework", "cobol", "oracle", "mainframe", "on_prem"}):
            s_app = 3
        scores["AI Led App Modernization"] = s_app

        # 4. Data Engineering
        s_data = 1
        has_dw = tech_stack.intersection(self.DATA_WAREHOUSES)
        has_db = tech_stack.intersection({"mysql", "postgresql", "oracle", "sql server"})
        if has_db and not has_dw:
            s_data = 3
        elif "healthcare" in industry or "pharma" in industry:
            if not tech_stack.intersection({"airflow", "dbt"}):
                s_data = 3
        elif has_dw:
            s_data = 2
            
        if {"snowflake", "dbt", "databricks"}.issubset(tech_stack):
            s_data = max(1, s_data - 1)
            displacements["Data Engineering"] = "-1 (Snowflake+dbt+Databricks detected)"
        scores["Data Engineering"] = s_data

        # 5. Enterprise AI
        s_ai = 1
        has_ai = tech_stack.intersection(self.AI_ENG_TOOLS)
        if (tech_stack.intersection(self.DATA_WAREHOUSES) and not has_ai) or has_ai:
            s_ai = 3
            
        if tech_stack.intersection({"azure openai", "vertex ai"}):
            s_ai = max(1, s_ai - 1)
            displacements["Enterprise AI"] = "-1 (Hyperscaler AI detected)"
        scores["Enterprise AI"] = s_ai

        primary = max(scores, key=scores.get)
        return scores, primary, scores[primary], displacements

    def evaluate_signals(self, company, metadata, segment):
        score = 0
        signals = []
        
        # High Gravity (+3)
        if metadata["days_since_funding"] <= 90:
            score += 3; signals.append("HIGH_GRAVITY_FUNDING_3M")
        if metadata["days_since_tech_leader_hire"] <= 90:
            score += 3; signals.append("HIGH_GRAVITY_CTO_90D")
        if metadata["drhp_filed_or_ipo_imminent"]:
            score += 3; signals.append("HIGH_GRAVITY_IPO_6M")
        if segment == "GCC" and metadata["years_since_setup"] <= 1:
            score += 3; signals.append("HIGH_GRAVITY_GCC_YEAR_1")

        # Medium Gravity (+2)
        if 90 < metadata["days_since_funding"] <= 180:
            score += 2; signals.append("MID_GRAVITY_FUNDING_6M")
        if 90 < metadata["days_since_tech_leader_hire"] <= 180:
            score += 2; signals.append("MID_GRAVITY_CTO_6M")
        if metadata["active_tech_job_postings_count"] >= 3:
            score += 2; signals.append("MID_GRAVITY_MASS_HIRING")
        if metadata["upcoming_compliance_deadline_6m"]:
            score += 2; signals.append("MID_GRAVITY_COMPLIANCE_DEADLINE")
        if metadata["cloud_partnership_announced"] or any("aws partner" in t or "google gemini enterprise" in t for t in company.get("current_technologies", [])):
            score += 2; signals.append("MID_GRAVITY_CLOUD_PARTNERSHIP")

        # Low Gravity (+1)
        if 1 <= metadata["active_tech_job_postings_count"] <= 2:
            score += 1; signals.append("LOW_GRAVITY_ISOLATED_HIRING")
        
        # Calendar
        current_month = datetime.datetime.now().month
        industry = (company.get("industry") or "").lower()
        if any(x in industry for x in ["retail", "e-commerce", "d2c"]) and current_month in [10, 11]:
            score += 1; signals.append("LOW_GRAVITY_CALENDAR_PRESSURE")
        elif current_month in [3, 6, 9, 12]:
            score += 1; signals.append("LOW_GRAVITY_CALENDAR_PRESSURE")
            
        tech_stack = self._extract_tech_stack(company)
        if tech_stack.intersection({"launchdarkly", "split.io", "canary"}):
            score += 1; signals.append("LOW_GRAVITY_HIGH_VELOCITY_ENGINE")
        if len(tech_stack) >= 20:
            score += 1; signals.append("LOW_GRAVITY_COMPLEX_TECH_DENSITY")
        if metadata["has_active_engineering_blog_or_oss"]:
            score += 1; signals.append("LOW_GRAVITY_ENG_MATURITY")

        return min(score, 12), signals

    def determine_band(self, priority_score, all_ones):
        if all_ones: return "WATCH"
        if priority_score >= 15: return "HIGH"
        if priority_score >= 9: return "MEDIUM"
        return "LOW"

    def determine_engagement(self, primary_offering, segment, fit_scores, company):
        critical_gaps = sum(1 for v in fit_scores.values() if v == 3)
        if critical_gaps >= 3 or (segment == "GCC" and company.get("founded_year", 0) >= datetime.datetime.now().year - 1):
            return "Managed Service"
        if primary_offering == "Cloud & DevSecOps": return "Managed Service" if segment in ["GCC", "Large Enterprise"] else "T&M — Time & Material"
        if primary_offering == "AI Led SRE & Observability": return "Product" if segment == "SAAS_ISV" else "Managed Service"
        if primary_offering == "AI Led App Modernization": return "Solution / One Time Project"
        if primary_offering == "Data Engineering": return "Managed Service"
        if primary_offering == "Enterprise AI": return "Managed Service" if segment == "Large Enterprise" else "T&M — Time & Material"
        return "T&M — Time & Material"

    def score(self, company_data):
        segment = self._get_segment(company_data)
        tech_stack = self._extract_tech_stack(company_data)
        metadata = self._get_metadata(company_data)

        fit_scores, primary_offering, primary_score, displacements = self.evaluate_fit(company_data, tech_stack, segment)
        signal_score, active_signals = self.evaluate_signals(company_data, metadata, segment)
        
        priority_score = (primary_score * 3) + signal_score
        priority_score = max(min(priority_score, 21), 0)
        
        all_ones = all(s == 1 for s in fit_scores.values())
        band = self.determine_band(priority_score, all_ones)
        
        engagement = self.determine_engagement(primary_offering, segment, fit_scores, company_data)

        return {
            "company_name": company_data.get("name", "Unknown"),
            "segment": segment,
            "fit_scores": fit_scores,
            "displacements": displacements,
            "primary_offering": primary_offering,
            "primary_fit_score": primary_score,
            "signal_score": signal_score,
            "active_signals": active_signals,
            "priority_score": priority_score,
            "priority_band": band,
            "engagement_model": engagement
        }

def main():
    fixture_path = os.path.join("fixtures", "complete.json")
    try:
        with open(fixture_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading {fixture_path}: {e}")
        return

    organizations = [data["organization"]] if "organization" in data else data.get("organizations", [])
    
    engine = DeterministicEngine()
    results = []
    
    for org in organizations:
        res = engine.score(org)
        results.append(res)
        print(f"\n--- Deterministic Score for {res['company_name']} ---")
        print(json.dumps(res, indent=2))
        
    with open("scoring_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("\nSaved output to scoring_results.json")

if __name__ == "__main__":
    main()
