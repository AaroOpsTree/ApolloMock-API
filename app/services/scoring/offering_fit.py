from dataclasses import dataclass
from typing import List, Dict, Set
from app.core.enums import OfferingKey, EngagementType

@dataclass
class OfferingResult:
    score:                  int
    matched_signals:        List[str]
    displacements_detected: List[str]
    engagement_type:        str
    evidence_chain:         Dict[str, str]

@dataclass
class FitDimensionOutput:
    primary_offering:  OfferingKey
    primary_fit_score: int
    engagement_model:  EngagementType
    all_offerings:     Dict[OfferingKey, OfferingResult]

class OfferingFitEvaluator:
    def __init__(self):
        self.OBS_TOOLS = {
            "datadog","new relic","prometheus","grafana","pagerduty",
            "opsgenie","splunk","elastic","cloudwatch","dynatrace"
        }
        self.DATA_WAREHOUSES = {
            "snowflake","databricks","redshift","bigquery","dbt","big data"
        }
        self.AI_ENG_TOOLS = {
            "openai","llm","generative ai","machine learning","ml platform",
            "mlops","pytorch","tensorflow","hugging face",
            "vector database","langchain","artificial intelligence","ai"
        }
        self.SECURITY_TOOLS = {
            "vault","snyk","sonarqube","checkmarx","fortify",
            "prisma cloud","wiz","lacework","cybersecurity"
        }

    def evaluate_portfolio(self, company) -> FitDimensionOutput:
        tech_stack: Set[str] = {t.lower().strip() for t in getattr(company, 'tech_stack', []) or []}
        industry:   str      = (getattr(company, 'industry', '') or '').lower()
        segment:    str      = (getattr(company, 'segment', '') or '')

        results: Dict[OfferingKey, OfferingResult] = {}
        for offering in OfferingKey:
            results[offering] = self._evaluate_single_offering(
                offering, tech_stack, industry, segment, company
            )

        primary_offering  = max(results, key=lambda k: results[k].score)
        primary_fit_score = results[primary_offering].score
        engagement_model  = self._determine_global_engagement(results, company, segment)
        
        return FitDimensionOutput(
            primary_offering=primary_offering,
            primary_fit_score=primary_fit_score,
            engagement_model=engagement_model,
            all_offerings=results,
        )

    def _evaluate_single_offering(self, key, tech, industry, segment, company) -> OfferingResult:
        score = 1
        matched_signals = []
        displacements   = []

        if key == OfferingKey.DEVOPS_DEVSECOPS:
            ci_gaps = {"jenkins","bamboo","gocd","manual deployments"}
            matches = ci_gaps.intersection(tech)
            if matches:
                score = 3
                matched_signals.extend(list(matches))
            else:
                devops_tools = {"aws","azure","gcp","terraform","kubernetes","k8s","helm","ansible","continuous integration","continuous delivery","devops"}
                modern_matches = devops_tools.intersection(tech)
                if modern_matches:
                    score = 2
                    matched_signals.extend(list(modern_matches))

        elif key == OfferingKey.CLOUD_ENGINEERING:
            legacy_infra = {"on_prem","vmware","bare metal","mainframe"}
            matches = legacy_infra.intersection(tech)
            if matches or getattr(company,"cloud_context","") == "on_prem":
                score = 3
                matched_signals.extend(list(matches))
            else:
                cloud_tools = {"aws","azure","gcp","cloud infrastructure","cloud computing"}
                modern_matches = cloud_tools.intersection(tech)
                if modern_matches:
                    score = 2
                    matched_signals.extend(list(modern_matches))

        elif key == OfferingKey.OBSERVABILITY_SRE:
            has_legacy = tech.intersection({"nagios","zabbix"})
            has_modern_obs = tech.intersection(self.OBS_TOOLS)
            if has_legacy:
                score = 3
                matched_signals.extend(list(has_legacy))
            elif has_modern_obs:
                score = 2
                matched_signals.extend(list(has_modern_obs))
            else:
                score = 1

        elif key == OfferingKey.DATA_ENGINEERING:
            has_base_db  = tech.intersection({"mysql","postgresql","oracle","sql server"})
            has_dw_infra = tech.intersection(self.DATA_WAREHOUSES).union(tech.intersection({"spark","kafka","airflow"}))
            if has_base_db and not has_dw_infra: 
                score = 3
                matched_signals.extend(list(has_base_db))
            elif has_dw_infra:
                score = 2
                matched_signals.extend(list(has_dw_infra))

        elif key == OfferingKey.ENTERPRISE_AI:
            has_data_infra = tech.intersection({"snowflake","databricks","spark","kafka","airflow","big data"})
            has_ai_tools = tech.intersection(self.AI_ENG_TOOLS)
            if has_data_infra and not has_ai_tools: 
                score = 3
                matched_signals.extend(list(has_data_infra))
            elif has_ai_tools:
                score = 3 # Because if they have AI tools, they are a great target for Enterprise AI!
                matched_signals.extend(list(has_ai_tools))

        elif key == OfferingKey.PLATFORM_SECURITY:
            has_sec_tools = tech.intersection(self.SECURITY_TOOLS)
            if has_sec_tools:
                score = 3
                matched_signals.extend(list(has_sec_tools))

        score = self._apply_industry_elevation(key, score, tech, industry, segment, company, matched_signals)
        score = self._apply_negative_displacements(key, score, tech, displacements)
        score = max(min(score, 3), 1)

        engagement_type = self._resolve_default_engagement(key, segment)
        evidence_chain  = self._generate_evidence_chain(key, score, matched_signals, displacements)
        
        return OfferingResult(
            score=score,
            matched_signals=matched_signals,
            displacements_detected=displacements,
            engagement_type=engagement_type,
            evidence_chain=evidence_chain,
        )

    def _apply_industry_elevation(self, key, current_score, tech, industry, segment, company, matched_signals) -> int:
        if current_score == 3: return current_score
        is_bfsi   = any(x in industry for x in ["bfsi","banking","financial","insurance"])
        is_health = any(x in industry for x in ["healthcare","pharma","biotech"])
        is_retail = any(x in industry for x in ["retail","e-commerce","d2c"])
        is_gaming = any(x in industry for x in ["gaming","digital native","platforms"])
        is_gcc    = (segment == "GCC")

        if key == OfferingKey.DEVOPS_DEVSECOPS:
            if is_bfsi and not tech.intersection({"vault","sonarqube","snyk"}): 
                matched_signals.append("Regulated Industry without Modern DevSecOps")
                return 3
            if is_gcc and getattr(company, 'years_since_setup', 0) <= 2: 
                matched_signals.append("New GCC Setup")
                return 3
        elif key == OfferingKey.OBSERVABILITY_SRE:
            if is_gaming and not tech.intersection({"prometheus","grafana","datadog","dynatrace"}): 
                matched_signals.append("High-Scale Industry lacking Observability")
                return 3
        elif key == OfferingKey.DATA_ENGINEERING:
            if is_health and not tech.intersection({"airflow","dbt"}): 
                matched_signals.append("Healthcare lacking Modern Data Pipelines")
                return 3
        elif key == OfferingKey.CLOUD_ENGINEERING:
            if is_retail and tech.intersection({"java",".net"}): 
                matched_signals.append("Retail legacy app stack")
                return 3
        elif key == OfferingKey.PLATFORM_SECURITY:
            if is_bfsi and not tech.intersection(self.SECURITY_TOOLS):
                matched_signals.append("Regulated Industry lacking Modern Security")
                return 3
        return current_score

    def _apply_negative_displacements(self, key, current_score, tech, displacements) -> int:
        if key == OfferingKey.DEVOPS_DEVSECOPS and tech.intersection({"harness","backstage"}):
            displacements.append("Harness/Backstage Installed")
            current_score -= 1
        elif key == OfferingKey.OBSERVABILITY_SRE and tech.intersection({"dynatrace","splunk","splunk itsi"}):
            displacements.append("Dynatrace/Splunk Enterprise Installed")
            current_score -= 1
        elif key == OfferingKey.DATA_ENGINEERING and {"snowflake","dbt","databricks"}.issubset(tech):
            displacements.append("Complete Modern Data Stack Present")
            current_score -= 1
        elif key == OfferingKey.ENTERPRISE_AI and tech.intersection({"azure openai","vertex ai"}):
            displacements.append("Hyperscaler LLM Engine in Production")
            current_score -= 1
        elif key == OfferingKey.PLATFORM_SECURITY and tech.intersection({"wiz","lacework","prisma cloud"}):
            displacements.append("Modern CNAPP/CSPM Installed")
            current_score -= 1
        return current_score

    def _determine_global_engagement(self, results, company, segment) -> EngagementType:
        critical_gaps = sum(1 for r in results.values() if r.score == 3)
        if getattr(company,'funding_and_leader_change_combo',False): return EngagementType.COMBINATION
        if critical_gaps >= 3 or (segment == "GCC" and getattr(company,'years_since_setup',0) <= 1): return EngagementType.MANAGED_SERVICES
        if getattr(company,'has_legacy_infrastructure',False) and getattr(company,'new_leader_mandate',False): return EngagementType.ONE_TIME_PROJECT
        return EngagementType.T_AND_M

    def _resolve_default_engagement(self, key, segment) -> str:
        maps = {
            OfferingKey.DEVOPS_DEVSECOPS: {"GCC":"Managed Service","Enterprise":"Managed Service"},
            OfferingKey.CLOUD_ENGINEERING: {"_default":"Solution / One Time Project"},
            OfferingKey.OBSERVABILITY_SRE: {"GCC":"Managed Service","SAAS_ISV":"Product"},
            OfferingKey.DATA_ENGINEERING: {"_default":"Managed Service"},
            OfferingKey.ENTERPRISE_AI: {"Enterprise":"Managed Service", "_default":"T&M — Time & Material"},
            OfferingKey.PLATFORM_SECURITY: {"_default":"Managed Service"}
        }
        if key in [OfferingKey.CLOUD_ENGINEERING, OfferingKey.DATA_ENGINEERING, OfferingKey.PLATFORM_SECURITY]: return maps[key]["_default"]
        return maps[key].get(segment, "Managed Service")

    def _generate_evidence_chain(self, key, score, signals, displacements) -> Dict[str, str]:
        labels = {
            OfferingKey.DEVOPS_DEVSECOPS:  "DevOps & DevSecOps",
            OfferingKey.CLOUD_ENGINEERING: "Cloud Engineering & Migration",
            OfferingKey.OBSERVABILITY_SRE: "Observability & SRE",
            OfferingKey.DATA_ENGINEERING:  "Data Engineering",
            OfferingKey.ENTERPRISE_AI:     "Enterprise AI Engineering",
            OfferingKey.PLATFORM_SECURITY: "Platform Security Management",
        }
        products = {
            OfferingKey.DEVOPS_DEVSECOPS:  "BuildPiper IDP Layer",
            OfferingKey.CLOUD_ENGINEERING: "OpsTree Cloud Migration Framework",
            OfferingKey.OBSERVABILITY_SRE: "REMS / Olly Observability Suite",
            OfferingKey.DATA_ENGINEERING:  "OpsTree Core Data Pipeline",
            OfferingKey.ENTERPRISE_AI:     "OpsTree GenAI Scale Architecture",
            OfferingKey.PLATFORM_SECURITY: "OpsTree Secure-by-Design Architecture",
        }
        unique_signals = list(set(signals))
        found = (f'Detected: {", ".join(unique_signals)}' if unique_signals else 'Absence of modern tooling')
        if displacements: found += f' | Displacement Hook: {", ".join(displacements)}'
        return {
            "finding":        found,
            "implication":    f"Fit weight validation confirms localized infrastructure friction under {labels[key]} domain vectors.",
            "recommendation": f"Initiate active positioning strategy targeting {labels[key]} deployment gaps.",
            "product":        products[key],
        }
