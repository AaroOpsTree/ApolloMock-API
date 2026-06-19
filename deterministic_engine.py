import json
import os
import datetime

class DeterministicEngine:
    def __init__(self):
        sk_path = os.path.join(os.path.dirname(__file__), "shared_knowledge.json")
        try:
            with open(sk_path, "r", encoding="utf-8") as f:
                self.knowledge = json.load(f)
        except Exception as e:
            print(f"Error loading shared knowledge: {e}")
            self.knowledge = {"tech_taxonomies": {}, "industry_clusters": {}}
            
        self.tech = self.knowledge.get("tech_taxonomies", {})
        self.industries = self.knowledge.get("industry_clusters", {})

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
        reasons = {}

        # 1. Cloud & DevSecOps
        s_cloud = 1
        reason_cloud = "Weak fit"
        if tech_stack.intersection(set(self.tech.get("legacy_cicd", []))):
            s_cloud = 3
            reason_cloud = "Legacy CI/CD or manual deployments detected"
        elif any(x in industry for x in self.industries.get("retail", [])) and not tech_stack.intersection({"kubernetes", "k8s"}):
            s_cloud = 3
            reason_cloud = "Retail sector lacking Kubernetes"
        elif segment == "GCC" and years_ago <= 2:
            s_cloud = 3
            reason_cloud = "GCC in first 2 years needing standardization"
        elif tech_stack.intersection(set(self.tech.get("modern_cicd", []))) or tech_stack.intersection(set(self.tech.get("cloud_infrastructure", []))):
            s_cloud = 2
            reason_cloud = "Modern infrastructure present but could use orchestration"
            
        if tech_stack.intersection(set(self.tech.get("displacement_cicd", []))):
            s_cloud = max(1, s_cloud - 1)
            displacements["Cloud & DevSecOps"] = "-1 (Harness/Backstage detected)"
            reason_cloud += " [Displaced by competitor]"
        
        scores["Cloud & DevSecOps"] = s_cloud
        reasons["Cloud & DevSecOps"] = reason_cloud

        # 2. AI Led SRE & Observability
        s_sre = 1
        reason_sre = "Weak fit"
        has_commercial_obs = tech_stack.intersection(set(self.tech.get("commercial_observability", [])))
        has_legacy_obs = tech_stack.intersection(set(self.tech.get("legacy_observability", [])))
        has_oss_obs = tech_stack.intersection(set(self.tech.get("oss_observability", [])))
        
        if has_legacy_obs or (tech_stack and not has_commercial_obs and not has_oss_obs):
            s_sre = 3
            reason_sre = "Legacy or no observability detected"
        elif has_oss_obs:
            s_sre = 3
            reason_sre = "Open Source observability detected; strong fit for REMS AIOps layer"
        elif segment == "SAAS_ISV" and not has_commercial_obs:
            s_sre = 3
            reason_sre = "Digital Native lacking commercial observability"
        elif any(x in industry for x in self.industries.get("bfsi", [])) and not has_commercial_obs:
            s_sre = 3
            reason_sre = "BFSI requiring high uptime but lacking commercial observability"
        elif has_commercial_obs:
            s_sre = 2
            reason_sre = "Commercial observability present; possible displacement opportunity"
            
        if tech_stack.intersection(set(self.tech.get("displacement_observability", []))):
            s_sre = max(1, s_sre - 1)
            displacements["AI Led SRE & Observability"] = "-1 (Dynatrace/Splunk detected)"
            reason_sre += " [Displaced by mature competitor]"
            
        scores["AI Led SRE & Observability"] = s_sre
        reasons["AI Led SRE & Observability"] = reason_sre

        # 3. AI Led App Modernization
        s_app = 1
        reason_app = "Weak fit"
        if tech_stack.intersection(set(self.tech.get("legacy_app", []))):
            s_app = 3
            reason_app = "Legacy enterprise application stack detected"
        scores["AI Led App Modernization"] = s_app
        reasons["AI Led App Modernization"] = reason_app

        # 4. Data Engineering
        s_data = 1
        reason_data = "Weak fit"
        has_dw = tech_stack.intersection(set(self.tech.get("modern_dw", [])))
        has_db = tech_stack.intersection(set(self.tech.get("legacy_db", [])))
        
        if has_db and not has_dw:
            s_data = 3
            reason_data = "Basic databases present without data warehouse"
        elif any(x in industry for x in self.industries.get("healthcare", [])) and not tech_stack.intersection(set(self.tech.get("data_pipelines", []))):
            s_data = 3
            reason_data = "Healthcare requiring data governance but lacking modern pipelines"
        elif has_dw:
            s_data = 2
            reason_data = "Modern data warehouse present"
            
        if {"snowflake", "dbt", "databricks"}.issubset(tech_stack):
            s_data = max(1, s_data - 1)
            displacements["Data Engineering"] = "-1 (Snowflake+dbt+Databricks detected)"
            reason_data += " [Displaced by comprehensive data stack]"
            
        scores["Data Engineering"] = s_data
        reasons["Data Engineering"] = reason_data

        # 5. Enterprise AI
        s_ai = 1
        reason_ai = "Weak fit"
        has_ai = tech_stack.intersection(set(self.tech.get("ai_tools", [])))
        
        if (tech_stack.intersection(set(self.tech.get("modern_dw", []))) and not has_ai) or has_ai:
            s_ai = 3
            reason_ai = "Data infrastructure present, ready for Enterprise AI or AI initiatives detected"
            
        if tech_stack.intersection(set(self.tech.get("displacement_ai", []))):
            s_ai = max(1, s_ai - 1)
            displacements["Enterprise AI"] = "-1 (Hyperscaler AI detected)"
            reason_ai += " [Displaced by Hyperscaler AI]"
            
        scores["Enterprise AI"] = s_ai
        reasons["Enterprise AI"] = reason_ai

        # 6. Enterprise Cloud Security
        s_sec = 1
        reason_sec = "Weak fit"
        has_scanners = tech_stack.intersection(set(self.tech.get("security_scanners", [])))
        
        if not has_scanners:
            s_sec = 3
            reason_sec = "Lack of security scanning tools detected"
        elif company.get("upcoming_compliance_deadline_6m"):
            s_sec = 3
            reason_sec = "Upcoming compliance deadline"
        elif has_scanners:
            s_sec = 2
            reason_sec = "Some security scanners present but could be unified"
            
        scores["Enterprise Cloud Security"] = s_sec
        reasons["Enterprise Cloud Security"] = reason_sec

        # 7. Professional Services
        s_prof = 1
        reason_prof = "Weak fit"
        
        if len(tech_stack) >= 20:
            s_prof = 3
            reason_prof = "High tech density (>20 tools) indicates need for niche squads"
        elif company.get("active_tech_job_postings_count", 0) >= 3:
            s_prof = 3
            reason_prof = "Mass tech hiring indicates scale augmentation needs"
        elif any(x in industry for x in self.industries.get("si_partner", [])):
            s_prof = 3
            reason_prof = "System Integrator / Consulting indicates potential White-Label partnership"
            
        scores["Professional Services"] = s_prof
        reasons["Professional Services"] = reason_prof

        primary = max(scores, key=scores.get)
        return scores, primary, scores[primary], displacements, reasons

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
        
        # Check mapping from shared knowledge
        for off in self.knowledge.get("offerings", []):
            if off.get("name") == primary_offering:
                return off.get("default_engagement", "T&M — Time & Material")
                
        return "T&M — Time & Material"

    def score(self, company_data):
        segment = self._get_segment(company_data)
        tech_stack = self._extract_tech_stack(company_data)
        metadata = self._get_metadata(company_data)

        fit_scores, primary_offering, primary_score, displacements, reasons = self.evaluate_fit(company_data, tech_stack, segment)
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
            "fit_reasons": reasons,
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
