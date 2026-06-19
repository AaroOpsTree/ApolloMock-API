import os
import subprocess
import json

def main():
    print("=======================================")
    print("   OpsTree Scoring Engine Runner")
    print("=======================================\n")
    
    print("Running Deterministic Rule Engine...")
    print("---------------------------------------")
    subprocess.run(["python", "deterministic_engine.py"])
    print("\n")
    
    print("Running LLM Engine...")
    print("---------------------------------------")
    subprocess.run(["python", "llm_engine.py"])
    print("\n")
    
    print("=======================================")
    print("Both engines have completed successfully.")
    print("Check scoring_results.json (Deterministic) and llm_scoring_results.json (LLM).")
    print("=======================================")

if __name__ == "__main__":
    main()
