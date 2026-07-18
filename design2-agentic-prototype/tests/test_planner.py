import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Add project root to python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.planner import plan, PlannerParseError, Task

class TestPlanner(unittest.TestCase):

    @patch('agents.planner.Client')
    def test_plan_with_markdown_fences(self, mock_client_class):
        # Mock client response with markdown JSON fences and preamble
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        
        # Simulating model response that has markdown fences
        mock_client.generate.return_value = {
            "response": "Here is the requested plan:\n```json\n[\n  {\"task_type\": \"sales_comparison\", \"region\": \"South\", \"product_category\": null, \"metric\": \"units_sold\"}\n]\n```\nHope this helps!"
        }
        
        # This should trigger the regex fallback and succeed
        tasks = plan("How did sales go in the South?")
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].task_type, "sales_comparison")
        self.assertEqual(tasks[0].region, "South")

    @patch('agents.planner.Client')
    def test_plan_with_invalid_vocabulary_drop(self, mock_client_class):
        # Mock client response returning one valid task and one invalid region task
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        
        mock_client.generate.return_value = {
            "response": """[
                {"task_type": "sales_comparison", "region": "South", "product_category": null, "metric": "units_sold"},
                {"task_type": "sales_comparison", "region": "West", "product_category": null, "metric": "units_sold"}
            ]"""
        }
        
        # West should be dropped, but South should succeed
        tasks = plan("Compare South and West sales.")
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].region, "South")

    @patch('agents.planner.Client')
    def test_plan_nonsense_fails(self, mock_client_class):
        # Mock client returning empty list or text
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        mock_client.generate.return_value = {
            "response": "[]"
        }
        
        with self.assertRaises(PlannerParseError):
            plan("weather in Paris")

if __name__ == '__main__':
    unittest.main()
