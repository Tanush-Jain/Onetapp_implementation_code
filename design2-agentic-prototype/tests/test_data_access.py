import unittest
import sys
import os

# Add project root to Python search path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.data_access import (
    get_sales_comparison,
    get_inventory_movement,
    compare_regions,
    get_campaign_impact
)

class TestDataAccess(unittest.TestCase):
    
    def test_get_sales_comparison_valid(self):
        # Valid region & default metric (units_sold)
        res = get_sales_comparison(region="South")
        self.assertEqual(res["region"], "South")
        self.assertEqual(res["metric"], "units_sold")
        self.assertIn("pre_promo_total", res)
        self.assertIn("promo_total", res)
        self.assertIn("pct_change", res)
        self.assertGreater(res["source_rows_used"], 0)
        
        # Valid region & metric (revenue)
        res_rev = get_sales_comparison(region="North", metric="revenue")
        self.assertEqual(res_rev["region"], "North")
        self.assertEqual(res_rev["metric"], "revenue")
        self.assertIsInstance(res_rev["pre_promo_total"], float)
        self.assertIsInstance(res_rev["promo_total"], float)

    def test_get_sales_comparison_invalid(self):
        # Invalid region raises ValueError
        with self.assertRaises(ValueError):
            get_sales_comparison(region="East")
        
        # Invalid metric raises ValueError
        with self.assertRaises(ValueError):
            get_sales_comparison(region="South", metric="inventory_level")

    def test_get_inventory_movement_valid_category(self):
        res = get_inventory_movement(product_category="Juice")
        self.assertEqual(res["product_category"], "Juice")
        self.assertIn("start_inventory", res)
        self.assertIn("end_inventory", res)
        self.assertIn("pct_change", res)
        self.assertGreater(res["source_rows_used"], 0)

    def test_get_inventory_movement_valid_none(self):
        res = get_inventory_movement(product_category=None)
        self.assertIn("categories", res)
        self.assertIn("total", res)
        self.assertIn("Juice", res["categories"])
        self.assertIn("Carbonated", res["categories"])
        self.assertIn("Water", res["categories"])
        self.assertGreater(res["source_rows_used"], 0)

    def test_get_inventory_movement_invalid(self):
        # Invalid category raises ValueError
        with self.assertRaises(ValueError):
            get_inventory_movement(product_category="Soda")

    def test_compare_regions_valid(self):
        res = compare_regions(metric="units_sold")
        self.assertEqual(res["metric"], "units_sold")
        self.assertIn("South", res)
        self.assertIn("North", res)
        # In our mock data, South has ~26.7% lift and North has ~8.7% lift, so South should be higher
        self.assertEqual(res["which_region_higher_lift"], "South")
        self.assertGreater(res["source_rows_used"], 0)

    def test_compare_regions_invalid(self):
        with self.assertRaises(ValueError):
            compare_regions(metric="units")

    def test_get_campaign_impact_valid(self):
        res = get_campaign_impact(product_category="Water")
        self.assertEqual(res["product_category"], "Water")
        self.assertIn("sales_lift", res)
        self.assertIn("South", res["sales_lift"])
        self.assertIn("North", res["sales_lift"])
        self.assertIn("inventory_movement", res)
        self.assertGreater(res["source_rows_used"], 0)

    def test_get_campaign_impact_invalid(self):
        with self.assertRaises(ValueError):
            get_campaign_impact(product_category="Coffee")

if __name__ == '__main__':
    unittest.main()
