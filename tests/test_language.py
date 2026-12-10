import unittest
from refilldesk.language import parse


class LanguageTests(unittest.TestCase):
    def test_id_formats_and_aliases(self):
        for text in ("rx1001", "RX 1001", "Rx-1001", "RX‑1001", "ＲＸ-１００１"):
            with self.subTest(text=text):
                self.assertEqual(parse(text).rx, "RX-1001")
        self.assertEqual(parse("the main desk").pickup, "Central")
        self.assertEqual(parse("use the river counter").pickup, "Riverside")

    def test_candidates_are_not_truncated(self):
        for text in ("RX-10012", "RX-1001x", "RX-1001.5", "RX-1001/2", "RX-101", "RX-ABCD", "RX", "RX-1001é", "RX-1001_extra"):
            with self.subTest(text=text):
                result = parse(text)
                self.assertTrue(result.rx_error)
                self.assertIsNone(result.rx)

    def test_bare_number_depends_on_prompt(self):
        self.assertEqual(parse("1001", "rx").rx, "RX-1001")
        self.assertIsNone(parse("1001", "pickup").rx)

    def test_ambiguous_ids(self):
        for text in ("RX-1001 or RX-1003", "RX-1001 or 1003"):
            self.assertTrue(parse(text).rx_error)

    def test_ambiguous_or_unknown_pickup(self):
        for text in ("Central and Riverside", "Central or East", "pickup at East", "Actually use West"):
            with self.subTest(text=text):
                self.assertTrue(parse(text).pickup_error)

    def test_clinical_language_does_not_select_an_id(self):
        parsed = parse("What dose for RX-1001 at Central?")
        self.assertEqual(parsed.intent, "clinical")
        self.assertIsNone(parsed.rx)

    def test_submit_requires_a_standalone_command(self):
        self.assertEqual(parse("confirm!").intent, "confirm")
        self.assertEqual(parse("yes, switch to Riverside").intent, "fields")
        self.assertEqual(parse("don't confirm").intent, "clarify")

    def test_negated_pickup_requires_a_fresh_choice(self):
        result = parse("not Central")
        self.assertTrue(result.pickup_error)
        self.assertIsNone(result.pickup)
