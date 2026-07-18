import pandas as pd
import os

def main():
    csv_path = os.path.join(os.path.dirname(__file__), "beverages_mock.csv")
    
    # Read the data
    df = pd.read_csv(csv_path)
    
    # Print the first 15 rows
    print("=== FIRST 15 ROWS OF MOCK DATA ===")
    print(df.head(15).to_string(index=False))
    print("\n" + "="*50 + "\n")
    
    # Groupby summary
    print("=== GROUPBY SUMMARY (REGION X PROMOTION_FLAG) ===")
    summary = df.groupby(['region', 'promotion_flag'])['units_sold'].sum().reset_index()
    print(summary.to_string(index=False))
    print("\n" + "="*50 + "\n")
    
    # Calculate lifts
    for region in ["North", "South"]:
        promo_0 = summary[(summary['region'] == region) & (summary['promotion_flag'] == 0)]['units_sold'].values[0]
        promo_1 = summary[(summary['region'] == region) & (summary['promotion_flag'] == 1)]['units_sold'].values[0]
        
        # Note: promotion_flag = 0 has 5 weeks of data (weeks 1-3, 7-8).
        # promotion_flag = 1 has 3 weeks of data (weeks 4-6).
        # To get the average weekly units sold:
        avg_weekly_0 = promo_0 / 5.0
        avg_weekly_1 = promo_1 / 3.0
        
        lift_percent = ((avg_weekly_1 - avg_weekly_0) / avg_weekly_0) * 100
        print(f"{region} Region:")
        print(f"  Avg Weekly Units Sold (No Promo): {avg_weekly_0:.2f}")
        print(f"  Avg Weekly Units Sold (Promo):    {avg_weekly_1:.2f}")
        print(f"  Calculated Promotion Lift:        {lift_percent:.2f}%")
        print()

if __name__ == "__main__":
    main()
