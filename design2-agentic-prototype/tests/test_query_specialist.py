import unittest
import sys
import os

# Add project root to Python search path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.planner import Task
from agents.query_specialist import execute, execute_all

class TestQuerySpecialist(unittest.TestCase):
    
    def test_execute_sales_comparison(self):
        task = Task(task_type="sales_comparison", region="South", metric="units_sold")
        envelope = execute(task)
        self.assertEqual(envelope["task_type"], "sales_comparison")
        self.assertEqual(envelope["status"], "ok")
        self.assertEqual(envelope["task_args"], {"region": "South", "metric": "units_sold"})
        self.assertIsNotNone(envelope["result"])
        self.assertEqual(envelope["result"]["region"], "South")

    def test_execute_inventory_movement(self):
        task = Task(task_type="inventory_movement", product_category="Juice")
        envelope = execute(task)
        self.assertEqual(envelope["task_type"], "inventory_movement")
        self.assertEqual(envelope["status"], "ok")
        self.assertEqual(envelope["task_args"], {"product_category": "Juice"})
        self.assertIsNotNone(envelope["result"])
        self.assertEqual(envelope["result"]["product_category"], "Juice")

    def test_execute_region_comparison(self):
        task = Task(task_type="region_comparison", metric="revenue")
        envelope = execute(task)
        self.assertEqual(envelope["task_type"], "region_comparison")
        self.assertEqual(envelope["status"], "ok")
        self.assertEqual(envelope["task_args"], {"metric": "revenue"})
        self.assertIsNotNone(envelope["result"])
        self.assertEqual(envelope["result"]["metric"], "revenue")

    def test_execute_campaign_impact(self):
        task = Task(task_type="campaign_impact", product_category="Water")
        envelope = execute(task)
        self.assertEqual(envelope["task_type"], "campaign_impact")
        self.assertEqual(envelope["status"], "ok")
        self.assertEqual(envelope["task_args"], {"product_category": "Water"})
        self.assertIsNotNone(envelope["result"])
        self.assertEqual(envelope["result"]["product_category"], "Water")

    def test_execute_invalid_task_fails_safely(self):
        # Pass an invalid region which will raise ValueError inside get_sales_comparison
        task = Task(task_type="sales_comparison", region="East", metric="units_sold")
        envelope = execute(task)
        self.assertEqual(envelope["task_type"], "sales_comparison")
        self.assertEqual(envelope["status"], "error")
        self.assertIsNone(envelope["result"])
        self.assertIn("error_message", envelope)
        self.assertTrue(len(envelope["error_message"]) > 0)

    def test_execute_all_batch(self):
        tasks = [
            Task(task_type="sales_comparison", region="South", metric="units_sold"),
            Task(task_type="inventory_movement", product_category="Juice")
        ]
        envelopes = execute_all(tasks)
        self.assertEqual(len(envelopes), 2)
        self.assertEqual(envelopes[0]["status"], "ok")
        self.assertEqual(envelopes[1]["status"], "ok")

if __name__ == '__main__':
    unittest.main()
