import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from refilldesk import store
from refilldesk.service import RefillDesk
from tools.evaluate import stored_rows


class ServiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "refill.sqlite"
        self.desk = RefillDesk(self.path)

    def turn(self, text, session="practice"):
        return self.desk.turn(session, text)

    def test_bad_inputs_do_not_create_turns(self):
        for value in (None, 21, "", "  ", "x"*301):
            with self.subTest(value=str(value)[:5]), self.assertRaises(ValueError):
                self.turn(value)
        self.assertEqual(self.desk.view("practice")["history"], [])

    def test_pickup_can_arrive_before_the_id(self):
        self.assertEqual(self.turn("Riverside")["code"], "ask_id")
        self.assertEqual(self.turn("1001")["state"]["pickup"], "Riverside")
        self.assertEqual(self.turn("confirm")["code"], "submitted")

    def test_correction_never_reuses_an_invalid_previous_field(self):
        self.turn("RX-1001 at Central")
        self.turn("actually RX-1001.5")
        self.assertEqual(self.turn("confirm")["code"], "not_ready")
        self.assertFalse(stored_rows(self.desk))
        self.assertEqual(self.turn("RX-1003")["code"], "review_preview")

    def test_switching_ids_keeps_pickup_and_recomputes_the_route(self):
        self.turn("RX-1001 at Central")
        result = self.turn("change to RX-1002 instead")
        self.assertEqual(result["code"], "review_preview")
        self.assertEqual(result["state"]["pickup"], "Central")
        self.assertEqual(self.turn("yes, please")["state"]["reference"], "RV-0001")

    def test_confirmation_does_not_dispense_or_modify_balance(self):
        self.turn("RX-1001 at Central")
        self.turn("confirm")
        with self.desk.store.transaction(write=False) as db:
            self.assertEqual(store.prescription(db, "RX-1001").refills, 2)
        self.assertEqual(self.desk.review_queue(), [])

    def test_late_site_change_offers_an_alternative(self):
        self.turn("RX-1001 at Central")
        with self.desk.store.transaction(write=True) as db:
            db.execute("DELETE FROM ready_pickups WHERE rx='RX-1001' AND pickup='Central'")
        result = self.turn("confirm")
        self.assertEqual(result["code"], "offer_pickup")
        self.assertFalse(stored_rows(self.desk))

    def test_review_cannot_silently_turn_into_a_refill(self):
        self.turn("RX-1003 at Riverside")
        with self.desk.store.transaction(write=True) as db:
            db.execute("UPDATE prescriptions SET manual_review=0 WHERE rx='RX-1003'")
        self.assertEqual(self.turn("confirm")["code"], "refill_preview")
        self.assertFalse(stored_rows(self.desk))
        self.assertEqual(self.turn("confirm")["code"], "submitted")

    def test_reason_change_requires_confirmation_again(self):
        self.turn("RX-1003 at Riverside")
        with self.desk.store.transaction(write=True) as db:
            db.execute("UPDATE prescriptions SET refills=0, manual_review=0 WHERE rx='RX-1003'")
        result = self.turn("confirm")
        self.assertEqual(result["state"]["reason"], "no_refills")
        self.assertEqual(result["code"], "review_preview")
        self.assertFalse(self.desk.review_queue())

    def test_change_clears_old_keep_pickup_choice(self):
        self.turn("RX-1004 at Central")
        self.turn("keep this pickup")
        result = self.turn("actually Riverside")
        self.assertEqual(result["code"], "refill_preview")
        self.assertFalse(result["state"]["keep_pickup"])

    def test_resume_and_scope_history(self):
        self.turn("RX-1002")
        self.desk = RefillDesk(self.path)
        self.assertEqual(self.desk.view("other")["history"], [])
        self.assertEqual(self.turn("Central")["code"], "review_preview")

    def test_normalized_history_excludes_arbitrary_input(self):
        raw = "example-private-string RX-1001 at Central"
        self.turn(raw)
        self.turn("example-private-string")
        text = str(self.desk.view("practice"))
        self.assertNotIn("example-private-string", text)
        self.assertIn("RX-1001", text)

    def test_concurrent_confirmations_allow_one_case(self):
        for name in ("first", "second"):
            self.turn("RX-1001 at Central", name)
        gate = threading.Barrier(2)
        def confirm(name):
            gate.wait(timeout=5)
            return self.turn("confirm", name)["code"]
        with ThreadPoolExecutor(max_workers=2) as workers:
            outcomes = list(workers.map(confirm, ("first", "second")))
        self.assertCountEqual(outcomes, ["submitted", "duplicate"])
        self.assertEqual(len(stored_rows(self.desk)), 1)

    def test_case_and_draft_roll_back_together(self):
        self.turn("RX-1002 at Central")
        with patch("refilldesk.store.save", side_effect=RuntimeError("simulated write failure")):
            with self.assertRaises(RuntimeError):
                self.turn("confirm")
        self.assertFalse(stored_rows(self.desk))
        self.assertEqual(self.desk.view("practice")["state"]["phase"], "review_preview")
        self.assertEqual(self.turn("confirm")["state"]["reference"], "RV-0001")

    def test_same_session_recovers_original_after_new_draft(self):
        self.turn("RX-1001 at Central")
        ref = self.turn("confirm")["state"]["reference"]
        self.turn("new request")
        result = self.turn("RX-1001 at Riverside")
        self.assertEqual(result["state"]["pickup"], "Central")
        self.assertEqual(result["state"]["reference"], ref)
        self.assertEqual(len(stored_rows(self.desk)), 1)

    def test_finished_case_cannot_be_edited_by_discard(self):
        self.turn("RX-1002 at Central")
        self.turn("confirm")
        self.assertEqual(self.turn("discard draft")["code"], "closed")
        self.assertEqual(len(self.desk.review_queue()), 1)
