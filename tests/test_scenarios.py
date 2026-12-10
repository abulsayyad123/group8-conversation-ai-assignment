import unittest
from tools.evaluate import CASES, run_batch


class AcceptanceTests(unittest.TestCase):
    def test_written_scenarios(self):
        for result in run_batch(CASES):
            with self.subTest(case=result["id"]):
                self.assertTrue(result["passed"], result)
