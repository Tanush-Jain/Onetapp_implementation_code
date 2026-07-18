# Databricks notebook source
# MAGIC %md
# MAGIC # Design 2 — Multi-Agent FMCG Assistant (Databricks)
# MAGIC This notebook implements the structured multi-agent prototype for FMCG promotion, sales, and inventory analytics using Spark SQL and the Databricks Foundation Model API.

# COMMAND ----------

# MAGIC %pip install ollama pydantic

# COMMAND ----------

# Mock Databricks globals for local IDE linting/type-checking
try:
    dbutils  # type: ignore
except NameError:
    class MockDbUtils:
        class Widgets:
            def text(self, name: str, default: str, label: str): pass
            def get(self, name: str) -> str: return ""
        widgets = Widgets()
        class Library:
            def restartPython(self): pass
        library = Library()
    dbutils = MockDbUtils()

try:
    spark  # type: ignore
except NameError:
    class MockRow(dict):
        def __getitem__(self, key):
            if isinstance(key, int):
                return list(self.values())[key]
            return super().__getitem__(key)

    class MockSpark:
        class MockRead:
            def option(self, key: str, value): return self
            def csv(self, path: str): return self
            def createOrReplaceTempView(self, name: str): pass
        read = MockRead()
        class SqlResult:
            def collect(self): 
                return [MockRow({"pre_promo": 0, "promo": 0, "row_count": 0, "start_inv": 0, "end_inv": 0, "cnt": 0})]
        def sql(self, query: str, args: Optional[dict] = None): return self.SqlResult()
    spark = MockSpark()

try:
    display  # type: ignore
except NameError:
    def display(df): pass

dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.text("question", "", "Ask a question")

# COMMAND ----------

# Data layer (Spark SQL)
# NOTE: Please configure the catalog, schema, and volume names to point to your beverages_mock.csv
try:
    df = spark.read.option("header", True).option("inferSchema", True).csv("/Volumes/<catalog>/<schema>/<volume>/beverages_mock.csv")
    df.createOrReplaceTempView("sales_inventory")
except Exception as e:
    print("Warning: Unity Catalog volume path not configured. Registering mock data will fail until configured.")

from typing import Optional

def get_sales_comparison(region: str, metric: str = "units_sold") -> dict:
    # Validation
    valid_regions = [r[0] for r in spark.sql("SELECT DISTINCT region FROM sales_inventory").collect()]
    if region not in valid_regions:
        raise ValueError(f"Invalid region '{region}'. Must be one of {valid_regions}.")
    
    valid_metrics = ["units_sold", "revenue"]
    if metric not in valid_metrics:
        raise ValueError(f"Invalid metric '{metric}'. Must be one of {valid_metrics}.")
    
    # Column names cannot be parameterized, so we interpolate after explicit allowlist validation
    query = f"""
    SELECT 
        SUM(CASE WHEN week IN (1, 2, 3) THEN {metric} ELSE 0 END) as pre_promo,
        SUM(CASE WHEN week IN (4, 5, 6) THEN {metric} ELSE 0 END) as promo,
        COUNT(*) as row_count
    FROM sales_inventory
    WHERE region = :region AND week IN (1, 2, 3, 4, 5, 6)
    """
    row = spark.sql(query, args={"region": region}).collect()[0]
    
    pre_promo = row["pre_promo"] if row["pre_promo"] is not None else 0.0
    promo = row["promo"] if row["promo"] is not None else 0.0
    source_rows_used = row["row_count"] if row["row_count"] is not None else 0
    
    if metric == "units_sold":
        pre_promo_total = int(pre_promo)
        promo_total = int(promo)
    else:
        pre_promo_total = round(float(pre_promo), 2)
        promo_total = round(float(promo), 2)
        
    pct_change = ((promo_total - pre_promo_total) / pre_promo_total) * 100 if pre_promo_total != 0 else 0.0
    pct_change = round(pct_change, 2)
    
    return {
        "region": region,
        "metric": metric,
        "pre_promo_total": pre_promo_total,
        "promo_total": promo_total,
        "pct_change": pct_change,
        "period_weeks": {
            "pre": [1, 2, 3],
            "promo": [4, 5, 6]
        },
        "source_rows_used": source_rows_used
    }

