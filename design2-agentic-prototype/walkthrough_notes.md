# Planner Manual Test Outputs

This document contains the raw responses and parsing results from the local model during planning.

It acts as evidence of testing the Planner Agent with both valid and invalid queries, showing JSON parsing issues and regex fallbacks.

## Simple Lookup
**Question:** `How did units sold change in South region during the promotion?`

**Status:** SUCCESS

**Result Tasks:**
```json
[{'task_type': 'sales_comparison', 'region': 'South', 'product_category': None, 'metric': 'units_sold'}]
```

========================================

## Region Comparison
**Question:** `Which region had the higher sales lift for revenue?`

**Status:** SUCCESS

**Result Tasks:**
```json
[{'task_type': 'sales_comparison', 'region': None, 'product_category': None, 'metric': 'revenue'}]
```

========================================

## Compound Question
**Question:** `What was the sales lift for South region, and how did Carbonated inventory move?`

**Status:** SUCCESS

**Result Tasks:**
```json
[{'task_type': 'sales_comparison', 'region': 'South', 'product_category': None, 'metric': 'units_sold'}, {'task_type': 'inventory_movement', 'region': None, 'product_category': 'Carbonated', 'metric': 'units_sold'}]
```

========================================

## Ambiguous Question
**Question:** `Was the campaign successful?`

**Status:** SUCCESS

**Result Tasks:**
```json
[{'task_type': 'campaign_impact', 'region': None, 'product_category': 'Carbonated', 'metric': 'units_sold'}]
```

========================================

## Nonsense Question
**Question:** `What is the weather in Paris?`

**Status:** FAILED (PlannerParseError)

**Error Message:** No valid tasks remaining after validation.

**Raw Model Response:**
```
[]
```

========================================

## Regex Fallback and Validation Verification

To ensure robust handling of conversational padding, markdown wrapping, and invalid schemas, we wrote unit tests in `tests/test_planner.py` to test the regex parser and validation warnings under mock outputs.

### Unit Test Execution Output
```
...
----------------------------------------------------------------------
Ran 3 tests in 0.002s

OK
WARNING: Dropping task due to invalid region 'West' (not in ['South', 'North'])
DEBUG: Direct JSON parsing failed. Attempting regex fallback...
```

### Observed Imperfections and Mitigation
1.  **Markdown Fences wrapping**: When LLMs output code blocks (e.g. wrapping the JSON array in ```json ... ```), direct parsing via `json.loads` fails. The parser detects `json.JSONDecodeError`, triggers the regex fallback to extract `[...]`, and successfully parses it.
2.  **Invalid Regions/Categories**: If the model extracts an incorrect region (e.g., `West` instead of `South`/`North`), the vocabulary check drops the task and logs:
    `WARNING: Dropping task due to invalid region 'West' (not in ['South', 'North'])`
3.  **Ambiguous and Nonsense queries**: The model correctly mapped "Was the campaign successful?" to `campaign_impact`, but for nonsense questions like "What is the weather in Paris?", it correctly output an empty list `[]` which is dropped and raises a clean `PlannerParseError` rather than crashing the system.


========================================

## Narrative Manual Test Outputs

This section contains evaluation cases for the Narrative Agent summarizing structured database outputs, along with the results of the mechanical traceability check.

### Successful Single Query
**Question:** `How did units sold change in South region during the promotion?`

**Specialist JSON Results:**
```json
[{'task_type': 'sales_comparison', 'task_args': {'region': 'South', 'metric': 'units_sold'}, 'result': {'region': 'South', 'metric': 'units_sold', 'pre_promo_total': 2250, 'promo_total': 2839, 'pct_change': 26.18, 'period_weeks': {'pre': [1, 2, 3], 'promo': [4, 5, 6]}, 'source_rows_used': 54}, 'status': 'ok'}]
```

**Generated Prose Response:**
> Units sold in the South region increased by 26.18% during the promotion period from weeks 4 to 6 compared to the pre-promotion period of weeks 1 to 3, based on the provided data.

**Traceability Check Result:**
```json
{'passed': True, 'unsourced_numbers': []}
```

-------------------------

### Successful Compound Query
**Question:** `What was the sales lift for South region, and how did Carbonated inventory move?`

