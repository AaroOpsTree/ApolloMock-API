# Scoring Gap Analysis

## 1. Missing Coverage (High Impact)
Offerings that are present in the GTM decks but completely missing from the scoring engines:
- **Enterprise Cloud Security (Wazuh)**: There is no dedicated scoring or tracking for cloud security posture management.
- **Professional Services & Retainers**: Staff augmentation, niche squads, and white-label delivery for SIs are major revenue drivers but absent from offering and engagement models.
- **Generative Business Intelligence**: Business observability and fraud intelligence are not tracked.

## 2. Weak Coverage (Medium Impact)
- **CI/CD Tooling**: Deterministic engine only looks for Jenkins/Bamboo/GoCD for a 3 score. It misses fragmented modern stacks (GitLab, GitHub Actions) that BuildPiper also solves.
- **OSS Observability**: The deterministic engine treats any modern observability tool as a solved problem (Score 2). However, REMS is specifically built to sit on top of OSS tools (Prometheus, Loki, Tempo). Having Prometheus should be a 3 for REMS, not a 2.
- **Data Engineering**: Missing data governance, MLOps, Kafka in the deterministic checks.

## 3. Missing Industries (Medium Impact)
- **Telecom, Media & Entertainment**: Not explicitly checked for scale elevations.
- **Government & Public Sector**: Mentioned in the docx, missing in code.

## 4. Missing Signals (Low-Medium Impact)
- **Cost Optimization Signals**: The LLM and deterministic engine don't explicitly look for "FinOps" or "cost reduction" intent, which is a major driver for REMS vs Datadog.
- **SI Partnership Signals**: If a company is an SI (Accenture, HCL), they are a prime target for Professional Services white-labeling, which the engine currently misses.

## 5. Prompt Weaknesses
- The LLM prompt `OUR_OFFERINGS` only lists 5 offerings. It is missing Professional Services and Cloud Security.
- The LLM's explicit instruction set (`SCORING_CRITERIA`) restricts it to only assigning scores based on the old 5 offerings.

## 6. Deterministic Logic Weaknesses
- Taxonomies in `deterministic_engine.py` are hard-coded and limited. E.g., `AI_ENG_TOOLS` misses LLMOps, RAG. `OBS_TOOLS` treats Prometheus the same as Datadog, which breaks the REMS pitch.

## 7. Explainability Weaknesses
- The deterministic engine just returns the final scores and signals, but doesn't explain *why* an offering scored 3 (e.g., "Scored 3 because Jenkins was detected"). Adding explicit reasoning traces to the deterministic engine will help sales reps trust the output.

## Priority Plan:
1. Extract shared knowledge (taxonomies/catalogs) to `shared_knowledge.json`.
2. Add new offerings (Cloud Security, Professional Services) to the core logic.
3. Fix the observability OSS logic for REMS.
4. Enhance explainability in the deterministic engine.
5. Update the LLM prompt to mirror the new shared knowledge and offerings.