def get_inventory_movement(product_category: Optional[str] = None) -> dict:
    valid_categories = [c[0] for c in spark.sql("SELECT DISTINCT product_category FROM sales_inventory").collect()]
    if product_category is not None and product_category not in valid_categories:
        raise ValueError(f"Invalid product category '{product_category}'. Must be one of {valid_categories}.")
        
    if product_category is not None:
        query = """
        SELECT 
            SUM(CASE WHEN week = 4 THEN inventory_level ELSE 0 END) as start_inv,
            SUM(CASE WHEN week = 6 THEN inventory_level ELSE 0 END) as end_inv,
            COUNT(*) as row_count
        FROM sales_inventory
        WHERE product_category = :category AND week IN (4, 6)
        """
        row = spark.sql(query, args={"category": product_category}).collect()[0]
        
        start_inventory = row["start_inv"] if row["start_inv"] is not None else 0
        end_inventory = row["end_inv"] if row["end_inv"] is not None else 0
        source_rows_used = row["row_count"] if row["row_count"] is not None else 0
        
        pct_change = ((end_inventory - start_inventory) / start_inventory) * 100 if start_inventory != 0 else 0.0
        pct_change = round(pct_change, 2)
        
        return {
            "product_category": product_category,
            "start_inventory": start_inventory,
            "end_inventory": end_inventory,
            "pct_change": pct_change,
            "source_rows_used": source_rows_used
        }
    else:
        categories_res = {}
        source_rows_total = 0
        for cat in valid_categories:
            res = get_inventory_movement(product_category=cat)
            categories_res[cat] = {
                "start_inventory": res["start_inventory"],
                "end_inventory": res["end_inventory"],
                "pct_change": res["pct_change"]
            }
            source_rows_total += res["source_rows_used"]
            
        query = """
        SELECT 
            SUM(CASE WHEN week = 4 THEN inventory_level ELSE 0 END) as start_inv,
            SUM(CASE WHEN week = 6 THEN inventory_level ELSE 0 END) as end_inv
        FROM sales_inventory
        WHERE week IN (4, 6)
        """
        row = spark.sql(query).collect()[0]
        total_start = row["start_inv"] if row["start_inv"] is not None else 0
        total_end = row["end_inv"] if row["end_inv"] is not None else 0
        total_pct = ((total_end - total_start) / total_start) * 100 if total_start != 0 else 0.0
        total_pct = round(total_pct, 2)
        
        return {
            "categories": categories_res,
            "total": {
                "start_inventory": total_start,
                "end_inventory": total_end,
                "pct_change": total_pct
            },
            "source_rows_used": source_rows_total
        }

def compare_regions(metric: str = "units_sold") -> dict:
    valid_metrics = ["units_sold", "revenue"]
    if metric not in valid_metrics:
        raise ValueError(f"Invalid metric '{metric}'. Must be one of {valid_metrics}.")
        
    south_res = get_sales_comparison(region="South", metric=metric)
    north_res = get_sales_comparison(region="North", metric=metric)
    
    if south_res["pct_change"] > north_res["pct_change"]:
        higher_lift = "South"
    elif north_res["pct_change"] > south_res["pct_change"]:
        higher_lift = "North"
    else:
        higher_lift = "Tie"
        
    return {
        "metric": metric,
        "South": south_res,
        "North": north_res,
        "which_region_higher_lift": higher_lift,
        "source_rows_used": south_res["source_rows_used"] + north_res["source_rows_used"]
    }

