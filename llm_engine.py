import json
import os
import requests
import datetime
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
MODEL = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"

OUR_OFFERINGS = """
We provide specialized engineering services and products. Our specific offerings are:
1. Cloud & DevSecOps (Product: BuildPiper)
2. AI Led SRE & Observability (Product: REMS / Olly)
3. AI Led App Modernization
4. Data Engineering (Product: Governance layer, data quality and AI readiness framework)
5. Enterprise AI
"""

SCORING_CRITERIA = """
Follow these EXACT deterministic rules to score the company based ONLY on the provided JSON data. Do not guess or hallucinate.

1. Layer 1 - Offering Fit Score (1-3 for each offering):
   Score 3 when (strongest OpsTree fit):
   - Cloud & DevSecOps: Jenkins, Bamboo, GoCD, manual deployments detected. No IDP present. Large engineering team with fragmented CI-CD. Compliance pressure due to industry.
     (Also: Retail lacking Kubernetes/k8s OR GCC in first 2 years)
   - AI Led SRE & Observability: No observability tooling or only basic Nagios/Zabbix. Production systems at scale with no unified monitoring. High uptime criticality.
     (Also: Gaming/Digital Native lacking Observability OR BFSI lacking datadog/dynatrace/splunk)
   - AI Led App Modernization: Java EE, WebSphere, .NET Framework, COBOL, Oracle legacy, mainframe detected. On-premise signals. Monolithic architecture. Modernisation stated as a board priority.
   - Data Engineering: MySQL or PostgreSQL only. No data warehouse, no pipeline tooling. High data volume given company size and industry. No central data platform.
     (Also: Healthcare lacking airflow/dbt)
   - Enterprise AI: Data infrastructure present but no AI tooling detected. AI is a stated board priority. Clear use cases identified but no execution yet.
   Score 2: Moderate fit. Some signals present but problem partially addressed.
   Score 1: Weak fit. Problem largely solved or company not ready for this offering.

2. Layer 3 - Negative Signals & Displacement (Subtract 1 from fit score, min 1):
   - Harness or Backstage -> -1 to Cloud & DevSecOps fit score
   - Dynatrace or Splunk ITSI -> -1 to AI Led SRE & Observability fit score
   - Snowflake + dbt + Databricks together -> -1 to Data Engineering fit score
   - Azure OpenAI or Vertex AI in production -> -1 to Enterprise AI fit score

   The Primary Offering is the one with the highest Final Fit Score (after any -1 deductions). The Primary Offering Fit Score MUST be 1, 2, or 3.

3. Layer 2 - Total Signal Score (0-12):
   Evaluate these signals in the company data:
   High Gravity (+3 points each):
   - Funding round - last 3 months
   - New CTO / CIO / CDO hired - last 90 days
   - DRHP filed or IPO within 6 months
   - GCC announced or first year of setup
   Medium Gravity (+2 points each):
   - Funding round - 3 to 6 months ago
   - New tech leader - 3 to 6 months in
   - Active hiring for 3 or more tech roles simultaneously (Look in employee_metrics where departments functions = 'engineering' and 'new' >= 3)
   - Regulatory deadline - DPDP, RBI, SEBI - next 6 months
   - AWS or Google Gemini partnership announced
   Low Gravity (+1 point each):
   - Active hiring for 1 to 2 specific roles (Look in employee_metrics where departments functions = 'engineering' and 'new' is 1 or 2)
   - Calendar signal - festive season, quarter end, peak season (Retail in Oct/Nov, or any industry in Mar, Jun, Sep, Dec)
   - High release velocity - feature flags, canary tooling detected (Launchdarkly, split.io)
   - High tech density - 20+ tools in stack
   - Engineering blog or open source contributions

   Sum the points for all matched signals. Cap the Total Signal Score at a maximum of 12.

4. Priority Score (0-21):
   - Math MUST be exactly: (Primary Offering Fit Score * 3) + Total Signal Score.

5. Priority Band:
   - HIGH: Priority Score >= 15
   - MEDIUM: Priority Score >= 9 AND < 15
   - LOW: Priority Score < 9
   - WATCH: If Primary Offering Fit Score is exactly 1 on all offerings.

6. Engagement Model & Segment Mapping:
   - Determine Segment: If estimated_num_employees >= 1000, it's 'Large Enterprise'. If 'gcc' is in name or segment, it's 'GCC'. Otherwise if industry includes 'information technology' or 'software', it's 'SAAS_ISV'.
   - Determine Engagement Model: 
     - If >=3 critical gaps (Fit score 3): 'Managed Service'
     - If Cloud DevSecOps or Data Engineering default: 'T&M — Time & Material' (unless GCC/Enterprise -> Managed Service)
     - If AI Led SRE: 'Managed Service' (unless SAAS_ISV -> 'Product')
     - Use your best judgment based on the segment and primary offering to pick from: 'Managed Service', 'Solution / One Time Project', 'T&M — Time & Material', 'Product', 'Combination'.
"""

