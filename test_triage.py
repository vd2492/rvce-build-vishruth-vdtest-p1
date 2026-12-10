"""Checks the real data against the row IDs named in ASSUMPTIONS.md."""

import unittest

from triage import ESCALATE, RETRY, RETURN, triage

RESULTS = {r["shipment_id"]: r for r in triage()}


def ids(test):
    return {sid.removeprefix("SF") for sid, r in RESULTS.items() if test(r)}


def with_note(text):
    return ids(lambda r: any(text in note for note in r["notes"]))


class TriageTest(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(ids(lambda r: r["action"] == RETRY), {"1001", "1003", "1008", "1018", "1025", "2004"})
        self.assertEqual(ids(lambda r: r["action"] == RETURN), {"1005", "1010", "2001"})
        self.assertEqual(len(ids(lambda r: r["action"] == ESCALATE)), 17)
        self.assertEqual(len(RESULTS), 26)

    def test_delivered_are_left_out(self):
        self.assertNotIn("SF1015", RESULTS)
        self.assertIn("SF2002", RESULTS)

    def test_flags(self):
        self.assertEqual(ids(lambda r: r["flagged"]), {"1017", "2002", "2006"})

    def test_blank_hub(self):
        self.assertEqual(RESULTS["SF2005"]["hub"], "Unknown")

    def test_notes(self):
        self.assertEqual(with_note("corrected"), {"2004"})
        self.assertEqual(with_note("no attempt since"), ids(lambda r: r["action"] == RETRY))
        self.assertEqual(with_note("payment details"), {"1004", "1007", "1008", "1017", "1021", "1025"})
        self.assertEqual(with_note("COD amount is 0"), {"1001", "1003", "1004", "1005", "1018", "1028"})
        self.assertEqual(with_note("more than one city"), {"1004", "1007", "1010", "1017", "1025"})


if __name__ == "__main__":
    unittest.main()
