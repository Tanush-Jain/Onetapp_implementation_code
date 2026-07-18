import sys
import os

# Add project root to python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.planner import plan, PlannerParseError

def main():
    questions = [
        ("Simple Lookup", "How did units sold change in South region during the promotion?"),
        ("Region Comparison", "Which region had the higher sales lift for revenue?"),
        ("Compound Question", "What was the sales lift for South region, and how did Carbonated inventory move?"),
        ("Ambiguous Question", "Was the campaign successful?"),
        ("Nonsense Question", "What is the weather in Paris?")
    ]
    
    output_lines = []
    output_lines.append("# Planner Manual Test Outputs\n")
    output_lines.append("This document contains the raw responses and parsing results from the local model during planning.\n")
    output_lines.append("It acts as evidence of testing the Planner Agent with both valid and invalid queries, showing JSON parsing issues and regex fallbacks.\n")
    
    for category, q in questions:
        print(f"Testing: {category} -> '{q}'")
        output_lines.append(f"## {category}")
        output_lines.append(f"**Question:** `{q}`\n")
        
        try:
            tasks = plan(q)
            output_lines.append("**Status:** SUCCESS\n")
            output_lines.append("**Result Tasks:**")
            output_lines.append("```json")
            tasks_list = [t.model_dump() for t in tasks]
            output_lines.append(repr(tasks_list))
            output_lines.append("```")
        except PlannerParseError as e:
            output_lines.append("**Status:** FAILED (PlannerParseError)\n")
            output_lines.append(f"**Error Message:** {e}\n")
            if e.raw_output:
                output_lines.append("**Raw Model Response:**")
                output_lines.append("```")
                output_lines.append(e.raw_output)
                output_lines.append("```")
        except Exception as e:
            output_lines.append("**Status:** CRASHED\n")
            output_lines.append(f"**Error:** {e}\n")
            
        output_lines.append("\n" + "="*40 + "\n")
        print("Done.")

    output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'walkthrough_notes.md'))
    with open(output_path, 'w') as f:
        f.write('\n'.join(output_lines))
        
    print(f"Outputs successfully written to {output_path}")

if __name__ == '__main__':
    main()
