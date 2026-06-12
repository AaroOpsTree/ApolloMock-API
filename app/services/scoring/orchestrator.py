from app.services.scoring.offering_fit import OfferingFitEvaluator
from app.services.scoring.signals      import SignalGravityEvaluator
from app.core.enums                    import PriorityBand
from collections import namedtuple

class MasterPriorityOrchestrator:
    def __init__(self):
        self.fit_evaluator    = OfferingFitEvaluator()
        self.signal_evaluator = SignalGravityEvaluator()

    def process_account_score(self, company_dict: dict, metadata: dict) -> dict:
        CompanyStruct = namedtuple('Company', company_dict.keys())
        company = CompanyStruct(**company_dict)

        fit_output    = self.fit_evaluator.evaluate_portfolio(company)
        signal_output = self.signal_evaluator.execute_evaluation(company, metadata)

        anchor_score = fit_output.primary_fit_score
        sig_points   = signal_output.total_signal_score

        total_score = (anchor_score * 3) + sig_points
        total_score = max(min(total_score, 21), 0)

        all_ones = all(res.score == 1 for res in fit_output.all_offerings.values())
        
        if all_ones:              band = PriorityBand.WATCH
        elif total_score >= 15:   band = PriorityBand.HIGH
        elif total_score >= 9:    band = PriorityBand.MEDIUM
        else:                     band = PriorityBand.LOW

        primary_result = fit_output.all_offerings[fit_output.primary_offering]
        return {
            "domain":           getattr(company, 'domain', ''),
            "priority_score":   total_score,
            "priority_band":    band.value,
            "primary_entry":    fit_output.primary_offering.value,
            "engagement_model": fit_output.engagement_model.value,
            "evidence_chain":   primary_result.evidence_chain,
            "active_signals":   signal_output.active_identifiers,
        }
