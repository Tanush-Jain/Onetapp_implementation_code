import os
import sqlite3
import pandas as pd
from typing import Optional

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "beverages_mock.csv")

# Module-level connection cache
_conn: Optional[sqlite3.Connection] = None

def _get_connection() -> sqlite3.Connection:
    """Helper to load CSV data into an in-memory SQLite database once per process."""
    global _conn
    if _conn is None:
        if not os.path.exists(CSV_PATH):
            raise FileNotFoundError(f"CSV file not found at {CSV_PATH}. Make sure to generate the mock dataset first.")
        
        # Load CSV using pandas (one-time load)
        df = pd.read_csv(CSV_PATH)
        
        # Map dates to 1-based week indices (same as original logic)
        unique_dates = sorted(df['date'].unique())
        date_to_week = {date: idx + 1 for idx, date in enumerate(unique_dates)}
        df['week'] = df['date'].map(date_to_week)
        
        # Initialize in-memory SQLite database
        _conn = sqlite3.connect(":memory:")
        
        # Write to sales_inventory table
        df.to_sql("sales_inventory", _conn, index=False, if_exists="replace")
        
    return _conn

def get_sales_comparison(region: str, metric: str = "units_sold") -> dict:
    """
    Returns pre-promotion (weeks 1-3) vs promotion (weeks 4-6) totals and % change for the given region.
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    # Validation via SQL
    cursor.execute("SELECT DISTINCT region FROM sales_inventory")
    valid_regions = [r[0] for r in cursor.fetchall()]
    if region not in valid_regions:
        raise ValueError(f"Invalid region '{region}'. Must be one of {valid_regions}.")
        
    valid_metrics = ["units_sold", "revenue"]
    if metric not in valid_metrics:
        raise ValueError(f"Invalid metric '{metric}'. Must be one of {valid_metrics}.")
        
    # Aggregate using parameterized SQL query (metric is allowlisted, region is parameterized)
    query = f"""
    SELECT 
        SUM(CASE WHEN week IN (1, 2, 3) THEN {metric} ELSE 0 END) as pre_promo,
        SUM(CASE WHEN week IN (4, 5, 6) THEN {metric} ELSE 0 END) as promo,
        COUNT(*) as row_count
    FROM sales_inventory
    WHERE region = ? AND week IN (1, 2, 3, 4, 5, 6)
    """
    cursor.execute(query, (region,))
    row = cursor.fetchone()
    
    pre_promo = row[0] if row[0] is not None else 0.0
    promo = row[1] if row[1] is not None else 0.0
    source_rows_used = row[2] if row[2] is not None else 0
    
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
    """
    Returns inventory_level at start of promo (week 4) vs end of promo (week 6), 
    per category (or all categories if None), plus pct_change.
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    # Validation via SQL
    cursor.execute("SELECT DISTINCT product_category FROM sales_inventory")
    valid_categories = [c[0] for c in cursor.fetchall()]
    if product_category is not None and product_category not in valid_categories:
        raise ValueError(f"Invalid product category '{product_category}'. Must be one of {valid_categories}.")
        
    if product_category is not None:
        # Aggregate using parameterized SQL
        query = """
        SELECT 
            SUM(CASE WHEN week = 4 THEN inventory_level ELSE 0 END) as start_inv,
            SUM(CASE WHEN week = 6 THEN inventory_level ELSE 0 END) as end_inv,
            COUNT(*) as row_count
        FROM sales_inventory
        WHERE product_category = ? AND week IN (4, 6)
        """
        cursor.execute(query, (product_category,))
        row = cursor.fetchone()
        
        start_inventory = int(row[0]) if row[0] is not None else 0
        end_inventory = int(row[1]) if row[1] is not None else 0
        source_rows_used = row[2] if row[2] is not None else 0
        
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
        # All categories breakdown + overall total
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
            
        # Query overall start and end inventory for week 4 and 6 total
        query = """
        SELECT 
            SUM(CASE WHEN week = 4 THEN inventory_level ELSE 0 END) as start_inv,
            SUM(CASE WHEN week = 6 THEN inventory_level ELSE 0 END) as end_inv
        FROM sales_inventory
        WHERE week IN (4, 6)
        """
        cursor.execute(query)
        row = cursor.fetchone()
        
        total_start = int(row[0]) if row[0] is not None else 0
        total_end = int(row[1]) if row[1] is not None else 0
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
    """
    Returns get_sales_comparison() for both South and North side by side, 
    plus a computed "which_region_higher_lift" field.
    """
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
    """
    Combines sales lift (units sold) and inventory movement for one category into a single dict.
    """
    conn = _get_connection()
    cursor = conn.cursor()
    
    # Validation via SQL
    cursor.execute("SELECT DISTINCT product_category FROM sales_inventory")
    valid_categories = [c[0] for c in cursor.fetchall()]
    if product_category not in valid_categories:
        raise ValueError(f"Invalid product category '{product_category}'. Must be one of {valid_categories}.")
        
    sales_lift = {}
    for region in ["South", "North"]:
        query = """
        SELECT 
            SUM(CASE WHEN week IN (1, 2, 3) THEN units_sold ELSE 0 END) as pre_promo,
            SUM(CASE WHEN week IN (4, 5, 6) THEN units_sold ELSE 0 END) as promo
        FROM sales_inventory
        WHERE product_category = ? AND region = ? AND week IN (1, 2, 3, 4, 5, 6)
        """
        cursor.execute(query, (product_category, region))
        row = cursor.fetchone()
        pre_promo = int(row[0]) if row[0] is not None else 0
        promo = int(row[1]) if row[1] is not None else 0
        
        pct_change = ((promo - pre_promo) / pre_promo) * 100 if pre_promo != 0 else 0.0
        pct_change = round(pct_change, 2)
        
        sales_lift[region] = {
            "pre_promo_total_units": pre_promo,
            "promo_total_units": promo,
            "pct_change": pct_change
        }
        
    inv_res = get_inventory_movement(product_category=product_category)
    
    # Provenance count via SQL
    cursor.execute("SELECT COUNT(*) FROM sales_inventory WHERE product_category = ?", (product_category,))
    source_rows_used = cursor.fetchone()[0]
    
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

if __name__ == "__main__":
    # Print out a sample SQL query used in the retrofit
    print("=== FMCG SQL Data Access Layer Prototype ===")
    sample_query = """
    SELECT 
        SUM(CASE WHEN week IN (1, 2, 3) THEN units_sold ELSE 0 END) as pre_promo,
        SUM(CASE WHEN week IN (4, 5, 6) THEN units_sold ELSE 0 END) as promo,
        COUNT(*) as row_count
    FROM sales_inventory
    WHERE region = ? AND week IN (1, 2, 3, 4, 5, 6)
    """
    print(f"Sample SQL executed for get_sales_comparison(region='South', metric='units_sold'):")
    print(sample_query.strip())
    print("\nQuery Parameter: ('South',)")
    
    # Execute it and print result
    res = get_sales_comparison("South", "units_sold")
    print(f"\nResult:\n{res}")