def get_campaign_impact(product_category: str) -> dict:
    valid_categories = [c[0] for c in spark.sql("SELECT DISTINCT product_category FROM sales_inventory").collect()]
    if product_category not in valid_categories:
        raise ValueError(f"Invalid product category '{product_category}'. Must be one of {valid_categories}.")
        
    sales_lift = {}
    for region in ["South", "North"]:
        query = """
        SELECT 
            SUM(CASE WHEN week IN (1, 2, 3) THEN units_sold ELSE 0 END) as pre_promo,
            SUM(CASE WHEN week IN (4, 5, 6) THEN units_sold ELSE 0 END) as promo
        FROM sales_inventory
        WHERE product_category = :category AND region = :region AND week IN (1, 2, 3, 4, 5, 6)
        """
        row = spark.sql(query, args={"category": product_category, "region": region}).collect()[0]
        pre_promo = row["pre_promo"] if row["pre_promo"] is not None else 0
        promo = row["promo"] if row["promo"] is not None else 0
        
        pct_change = ((promo - pre_promo) / pre_promo) * 100 if pre_promo != 0 else 0.0
        pct_change = round(pct_change, 2)
        
        sales_lift[region] = {
            "pre_promo_total_units": pre_promo,
            "promo_total_units": promo,
            "pct_change": pct_change
        }
        
    inv_res = get_inventory_movement(product_category=product_category)
    
    row_count_row = spark.sql("SELECT COUNT(*) as cnt FROM sales_inventory WHERE product_category = :category", args={"category": product_category}).collect()[0]
    source_rows_used = row_count_row["cnt"]
    
    return {
        "product_category": product_category,
        "sales_lift": sales_lift,
        "inventory_movement": {
            "start_inventory": inv_res["start_inventory"],
            "end_inventory": inv_res["end_inventory"],
            "pct_change": inv_res["pct_change"]
        },
        "source_rows_used": source_rows_used
    }

# COMMAND ----------

# Agent Logic (Planner + Narrative)
import re
import json
from pydantic import BaseModel, Field
from typing import Optional, List, Literal

class Task(BaseModel):
    task_type: Literal["sales_comparison", "inventory_movement", "region_comparison", "campaign_impact"]
    region: Optional[str] = None
    product_category: Optional[str] = None
    metric: Optional[str] = "units_sold"

# ==========================================
# OPTION_MARKER: LLM Call target configuration.
# We provide Option A (Ollama) and Option B (Databricks FM API)
# ==========================================

# -- CHOICE: Option B (Databricks Foundation Model API via OpenAI client) is the active choice
# as it requires no cluster init script configurations and works out-of-the-box.
# Modify endpoint_name below as appropriate for your workspace.

def call_local_model(prompt: str, temperature: float = 0.0) -> str:
    # Option B: Databricks Foundation Model API / model serving endpoint
    try:
        # Databricks Foundation Model APIs can be accessed directly via MLflow Deployments or OpenAI client
        # We use mlflow.deployments for simplicity
        import mlflow.deployments  # type: ignore
        client = mlflow.deployments.get_deployclient("databricks")
        response = client.predict(
            endpoint="databricks-meta-llama-3-1-70b-instruct",
            inputs={"messages": [{"role": "user", "content": prompt}], "temperature": temperature, "max_tokens": 512}
        )
        return response["choices"][0]["message"]["content"]
    except Exception as e:
        # Fallback Option A: Local Ollama on cluster
        try:
            import ollama
            response = ollama.chat(
                model="qwen2.5:3b",
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": temperature}
            )
            return response['message']['content']
        except Exception as inner_e:
            raise RuntimeError(f"Failed to query LLM (MLflow endpoint & local Ollama fail). MLflow error: {e}. Ollama error: {inner_e}")

