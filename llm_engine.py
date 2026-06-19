import json
import os
import requests
import datetime
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
MODEL = "nvidia/nemotron-nano-12b-v2-vl:free"

def load_shared_knowledge():
    sk_path = os.path.join(os.path.dirname(__file__), "shared_knowledge.json")
    try:
        with open(sk_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading shared knowledge: {e}")
        return {}

def generate_prompt(company_data, knowledge):
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")
    current_month = str(datetime.datetime.now().month)
    
    prompt_path = os.path.join(os.path.dirname(__file__), "scoring_engine.md")
    try:
        with open(prompt_path, "r", encoding="utf-8") as f:
            base_prompt = f.read()
    except Exception as e:
        print(f"Error loading scoring_engine.md: {e}")
        return ""
        
    # Replace placeholders
    base_prompt = base_prompt.replace("{current_date}", current_date)
    base_prompt = base_prompt.replace("{current_month}", current_month)
    
    # Append company data
    final_prompt = base_prompt + f"\n\nHere is the Company Data from our database to evaluate:\n{json.dumps(company_data, indent=2)}\n"
    
    return final_prompt

def score_company_with_llm(company_data, knowledge):
    if not OPENROUTER_API_KEY:
        print("Error: OPENROUTER_API_KEY environment variable is not set.")
        print("Please add it to your .env file.")
        return None

    prompt = generate_prompt(company_data, knowledge)
    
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
    knowledge = load_shared_knowledge()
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
        result = score_company_with_llm(org, knowledge)
        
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
