import time
import traceback
import sys
import os
from typing import Optional

# Add project root to Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from rich.console import Console
from agents.planner import plan, PlannerParseError
from agents.query_specialist import execute_all
from agents.narrative import synthesize

def answer_question(question: str, console: Optional[Console] = None) -> dict:
    """
    Orchestrates the entire question answering pipeline:
    1. Planning: parse question into database tasks
    2. Execution: run query tasks and output structured JSON envelopes
    3. Narration: synthesize prose with verification checks
    """
    try:
        # 1. Planning Stage
        print(f"\n--- Stage 1: Planning ---")
        start_time = time.time()
        try:
            if console is not None:
                with console.status("[bold cyan]Planner thinking... (qwen2.5:3b)[/bold cyan]"):
                    tasks = plan(question)
            else:
                tasks = plan(question)
            plan_duration = time.time() - start_time
            print(f"Planning completed in {plan_duration:.2f} seconds. Tasks generated: {len(tasks)}")
        except PlannerParseError as e:
            plan_duration = time.time() - start_time
            print(f"Planning failed in {plan_duration:.2f} seconds.")
            return {
                "question": question,
                "answer": "I couldn't understand this question well enough to build an analysis plan.",
                "status": "planning_failed",
                "raw_error": str(e)
            }
            
        # 2. Execution Stage
        print(f"\n--- Stage 2: Execution ---")
        start_time = time.time()
        if console is not None:
            with console.status("[bold yellow]Query specialist computing...[/bold yellow]"):
                specialist_results = execute_all(tasks)
        else:
            specialist_results = execute_all(tasks)
        exec_duration = time.time() - start_time
        print(f"Execution completed in {exec_duration:.2f} seconds.")
        
        # 3. Narration Stage
        print(f"\n--- Stage 3: Narration ---")
        start_time = time.time()
        if console is not None:
            with console.status("[bold cyan]Narrative agent synthesizing... (qwen2.5:3b)[/bold cyan]"):
                narrative_output = synthesize(question, specialist_results)
        else:
            narrative_output = synthesize(question, specialist_results)
        narrate_duration = time.time() - start_time
        print(f"Narration completed in {narrate_duration:.2f} seconds.")
        
        print(f"\nTotal Pipeline Time: {plan_duration + exec_duration + narrate_duration:.2f}s")
        
        return {
            "question": question,
            "status": "ok",
            **narrative_output
        }
        
    except Exception as e:
        print("\n!!! CRITICAL UNHANDLED ERROR IN PIPELINE !!!", file=sys.stderr)
        traceback.print_exc()
        return {
            "question": question,
            "answer": "An unexpected error occurred during execution.",
            "status": "system_error",
            "error_message": str(e)
        }