def generate_prompt(company_data):
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")
    current_month = datetime.datetime.now().month
    
    prompt = f"""
You are a highly strictly-typed rule engine.
Your task is to evaluate a potential prospect company and score them based EXACTLY on the hardcoded Scoring Criteria below.
DO NOT use outside knowledge. DO NOT hallucinate web search data. Base your entire output strictly on the provided JSON Company Data.

Today's Date is: {current_date} (Month: {current_month}). Use this for date math and calendar signals.

Here are Our Offerings:
{OUR_OFFERINGS}

Here is the Company Data from our database:
{json.dumps(company_data, indent=2)}

Here are the Scoring Criteria:
{SCORING_CRITERIA}

Return your assessment EXCLUSIVELY as a JSON object with the following structure. Do not include any markdown formatting like ```json or any other text outside the JSON object:
{{
  "company_name": "string",
  "step_1_offering_fit_analysis": "string (Identify the best fit offering, assign base score 1-3, and explicitly state if any -1 displacement applies)",
  "step_2_signal_analysis": "string (List the exact gravity signals found and their point values, then sum them up)",
  "step_3_math_calculation": "string (Show the exact math: (Fit Score * 3) + Signal Score = Priority Score)",
  "recommended_offering": "string (Exact name of the primary offering)",
  "recommended_product": "string (Exact name of the product to pitch)",
  "engagement_model": "string (Exact engagement model mapped)",
  "scores": {{
    "primary_offering_fit_score": number (1-3, must match step 1),
    "total_signal_score": number (0-12, must match step 2)
  }},
  "priority_score": number (Must exactly match step 3),
  "priority_band": "string (HIGH, MEDIUM, LOW, or WATCH based on strict rules)"
}}
"""
    return prompt

def score_company_with_llm(company_data):
    if not OPENROUTER_API_KEY:
        print("Error: OPENROUTER_API_KEY environment variable is not set.")
        print("Please add it to your .env file.")
        return None

    prompt = generate_prompt(company_data)
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "http://localhost:3000",
        "X-Title": "Apollo Mock Lead Scorer",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "temperature": 0.0,
        "top_p": 0.1,
        "messages": [
            {"role": "system", "content": "You are a helpful AI assistant that outputs strictly valid JSON. Do not wrap the JSON in backticks."},
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"}
    }

    try:
        print(f"Sending request to OpenRouter using model: {MODEL}...")
        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
        
        result_json = response.json()
        
        if "error" in result_json:
            print(f"OpenRouter API Error: {result_json['error']}")
            return None
            
        choices = result_json.get("choices", [])
        if not choices:
            print(f"No choices returned from OpenRouter. Raw response: {result_json}")
            return None
            
        content = choices[0].get("message", {}).get("content")
        
        if content is None:
            print("Warning: The model returned an empty response (content is None).")
            print("This usually happens when the free-tier model is overloaded, rate-limited, or blocked.")
            return None
        
        try:
            parsed_content = json.loads(content)
            return parsed_content
        except json.JSONDecodeError:
            print("Warning: The model did not return valid JSON. Raw output:")
            print(content)
            return content

    except requests.exceptions.RequestException as e:
        print(f"API Request failed: {e}")
        if e.response is not None:
            print(f"Response: {e.response.text}")
        return None

def main():
    fixture_path = os.path.join("fixtures", "complete.json")
    
    try:
        with open(fixture_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading {fixture_path}: {e}")
        return

    if "organization" in data:
        organizations = [data["organization"]]
    else:
        organizations = data.get("organizations", [])
        
    for idx, org in enumerate(organizations):
        print(f"Loaded company data for: {org.get('name', 'Unknown')}")
        result = score_company_with_llm(org)
        
        if result:
            print("\n--- LLM Scoring Result ---")
            if isinstance(result, dict):
                print(json.dumps(result, indent=2))
            else:
                print(result)
                
            output_path = "llm_scoring_results.json"
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2)
            print(f"\nResult saved to {output_path}")

if __name__ == "__main__":
    main()
