import unittest
from refilldesk.domain import Prescription, assess


class PolicyTests(unittest.TestCase):
    def assess(self, balance=1, flag=False, ready=("Central", "Riverside"), keep=False):
        record = Prescription("RX-1001", balance, flag, ready)
        return assess(record, "Central", keep_pickup=keep)

    def test_available(self):
        self.assertEqual(self.assess().path, "refill")

    def test_manual_flag_has_precedence(self):
        self.assertEqual(self.assess(balance=0, flag=True).reason, "manual_check")

    def test_zero_balance_and_no_ready_desk(self):
        self.assertEqual(self.assess(balance=0, ready=()).reason, "no_refills")
        self.assertEqual(self.assess(ready=()).reason, "no_pickup_ready")

    def test_unavailable_preference_branches_on_choice(self):
        self.assertEqual(self.assess(ready=("Riverside",)).path, "choose")
        outcome = self.assess(ready=("Riverside",), keep=True)
        self.assertEqual((outcome.path, outcome.reason), ("review", "pickup_unavailable"))
