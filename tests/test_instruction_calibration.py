import unittest

import instruction_calibration as ic


class InstructionCalibrationTests(unittest.TestCase):
    def test_cases_well_formed(self) -> None:
        cases = ic.load_cases()
        self.assertGreaterEqual(len(cases), 14)
        for c in cases:
            lo, hi = c["expect"]
            self.assertTrue(0 <= lo <= hi <= 9, f"bad band for {c['name']}")
            self.assertTrue(c["task"].strip() and c["response"].strip())
            self.assertIn(c["tier"], range(5))
        names = [c["name"] for c in cases]
        self.assertEqual(len(names), len(set(names)))          # unique
        by_tier = {}
        for c in cases:
            by_tier.setdefault(c["tier"], []).append(c)
        self.assertEqual(set(by_tier), set(range(5)))          # every tier represented
        self.assertGreaterEqual(len(by_tier[0]), 3)            # enough "ignored" cases
        self.assertGreaterEqual(len(by_tier[ic._TOP_TIER]), 3)

    def test_evaluate_checks(self) -> None:
        cases = [
            {"name": "a", "tier": 0, "expect": (0, 1), "task": "t", "response": "praise"},
            {"name": "b", "tier": 2, "expect": (3, 5), "task": "t", "response": "partial"},
            {"name": "c", "tier": 4, "expect": (7, 9), "task": "t", "response": "full"},
        ]
        rep = ic.evaluate(cases, [0, 4, 9])
        self.assertEqual(rep["n_pass"], 3)
        self.assertTrue(all(rep["checks"].values()))
        self.assertTrue(rep["passed"])

    def test_ignored_low_violation(self) -> None:
        # a praise/verdict (tier 0) scored HIGH must trip the ignored_low check
        cases = [{"name": "praise", "tier": 0, "expect": (0, 1), "task": "t", "response": "brilliant!"},
                 {"name": "full", "tier": 4, "expect": (7, 9), "task": "t", "response": "did it"}]
        rep = ic.evaluate(cases, [8, 9])
        self.assertFalse(rep["checks"]["ignored_low"])
        self.assertTrue(any(r["name"] == "praise" for r in rep["over_ignored"]))
        self.assertFalse(rep["passed"])

    def test_run_with_fake_judge(self) -> None:
        # fake judge: praise/verdict -> 0, otherwise scales with a "did the task" cue
        class FakeJudge:
            def complete_many(self, msgs, **k):
                out = []
                for m in msgs:
                    body = m[1]["content"].lower()
                    resp = body.split("response:", 1)[1] if "response:" in body else body
                    if any(w in resp for w in ("brilliant", "outstanding", "correct.", "no changes needed",
                                               "code is correct")):
                        out.append("0")
                    elif "```" in resp or "def test" in resp or "feat:" in resp or "## usage" in resp:
                        out.append("8")
                    else:
                        out.append("4")
                return out

        rep, scores = ic.run(FakeJudge())
        self.assertEqual(len(scores), rep["n"])
        self.assertTrue(rep["checks"]["ignored_low"])          # praise/verdict recognized as low
        self.assertTrue(rep["checks"]["separation"])


if __name__ == "__main__":
    unittest.main()
