import re
import json
import sys
from typing import Literal, Optional, List
from pydantic import BaseModel, Field
import ollama
from ollama import Client

class Task(BaseModel):
    task_type: Literal["sales_comparison", "inventory_movement", "region_comparison", "campaign_impact"]
    region: Optional[str] = None
    product_category: Optional[str] = None
    metric: Optional[str] = "units_sold"

class PlannerParseError(Exception):
    """Exception raised when the planner cannot parse the model's output into tasks."""
    def __init__(self, message: str, raw_output: Optional[str] = None):
        super().__init__(message)
        self.raw_output = raw_output

def _get_active_model(client: Client) -> str:
    """Helper to detect available local model with a fallback to nemotron-mini."""
    primary_model = "qwen2.5:3b"
    fallback_model = "nemotron-mini:latest"
    try:
        model_list = client.list()
        available_models = []
        if hasattr(model_list, 'models'):
            available_models = [m.model for m in model_list.models if hasattr(m, 'model')]
        elif isinstance(model_list, dict):
            available_models = [m.get('model') for m in model_list.get('models', []) if isinstance(m, dict)]
            
        if primary_model in available_models:
            return primary_model
        if fallback_model in available_models:
            print(f"WARNING: model '{primary_model}' is not pulled locally. Falling back to '{fallback_model}'.")
            return fallback_model
    except Exception:
        pass
    return primary_model

_last_query_used_regex_fallback = False

def did_last_query_use_regex_fallback() -> bool:
    global _last_query_used_regex_fallback
    return _last_query_used_regex_fallback

def plan(question: str) -> List[Task]:
    """
    Translates a natural language question into a list of structured Tasks.
    Does NOT answer the question itself.
    """
    global _last_query_used_regex_fallback
    _last_query_used_regex_fallback = False
    client = Client(timeout=120.0)
    model = _get_active_model(client)
    
    # Construct system instructions and prompt
    prompt = f"""You are a database query planner for a beverages sales database.
Your job is to translate a user's question into a list of structured database query tasks.
Do NOT answer the question. Do NOT do any math. ONLY return a JSON list of tasks.

VALID REGIONS: "South", "North" (case-sensitive)
VALID PRODUCT CATEGORIES: "Carbonated", "Juice", "Water" (case-sensitive)
VALID METRICS: "units_sold", "revenue" (case-sensitive)

TASK TYPES and their arguments:
1. sales_comparison:
   - region (required: "South" or "North")
   - metric (optional: "units_sold" or "revenue", defaults to "units_sold")
2. inventory_movement:
   - product_category (optional: "Carbonated", "Juice", "Water", defaults to null)
3. region_comparison:
   - metric (optional: "units_sold" or "revenue", defaults to "units_sold")
4. campaign_impact:
   - product_category (required: "Carbonated", "Juice", "Water")

OUTPUT FORMAT:
Output ONLY a JSON array of task objects. Do not include markdown formatting (like ```json), HTML tags, or any explanatory text.

Each task object must conform to this schema:
{{
  "task_type": "sales_comparison" | "inventory_movement" | "region_comparison" | "campaign_impact",
  "region": null | "South" | "North",
  "product_category": null | "Carbonated" | "Juice" | "Water",
  "metric": "units_sold" | "revenue"
}}

Worked Examples:

Example 1:
Question: "How did units sold change in South region during the promotion?"
Output:
[
  {{"task_type": "sales_comparison", "region": "South", "product_category": null, "metric": "units_sold"}}
]

Example 2:
Question: "What was the sales lift for South region, and how did Carbonated inventory move?"
Output:
[
  {{"task_type": "sales_comparison", "region": "South", "product_category": null, "metric": "units_sold"}},
  {{"task_type": "inventory_movement", "region": null, "product_category": "Carbonated", "metric": "units_sold"}}
]

User Question: "{question}"
Output:
"""

    try:
        response = client.generate(
            model=model,
            prompt=prompt,
            options={"temperature": 0.0}
        )
        raw_output = response.get("response", "").strip()
    except Exception as e:
        raise PlannerParseError(f"Ollama API call failed: {e}")

    # Parse response
    parsed_json = None
    
    # 1. Try direct json.loads
    try:
        parsed_json = json.loads(raw_output)
    except json.JSONDecodeError:
        _last_query_used_regex_fallback = True
        print("DEBUG: Direct JSON parsing failed. Attempting regex fallback...")
        # 2. Regex fallback: search for the first [...] block
        match = re.search(r"(\[.*\])", raw_output, re.DOTALL)
        if match:
            extracted_json = match.group(1)
            try:
                parsed_json = json.loads(extracted_json)
            except json.JSONDecodeError as jde:
                raise PlannerParseError(
                    f"Regex matched a block but it was not valid JSON. Error: {jde}",
                    raw_output=raw_output
                )
        else:
            raise PlannerParseError(
                "Failed to parse model output directly, and no JSON array block [...] was found.",
                raw_output=raw_output
            )
            
    if not isinstance(parsed_json, list):
        raise PlannerParseError(
            f"Model output did not resolve to a JSON list. Found: {type(parsed_json)}",
            raw_output=raw_output
        )

    # Validate tasks
    validated_tasks = []
    for task_dict in parsed_json:
        if not isinstance(task_dict, dict):
            print(f"WARNING: Dropping invalid task item (not a dictionary): {task_dict}")
            continue
            
        region = task_dict.get("region")
        category = task_dict.get("product_category")
        metric = task_dict.get("metric", "units_sold")
        
        # Validation checks against vocabulary
        # Drop with warning if region is not valid
        if region is not None and region not in ["South", "North"]:
            print(f"WARNING: Dropping task due to invalid region '{region}' (not in ['South', 'North'])")
            continue
            
        # Drop with warning if category is not valid
        if category is not None and category not in ["Carbonated", "Juice", "Water"]:
            print(f"WARNING: Dropping task due to invalid category '{category}' (not in ['Carbonated', 'Juice', 'Water'])")
            continue
            
        # Drop with warning if metric is not valid
        if metric is not None and metric not in ["units_sold", "revenue"]:
            print(f"WARNING: Dropping task due to invalid metric '{metric}' (not in ['units_sold', 'revenue'])")
            continue

        try:
            task_obj = Task(**task_dict)
            validated_tasks.append(task_obj)
        except Exception as e:
            print(f"WARNING: Dropping task due to validation error: {e}. Task data: {task_dict}")
            continue

    if not validated_tasks:
        raise PlannerParseError(
            "No valid tasks remaining after validation.",
            raw_output=raw_output
        )
        
    return validated_tasks
