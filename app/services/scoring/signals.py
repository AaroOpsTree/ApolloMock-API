from dataclasses import dataclass
from typing import List
from datetime import datetime, timezone

@dataclass
class SignalScoreOutput:
    total_signal_score: int
    active_identifiers: List[str]

class SignalGravityEvaluator:
    def execute_evaluation(self, company, metadata: dict) -> SignalScoreOutput:
        score = 0
        active_identifiers = []

        if metadata.get("days_since_funding", 999) <= 90:
            score += 3; active_identifiers.append("HIGH_GRAVITY_FUNDING_3M")
        if metadata.get("days_since_tech_leader_hire", 999) <= 90:
            score += 3; active_identifiers.append("HIGH_GRAVITY_CTO_90D")
        if metadata.get("drhp_filed_or_ipo_imminent", False):
            score += 3; active_identifiers.append("HIGH_GRAVITY_IPO_6M")
        if getattr(company, 'segment', '') == "GCC" and metadata.get("years_since_gcc_announcement", 99) <= 1:
            score += 3; active_identifiers.append("HIGH_GRAVITY_GCC_YEAR_1")

        if 90 < metadata.get("days_since_funding", 999) <= 180:
            score += 2; active_identifiers.append("MID_GRAVITY_FUNDING_6M")
        if 90 < metadata.get("days_since_tech_leader_hire", 999) <= 180:
            score += 2; active_identifiers.append("MID_GRAVITY_CTO_6M")
        if metadata.get("active_tech_job_postings_count", 0) >= 3:
            score += 2; active_identifiers.append("MID_GRAVITY_MASS_HIRING")
        if metadata.get("upcoming_compliance_deadline_6m", False):
            score += 2; active_identifiers.append("MID_GRAVITY_COMPLIANCE_DEADLINE")
        if any(kw in str(getattr(company, 'tech_stack', [])).lower() for kw in ["aws partner","google gemini enterprise"]):
            score += 2; active_identifiers.append("MID_GRAVITY_CLOUD_PARTNERSHIP")

        if 1 <= metadata.get("active_tech_job_postings_count", 0) <= 2:
            score += 1; active_identifiers.append("LOW_GRAVITY_ISOLATED_HIRING")
        if self._evaluate_calendar_pressure(getattr(company, 'industry', '')):
            score += 1; active_identifiers.append("LOW_GRAVITY_CALENDAR_PRESSURE")
        if any(kw in str(getattr(company, 'tech_stack', [])).lower() for kw in ["launchdarkly","split.io","canary"]):
            score += 1; active_identifiers.append("LOW_GRAVITY_HIGH_VELOCITY_ENGINE")
        if len(getattr(company, 'tech_stack', []) or []) >= 20:
            score += 1; active_identifiers.append("LOW_GRAVITY_COMPLEX_TECH_DENSITY")
        if metadata.get("has_active_engineering_blog_or_oss", False):
            score += 1; active_identifiers.append("LOW_GRAVITY_ENG_MATURITY")

        final_score = min(score, 12)
        return SignalScoreOutput(
            total_signal_score=final_score,
            active_identifiers=active_identifiers,
        )

    def _evaluate_calendar_pressure(self, industry: str) -> bool:
        current_month = datetime.now(timezone.utc).month
        ind = (industry or "").lower()
        if any(x in ind for x in ["retail","e-commerce","d2c"]) and current_month in [10, 11]:
            return True
        if current_month in [3, 6, 9, 12]:
            return True
        return False
