import sys
import os
import json
import time
from rich.console import Console
from rich.table import Table

# Add project root to Python search path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.orchestrator import answer_question
from agents.planner import did_last_query_use_regex_fallback

def main():
    console = Console()
    
    questions = [
        "How did units sold change in South region during the promotion?",
        "What was the sales comparison for revenue in North region?",
        "Show the inventory movement for Juice category.",
        "What was the inventory movement overall?",
        "Compare North and South regions on units sold.",
        "Compare revenue across South and North regions.",
        "What was the campaign impact on Carbonated?",
        "What was the sales lift for South region, and how did Carbonated inventory move?",
        "Which region had higher revenue lift, and what was the campaign impact on Juice?",
        "How did sales change in the West region during the promotion?"
    ]
    
    console.print("[bold cyan]Starting End-to-End Evaluation Loop (10 Benchmark Questions)...[/bold cyan]\n")
    
    results = []
    
    for idx, q in enumerate(questions):
        console.print(f"[bold yellow]Running Question {idx+1}/10:[/bold yellow] '{q}'")
        
        start_time = time.time()
        
        # answer_question prints stage telemetry to console
        res = answer_question(q)
        
        total_latency = time.time() - start_time
        
        # Read the regex fallback telemetry flag
        regex_fallback_triggered = did_last_query_use_regex_fallback()
        
        # Parse status and traceability
        status = res.get("status", "unknown")
        trace_passed = "N/A"
        trace_flags_raised = False
        
        if status == "ok":
            trace_check = res.get("traceability_check", {})
            trace_passed = "PASSED" if trace_check.get("passed", False) else "FAILED"
            trace_flags_raised = not trace_check.get("passed", False)
            
        record = {
            "index": idx + 1,
            "question": q,
            "status": status,
            "answer": res.get("answer", ""),
            "traceability_check_passed": trace_passed,
            "regex_fallback_triggered": regex_fallback_triggered,
            "total_latency_seconds": round(total_latency, 2),
            "raw_response": res
        }
        results.append(record)
        console.print(f"-> Status: [bold]{status}[/bold] | Latency: {total_latency:.2f}s | Regex Fallback: {regex_fallback_triggered}\n")
        
    # Write raw results to eval_results.json
    results_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'eval_results.json'))
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2)
        
    console.print(f"[bold green]Saved raw results to '{results_path}'[/bold green]\n")
    
    # Calculate aggregates
    total_questions = len(questions)
    ok_count = sum(1 for r in results if r["status"] == "ok")
    plan_fail_count = sum(1 for r in results if r["status"] == "planning_failed")
    sys_err_count = sum(1 for r in results if r["status"] == "system_error")
    trace_fails = sum(1 for r in results if r["traceability_check_passed"] == "FAILED")
    regex_triggers = sum(1 for r in results if r["regex_fallback_triggered"])
    avg_latency = sum(r["total_latency_seconds"] for r in results) / total_questions
    
    # Print rich.table summary
    table = Table(title="Evaluation Loop Summary", show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim", width=4)
    table.add_column("Question", width=45)
    table.add_column("Status", width=15)
    table.add_column("Trace Check", width=12)
    table.add_column("Regex Fallback", width=14)
    table.add_column("Latency (s)", justify="right")
    
    for r in results:
        status_style = "green" if r["status"] == "ok" else "yellow" if r["status"] == "planning_failed" else "red"
        trace_style = "green" if r["traceability_check_passed"] == "PASSED" else "red" if r["traceability_check_passed"] == "FAILED" else "white"
        fallback_str = "[bold red]YES[/bold red]" if r["regex_fallback_triggered"] else "NO"
        
        table.add_row(
            str(r["index"]),
            r["question"],
            f"[{status_style}]{r['status']}[/{status_style}]",
            f"[{trace_style}]{r['traceability_check_passed']}[/{trace_style}]",
            fallback_str,
            f"{r['total_latency_seconds']:.2f}"
        )
        
    console.print(table)
    
    # Print aggregate stats
    console.print("\n[bold cyan]=== AGGREGATE METRICS ===[/bold cyan]")
    console.print(f"Total Questions Evaluated: {total_questions}")
    console.print(f"Successful Executions (ok): [bold green]{ok_count}[/bold green]")
    console.print(f"Handled Failures (planning_failed): [bold yellow]{plan_fail_count}[/bold yellow]")
    console.print(f"System Crashes (system_error): [bold red]{sys_err_count}[/bold red]")
    console.print(f"Traceability Flags Raised: [bold red]{trace_fails}[/bold red]")
    console.print(f"Planner Regex Fallback Triggers: [bold magenta]{regex_triggers}[/bold magenta]")
    console.print(f"Average Total Latency: [bold white]{avg_latency:.2f}s[/bold white]")

if __name__ == '__main__':
    main()
