import sys
import os

# Add project root to python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.planner import Task
from core.data_access import (
    get_sales_comparison,
    get_inventory_movement,
    compare_regions,
    get_campaign_impact
)

def execute(task: Task) -> dict:
    """
    Executes a single task by mapping it to the appropriate data access function.
    Catches any exception and wraps the result in a labeled success/error envelope.
    """
    task_args = {}
    try:
        # Determine arguments and invoke mapping
        if task.task_type == "sales_comparison":
            if task.region is None:
                raise ValueError("Region is required for sales_comparison task.")
            task_args = {"region": task.region}
            if task.metric:
                task_args["metric"] = task.metric
            result = get_sales_comparison(**task_args)
            
        elif task.task_type == "inventory_movement":
            task_args = {"product_category": task.product_category}
            result = get_inventory_movement(**task_args)
            
        elif task.task_type == "region_comparison":
            task_args = {}
            if task.metric:
                task_args["metric"] = task.metric
            result = compare_regions(**task_args)
            
        elif task.task_type == "campaign_impact":
            if task.product_category is None:
                raise ValueError("Product category is required for campaign_impact task.")
            task_args = {"product_category": task.product_category}
            result = get_campaign_impact(**task_args)
            
        else:
            raise ValueError(f"Unknown task type: '{task.task_type}'")
            
        return {
            "task_type": task.task_type,
            "task_args": task_args,
            "result": result,
            "status": "ok"
        }
        
    except Exception as e:
        return {
            "task_type": task.task_type,
            "task_args": task_args if task_args else {"region": task.region, "product_category": task.product_category, "metric": task.metric},
            "result": None,
            "status": "error",
            "error_message": str(e)
        }

def execute_all(tasks: list[Task]) -> list[dict]:
    """
    Sequentially executes a list of tasks and returns their success/error envelopes.
    """
    results = []
    for task in tasks:
        results.append(execute(task))
    return results
