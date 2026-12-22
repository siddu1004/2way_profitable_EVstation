"""Agent guardrail tests with mocked Claude replies (no API key needed). Run: python -m unittest test_agents"""
import unittest
from unittest import mock

import agents


class OperatorTests(unittest.TestCase):
    def test_rule_follows_forecast(self):
        self.assertEqual(agents.operator_offline(0.8), "solar_follow")
        self.assertEqual(agents.operator_offline(0.2), "first_come")

    def test_valid_claude_reply_is_used(self):
        with mock.patch.object(agents, "ask_claude", return_value={"mode": "first_come", "reason": "clouds"}):
            self.assertEqual(agents.operator(0.9, 3, live=True), ("first_come", "claude"))

    def test_bad_reply_falls_back_to_rule(self):
        for bad in ({"mode": "raise_prices"}, ["first_come"], {}):
            with mock.patch.object(agents, "ask_claude", return_value=bad):
                self.assertEqual(agents.operator(0.9, 3, live=True), ("solar_follow", "rule"))

    def test_api_failure_falls_back_to_rule(self):
        with mock.patch.object(agents, "ask_claude", side_effect=RuntimeError("refusal")):
            self.assertEqual(agents.operator(0.1, 3, live=True), ("first_come", "rule"))


class ScoutTests(unittest.TestCase):
    good = {"scenarios": [
        {"name": "College", "share_2w": 0.8, "share_3w": 0.1, "share_car": 0.1, "vehicles_per_day": 150},
        {"name": "Bus stand (guess)", "share_2w": 0.4, "share_3w": 0.5, "share_car": 0.1, "vehicles_per_day": 200}]}

    def test_valid_scenarios_pass(self):
        with mock.patch.object(agents, "ask_claude", return_value=self.good):
            cases, src = agents.scout("college", live=True)
        self.assertEqual(src, "claude")
        self.assertEqual(len(cases), 2)

    def test_shares_must_sum_to_one(self):
        bad = {"scenarios": [dict(self.good["scenarios"][0], share_car=0.5), self.good["scenarios"][1]]}
        with mock.patch.object(agents, "ask_claude", return_value=bad):
            self.assertEqual(agents.scout("college", live=True)[1], "preset")

    def test_volume_bounds(self):
        bad = {"scenarios": [dict(self.good["scenarios"][0], vehicles_per_day=5000), self.good["scenarios"][1]]}
        with mock.patch.object(agents, "ask_claude", return_value=bad):
            self.assertEqual(agents.scout("college", live=True)[1], "preset")


class AdvisorTests(unittest.TestCase):
    def test_template_without_live(self):
        advice, src = agents.advise({"best": {"lev": 32, "ac": 2, "dc": 0, "pv_kwp": 60, "payback": 8.4}})
        self.assertEqual(src, "template")
        self.assertIn("32 LEV points", advice["recommendation"])

    def test_missing_field_falls_back(self):
        with mock.patch.object(agents, "ask_claude", return_value={"recommendation": "Buy 10 DC chargers"}):
            self.assertEqual(agents.advise({"best": {}}, live=True)[1], "template")


if __name__ == "__main__":
    unittest.main()