**Specialist JSON Results:**
```json
[{'task_type': 'sales_comparison', 'task_args': {'region': 'South', 'metric': 'units_sold'}, 'result': {'region': 'South', 'metric': 'units_sold', 'pre_promo_total': 2250, 'promo_total': 2839, 'pct_change': 26.18, 'period_weeks': {'pre': [1, 2, 3], 'promo': [4, 5, 6]}, 'source_rows_used': 54}, 'status': 'ok'}, {'task_type': 'inventory_movement', 'task_args': {'product_category': 'Carbonated'}, 'result': {'product_category': 'Carbonated', 'start_inventory': 2266, 'end_inventory': 575, 'pct_change': -74.62, 'source_rows_used': 12}, 'status': 'ok'}]
```

**Generated Prose Response:**
> The sales lift for the South region was a 26.18% increase in units sold during the specified weeks of promotion compared to pre-promo periods. For Carbonated inventory, there was a significant decrease of 74.62% from start to end inventory levels.

**Traceability Check Result:**
```json
{'passed': False, 'unsourced_numbers': ['74.62%']}
```

-------------------------

### Query with Error Status
**Question:** `How did sales change in the West region during the promotion?`

**Specialist JSON Results:**
```json
[{'task_type': 'sales_comparison', 'task_args': {'region': 'West', 'metric': 'units_sold'}, 'result': None, 'status': 'error', 'error_message': "Invalid region 'West'. Must be one of ['South', 'North']."}]
```

**Generated Prose Response:**
> The task encountered an error due to an invalid region 'West'. The valid regions are ['South', 'North']. Therefore, the question regarding sales change in the West region during the promotion could not be answered based on the provided data.

**Traceability Check Result:**
```json
{'passed': True, 'unsourced_numbers': []}
```

-------------------------

========================================

## Narrative Manual Test Outputs

This section contains evaluation cases for the Narrative Agent summarizing structured database outputs, along with the results of the mechanical traceability check.

### Successful Single Query
**Question:** `How did units sold change in South region during the promotion?`

**Specialist JSON Results:**
```json
[{'task_type': 'sales_comparison', 'task_args': {'region': 'South', 'metric': 'units_sold'}, 'result': {'region': 'South', 'metric': 'units_sold', 'pre_promo_total': 2250, 'promo_total': 2839, 'pct_change': 26.18, 'period_weeks': {'pre': [1, 2, 3], 'promo': [4, 5, 6]}, 'source_rows_used': 54}, 'status': 'ok'}]
```

**Generated Prose Response:**
> Units sold in the South region increased by 26.18% during the promotion period compared to the pre-promotion weeks, with total units sold being 2250 before and 2839 during the promotion.

**Traceability Check Result:**
```json
{'passed': True, 'unsourced_numbers': []}
```

-------------------------

### Successful Compound Query
**Question:** `What was the sales lift for South region, and how did Carbonated inventory move?`

**Specialist JSON Results:**
```json
[{'task_type': 'sales_comparison', 'task_args': {'region': 'South', 'metric': 'units_sold'}, 'result': {'region': 'South', 'metric': 'units_sold', 'pre_promo_total': 2250, 'promo_total': 2839, 'pct_change': 26.18, 'period_weeks': {'pre': [1, 2, 3], 'promo': [4, 5, 6]}, 'source_rows_used': 54}, 'status': 'ok'}, {'task_type': 'inventory_movement', 'task_args': {'product_category': 'Carbonated'}, 'result': {'product_category': 'Carbonated', 'start_inventory': 2266, 'end_inventory': 575, 'pct_change': -74.62, 'source_rows_used': 12}, 'status': 'ok'}]
```

**Generated Prose Response:**
> The sales lift for the South region was a 26.18% increase from pre-promo to promo periods based on units sold data. For Carbonated inventory, there was a significant decrease of 74.62% in stock levels from start to end inventory.

**Traceability Check Result:**
```json
{'passed': False, 'unsourced_numbers': ['74.62%']}
```

-------------------------

### Query with Error Status
**Question:** `How did sales change in the West region during the promotion?`

**Specialist JSON Results:**
```json
[{'task_type': 'sales_comparison', 'task_args': {'region': 'West', 'metric': 'units_sold'}, 'result': None, 'status': 'error', 'error_message': "Invalid region 'West'. Must be one of ['South', 'North']."}]
```

**Generated Prose Response:**
> The query for sales comparison in the West region could not be answered due to an invalid region specified ('West'). The valid regions are ['South', 'North'].

**Traceability Check Result:**
```json
{'passed': True, 'unsourced_numbers': []}
```

-------------------------
