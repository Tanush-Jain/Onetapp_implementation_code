import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt

# Add project root to Python search path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from core.orchestrator import answer_question

def main():
    console = Console()
    
    welcome_text = Text()
    welcome_text.append("Welcome to the Beverages Sales & Promotions Agent Prototype!\n", style="bold green")
    welcome_text.append("This local prototype uses Ollama (qwen2.5:3b) to answer business questions.\n\n", style="italic")
    welcome_text.append("Example questions you can try:\n", style="bold yellow")
    welcome_text.append("1. How did units sold change in South region during the promotion?\n", style="cyan")
    welcome_text.append("2. Which region had the higher sales lift for revenue?\n", style="cyan")
    welcome_text.append("3. What was the sales lift for South region, and how did Carbonated inventory move?\n", style="cyan")
    welcome_text.append("4. How did sales change in the West region during the promotion? (Test invalid inputs)\n", style="cyan")
    
    console.print(Panel(welcome_text, title="FMCG Agentic Prototype", expand=False))
    
    # Loop handles explicit "quit" commands, plus EOF/interrupt as a safety net for piped/non-interactive usage (e.g. CI smoke-testing)
    while True:
        try:
            try:
                # Get user input
                question = Prompt.ask("\n[bold green]Ask a question[/bold green] (or '[bold red]quit[/bold red]')")
            except (EOFError, KeyboardInterrupt):
                console.print("\n[bold yellow]Exiting agent loop. Goodbye![/bold yellow]\n")
                break
            
            # Normalize exit check
            normalized_q = question.strip().lower()
            if normalized_q in ["quit", "exit"]:
                console.print("\n[bold yellow]Exiting agent loop. Goodbye![/bold yellow]\n")
                break
                
            if not question.strip():
                continue
                
            console.print(f"\n[bold blue]Running analysis for question:[/bold blue] '{question}'")
            
            # Answer question
            response = answer_question(question, console=console)
            
            # Print results
            status = response.get("status")
            
            if status == "ok":
                # Print Answer
                console.print(Panel(response.get("answer", ""), title="Answer Summary", border_style="green"))
                
                # Print Traceability Check
                trace = response.get("traceability_check", {})
                passed = trace.get("passed", False)
                unsourced = trace.get("unsourced_numbers", [])
                
                trace_text = Text()
                if passed:
                    trace_text.append("PASSED: All numbers in the summary are mechanically sourced from query results.", style="bold green")
                else:
                    trace_text.append("FAILED: Found numbers in the prose that could not be matched with query results.", style="bold red")
                    if unsourced:
                        trace_text.append(f"\nUnsourced values: {unsourced}", style="red")
                        
                console.print(Panel(trace_text, title="Mechanical Traceability Check", border_style="green" if passed else "red"))
                
            elif status == "planning_failed":
                console.print(Panel(response.get("answer", ""), title="Planning Failed", border_style="yellow"))
                console.print(f"[yellow]Details:[/yellow] {response.get('raw_error', '')}")
                
            else:  # system_error
                console.print(Panel(response.get("answer", ""), title="System Error", border_style="red"))
                console.print(f"[red]Details:[/red] {response.get('error_message', '')}")
                
        except Exception as e:
            console.print(f"\n[bold red]An unexpected error occurred in REPL: {e}[/bold red]")

if __name__ == "__main__":
    main()