# Ported plan() and synthesize() prompts and logic
def plan(question: str) -> List[Task]:
    system_instructions = (
        "You are a structured query planner for an FMCG promotions and sales dataset. "
        "Your job is to translate a business question into a JSON list of query tasks. "
        "Do NOT answer the question itself. Do NOT write any conversational prose.\n\n"
        "You must only output a JSON array of task objects matching this JSON Schema:\n"
        "[\n"
        "  {\n"
        "    \"task_type\": \"sales_comparison\" | \"inventory_movement\" | \"region_comparison\" | \"campaign_impact\",\n"
        "    \"region\": \"South\" | \"North\" | null,\n"
        "    \"product_category\": \"Carbonated\" | \"Juice\" | \"Water\" | null,\n"
        "    \"metric\": \"units_sold\" | \"revenue\" | null\n"
        "  }\n"
        "]\n\n"
        "Constraints:\n"
        "- region must be exactly 'South' or 'North'. If invalid or West/East, leave region as null (the specialist will handle validation error).\n"
        "- product_category must be exactly 'Carbonated', 'Juice', or 'Water'.\n"
        "- metric must be exactly 'units_sold' or 'revenue'. Default is 'units_sold'.\n"
        "- Output ONLY the raw JSON array. No markdown code blocks (e.g. ```json), no markdown formatting, no conversational text."
    )
    
    prompt = f"{system_instructions}\n\nQuestion: {question}\nJSON Output:"
    raw_output = call_local_model(prompt, temperature=0.0).strip()
    
    # Attempt direct JSON parse
    try:
        clean_output = raw_output
        if clean_output.startswith("```"):
            clean_output = re.sub(r"^```(?:json)?\n", "", clean_output)
            clean_output = re.sub(r"\n```$", "", clean_output)
        data = json.loads(clean_output.strip())
        if not isinstance(data, list):
            raise ValueError("Output is not a list")
        tasks = [Task(**item) for item in data]
        return tasks
    except Exception as e:
        # Regex Fallback
        try:
            match = re.search(r"\[\s*\{.*\}\s*\]", raw_output, re.DOTALL)
            if match:
                fallback_data = json.loads(match.group(0))
                tasks = [Task(**item) for item in fallback_data]
                return tasks
            raise ValueError("No JSON array found in output via regex")
        except Exception as fallback_err:
            raise ValueError(f"Failed to parse model plan. Error: {fallback_err}. Raw output was: {raw_output}")

def execute_specialist(task: Task) -> dict:
    task_args = {}
    try:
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
            
        return {"task_type": task.task_type, "task_args": task_args, "result": result, "status": "ok"}
    except Exception as e:
        return {"task_type": task.task_type, "task_args": task_args, "result": None, "status": "error", "error_message": str(e)}

def execute_all(tasks: List[Task]) -> List[dict]:
    return [execute_specialist(t) for t in tasks]

def traceability_check(prose_answer: str, specialist_results: List[dict]) -> dict:
    prose_numbers = re.findall(r"-?\d+(?:\.\d+)?", prose_answer)
    floats_in_prose = []
    for num_str in prose_numbers:
        try:
            floats_in_prose.append(float(num_str))
        except ValueError:
            pass
            
    def extract_numbers_from_dict(d) -> List[float]:
        nums = []
        if isinstance(d, dict):
            for k, v in d.items():
                if k in ["pre_promo_total", "promo_total", "pct_change", "start_inventory", 
                          "end_inventory", "total_pct", "pre_promo_total_units", "promo_total_units", 
                          "source_rows_used"]:
                    if isinstance(v, (int, float)):
                          nums.append(float(v))
                elif isinstance(v, (dict, list)):
                    nums.extend(extract_numbers_from_dict(v))
        elif isinstance(d, list):
            for item in d:
                nums.extend(extract_numbers_from_dict(item))
        return nums
        
    database_numbers = extract_numbers_from_dict(specialist_results)
    database_abs_numbers = {abs(num) for num in database_numbers}
    
    unsourced_numbers = []
    for p_num in floats_in_prose:
        if p_num in [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]:
            continue
        if abs(p_num) not in database_abs_numbers:
            unsourced_numbers.append(str(p_num))
            
    return {
        "passed": len(unsourced_numbers) == 0,
        "unsourced_numbers": list(set(unsourced_numbers))
    }

