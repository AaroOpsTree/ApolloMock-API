# Offering to Scoring Mapping

This document maps the offerings and insights extracted from the PowerPoint decks to the logic required in the dual-engine scoring architecture.

## 1. Offering → Deterministic Rules Mapping

### Cloud & DevSecOps (Product: BuildPiper)
- **Target Signals**: Jenkins, Bamboo, GoCD, manual deployments.
- **New Additions needed**: GitHub Actions, GitLab CI, ArgoCD (as existing but maybe fragmented), lack of DORA metrics, presence of monolithic CI/CD.
- **Score Impact**: +3 if fragmented legacy CI/CD; +2 if modern but un-orchestrated.

### AI Led SRE & Observability (Product: REMS/Olly)
- **Target Signals**: Nagios, Zabbix, lack of observability.
- **New Additions needed**: Prometheus, Grafana, Loki, Tempo (open-source stack that REMS sits on top of). High scale but using basic OSS can also be a 3 since REMS adds the AI layer.
- **Score Impact**: +3 if basic OSS stack without an AIOps layer.

### Enterprise Cloud Security (New Offering: Wazuh)
- **Target Signals**: Lack of SAST/SCA/Container scanning, upcoming compliance deadlines, fragmented security tooling.
- **Score Impact**: Needs to be a distinct offering in the fit scores or merged into DevSecOps. Given the dedicated deck, it might warrant its own bucket or a strong modifier for DevSecOps.

### Data Engineering Transformation
- **Target Signals**: Basic DBs (MySQL, Postgres), high data volume, Kafka.
- **New Additions needed**: Data governance gaps, MLOps, LLMOps requirements.

### Professional Services / Staff Augmentation
- **Target Signals**: Mass tech hiring, new tech leader, complex tech density (20+ tools).
- **Score Impact**: This should influence the Engagement Model strongly. If they have complex tech + mass hiring, they might need "Niche Squad Augmentation".

## 2. Industry → Score Impact

- **Telecom**: Massive scale. Elevate Cloud/SRE fit to 3.
- **Healthcare & Pharma**: Strict compliance. Elevate Security and Data Governance fit to 3.
- **Retail**: Peak season pressures. Elevate SRE and Cloud velocity to 3 in Q3/Q4.

## 3. Offering → LLM Reasoning Mapping

The LLM should use the expanded offering catalog to reason about:
- **BuildPiper vs REMS vs Wazuh**: Can distinguish between a company needing a CI/CD orchestrator, an AIOps incident response tool, or a security/compliance platform.
- **Professional Services**: Can detect when a company doesn't need a product, but needs specialized retainer pods (e.g., if they are an SI partner like Accenture or HCL).

## 4. Technology → Score Impact

- **OSS Observability (Prometheus/Loki)** → Strong fit for REMS (Layer over OSS).
- **Security Scanners (SonarQube/Prisma)** → If absent, strong fit for BuildPiper/Wazuh.

## 5. Negative Signals & Displacements

- **Harness / Backstage** → -1 to BuildPiper
- **Datadog / Dynatrace / Splunk** → -1 to REMS (unless cost optimization is a stated goal).
