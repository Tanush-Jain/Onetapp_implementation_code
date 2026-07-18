import csv
import os

def main():
    # Define parameters
    dates = [
        "2026-05-03", "2026-05-10", "2026-05-17", # Weeks 1-3 (baseline)
        "2026-05-24", "2026-05-31", "2026-06-07", # Weeks 4-6 (promotion)
        "2026-06-14", "2026-06-21"                # Weeks 7-8 (post-promotion)
    ]
    regions = ["South", "North"]
    
    # Categories, SKUs, per-unit price, and baseline inventory capacities
    skus_info = {
        "Carbonated": {
            "SKU_C1": {"price": 2.00, "capacity": 1000, "base_South": 120, "base_North": 100},
            "SKU_C2": {"price": 2.50, "capacity": 800,  "base_South": 90,  "base_North": 80},
            "SKU_C3": {"price": 1.50, "capacity": 600,  "base_South": 70,  "base_North": 60}
        },
        "Juice": {
            "SKU_J1": {"price": 4.00, "capacity": 500,  "base_South": 60,  "base_North": 50},
            "SKU_J2": {"price": 3.50, "capacity": 400,  "base_South": 50,  "base_North": 40},
            "SKU_J3": {"price": 3.00, "capacity": 300,  "base_South": 40,  "base_North": 30}
        },
        "Water": {
            "SKU_W1": {"price": 1.00, "capacity": 1500, "base_South": 180, "base_North": 150},
            "SKU_W2": {"price": 1.20, "capacity": 700,  "base_South": 80,  "base_North": 70},
            "SKU_W3": {"price": 1.80, "capacity": 500,  "base_South": 60,  "base_North": 50}
        }
    }
    
    # Inventory capacity multiplier patterns across the 8 weeks
    # Drops during promotion (weeks 4-6) and recovers in weeks 7-8
    inventory_multipliers = [
        0.90, 0.88, 0.85,  # Weeks 1-3
        0.60, 0.40, 0.25,  # Weeks 4-6 (promo inventory draw-down)
        0.75, 0.85         # Weeks 7-8 (recovery)
    ]
    
    rows = []
    
    for w_idx, date in enumerate(dates):
        # Weeks 4, 5, 6 are index 3, 4, 5 (1-based weeks 4, 5, 6)
        promo_flag = 1 if w_idx in [3, 4, 5] else 0
        inv_multiplier = inventory_multipliers[w_idx]
        
        for region in regions:
            # South promotion lift is ~25% (we use 1.25)
            # North promotion lift is ~7% (we use 1.07)
            lift = 1.25 if region == "South" else 1.07
            
            for category, skus in skus_info.items():
                for sku, info in skus.items():
                    price = info["price"]
                    capacity = info["capacity"]
                    
                    # Determine baseline units sold
                    base_units = info["base_South"] if region == "South" else info["base_North"]
                    
                    # Apply lift if promotion is active
                    if promo_flag == 1:
                        units_sold = round(base_units * lift)
                    else:
                        units_sold = base_units
                        
                    # Add a bit of natural variation based on week index to make the data realistic
                    # but keep it completely deterministic and simple.
                    # Weekly variation: +0%, +2%, -2%, +0%, etc.
                    variation_percent = [0, 0.02, -0.02, 0.01, -0.01, 0.03, -0.03, 0.01][w_idx]
                    units_sold = round(units_sold * (1 + variation_percent))
                    
                    # Calculate revenue
                    revenue = round(units_sold * price, 2)
                    
                    # Calculate inventory level: capacity * multiplier - units_sold
                    # ensure it doesn't go below 0
                    inventory = max(0, round(capacity * inv_multiplier) - units_sold)
                    
                    rows.append({
                        "date": date,
                        "region": region,
                        "product_category": category,
                        "sku": sku,
                        "units_sold": units_sold,
                        "revenue": revenue,
                        "promotion_flag": promo_flag,
                        "inventory_level": inventory
                    })
                    
    # Write to CSV
    csv_file = os.path.join(os.path.dirname(__file__), "beverages_mock.csv")
    headers = ["date", "region", "product_category", "sku", "units_sold", "revenue", "promotion_flag", "inventory_level"]
    
    with open(csv_file, mode="w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Successfully generated {len(rows)} rows of mock data in '{csv_file}'.")

if __name__ == "__main__":
    main()
