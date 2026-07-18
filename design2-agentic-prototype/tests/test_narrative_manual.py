import sys
import os

# Add project root to python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.planner import Task
from agents.query_specialist import execute_all
from agents.narrative import synthesize

def main():
    test_cases = [
        {
            "name": "Successful Single Query",
            "question": "How did units sold change in South region during the promotion?",
            "tasks": [
                Task(task_type="sales_comparison", region="South", metric="units_sold")
            ]
        },
        {
            "name": "Successful Compound Query",
            "question": "What was the sales lift for South region, and how did Carbonated inventory move?",
            "tasks": [
                Task(task_type="sales_comparison", region="South", metric="units_sold"),
                Task(task_type="inventory_movement", product_category="Carbonated")
            ]
        },
        {
            "name": "Query with Error Status",
            "question": "How did sales change in the West region during the promotion?",
            "tasks": [
                Task(task_type="sales_comparison", region="West", metric="units_sold")
            ]
        }
    ]
    
    output_lines = []
    output_lines.append("\n" + "="*40 + "\n")
    output_lines.append("## Narrative Manual Test Outputs\n")
    output_lines.append("This section contains evaluation cases for the Narrative Agent summarizing structured database outputs, along with the results of the mechanical traceability check.\n")
    
    for case in test_cases:
        name = case["name"]
        q = case["question"]
        tasks = case["tasks"]
        
        assert isinstance(tasks, list)
        assert isinstance(q, str)
        
        print(f"Executing: {name} -> '{q}'")
        
        # 1. Specialist execution
        specialist_results = execute_all(tasks)
        
        # 2. Narrative synthesis
        res = synthesize(q, specialist_results)
        
        # Format output
        output_lines.append(f"### {name}")
        output_lines.append(f"**Question:** `{q}`\n")
        output_lines.append("**Specialist JSON Results:**")
        output_lines.append("```json")
        output_lines.append(repr(specialist_results))
        output_lines.append("```\n")
        output_lines.append("**Generated Prose Response:**")
        output_lines.append(f"> {res['answer']}\n")
        output_lines.append("**Traceability Check Result:**")
        output_lines.append("```json")
        output_lines.append(repr(res["traceability_check"]))
        output_lines.append("```\n")
        output_lines.append("-"*25 + "\n")
        print("Done.")

    output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'walkthrough_notes.md'))
    with open(output_path, 'a') as f:
        f.write('\n'.join(output_lines))
        
    print(f"Outputs successfully appended to {output_path}")

if __name__ == '__main__':
    main()