def synthesize(question: str, specialist_results: List[dict]) -> dict:
    system_instructions = (
        "You are a narrative FMCG analyst. Synthesize a response for the user's question.\n"
        "Rules:\n"
        "1. Write a 2-4 sentence summary using ONLY the numbers present in the JSON results provided.\n"
        "2. Do NOT perform any additional calculations or estimations. State every number exactly as it is in the data.\n"
        "3. If a task has status='error', explicitly mention that the query failed.\n"
        "4. Keep the summary traceably accurate and brief."
    )
    
    prompt = (
        f"{system_instructions}\n\n"
        f"Question: {question}\n\n"
        f"JSON Data:\n{json.dumps(specialist_results, indent=2)}\n\n"
        f"Prose Answer:"
    )
    
    answer = call_local_model(prompt, temperature=0.0).strip()
    check_result = traceability_check(answer, specialist_results)
    
    return {
        "answer": answer,
        "traceability_check": check_result
    }

# COMMAND ----------

# Orchestration + widget read
import time
import pandas as pd

question = dbutils.widgets.get("question").strip()

if question == "":
    print("Please enter a question in the widget at the top of the notebook to run the analysis.")
else:
    print(f"Running analysis for question: '{question}'")
    
    # 1. Planning
    t0 = time.time()
    try:
        tasks = plan(question)
        plan_status = "success"
    except Exception as e:
        plan_status = "failed"
        tasks = []
    plan_time = time.time() - t0
    
    if plan_status == "failed":
        res_df = pd.DataFrame([{
            "question": question,
            "status": "planning_failed",
            "answer": "I couldn't understand this question well enough to build an analysis plan.",
            "traceability_passed": False,
            "planner_seconds": round(plan_time, 2),
            "specialist_seconds": 0.0,
            "narrative_seconds": 0.0
        }])
        display(res_df)
    else:
        # 2. Execution
        t0 = time.time()
        specialist_results = execute_all(tasks)
        exec_time = time.time() - t0
        
        # 3. Narration
        t0 = time.time()
        narrative_output = synthesize(question, specialist_results)
        narrate_time = time.time() - t0
        
        res_df = pd.DataFrame([{
            "question": question,
            "status": "ok",
            "answer": narrative_output["answer"],
            "traceability_passed": narrative_output["traceability_check"]["passed"],
            "planner_seconds": round(plan_time, 2),
            "specialist_seconds": round(exec_time, 2),
            "narrative_seconds": round(narrate_time, 2)
        }])
        display(res_df)

# COMMAND ----------

# Evaluation loop
import time
import pandas as pd

eval_questions = [
    "How did units sold change in South region during the promotion?",
    "How did revenue change in North region during the promotion?",
    "Which region had the higher sales lift for revenue?",
    "Which region had the higher sales lift for units sold?",
    "How did Carbonated inventory move during the promotion?",
    "How did Juice inventory move during the promotion?",
    "What was the campaign impact for Water?",
    "What was the campaign impact for Juice?",
    "What was the sales lift for South region, and how did Carbonated inventory move?",
    "How did sales change in the West region during the promotion?"
]

results = []
print("Starting Databricks notebook evaluation loop against serving endpoint...")

for q in eval_questions:
    print(f"Running: '{q}'")
    
    t_start = time.time()
    
    # 1. Planning
    t0 = time.time()
    try:
        tasks = plan(q)
        plan_time = time.time() - t0
        
        # 2. Execution
        t0 = time.time()
        specialist_results = execute_all(tasks)
        exec_time = time.time() - t0
        
        # 3. Narration
        t0 = time.time()
        narrative_output = synthesize(q, specialist_results)
        narrate_time = time.time() - t0
        
        results.append({
            "question": q,
            "status": "ok",
            "answer": narrative_output["answer"],
            "traceability_passed": narrative_output["traceability_check"]["passed"],
            "planner_seconds": round(plan_time, 2),
            "specialist_seconds": round(exec_time, 2),
            "narrative_seconds": round(narrate_time, 2)
        })
    except Exception as e:
        plan_time = time.time() - t_start
        results.append({
            "question": q,
            "status": "planning_failed",
            "answer": "I couldn't understand this question well enough to build an analysis plan.",
            "traceability_passed": False,
            "planner_seconds": round(plan_time, 2),
            "specialist_seconds": 0.0,
            "narrative_seconds": 0.0
        })

eval_df = pd.DataFrame(results)
display(eval_df)
