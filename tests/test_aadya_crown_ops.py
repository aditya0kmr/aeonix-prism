import os
import tempfile
import unittest
from pathlib import Path

from core.aadya_crown_ops import evaluate_soft_guardrail, handle_crown_command


class TestAadyaCrownOps(unittest.TestCase):
    def test_soft_guardrail_tiers(self):
        self.assertEqual(evaluate_soft_guardrail("status", "R1")["decision"], "ALLOW_FAST")
        self.assertEqual(evaluate_soft_guardrail("delegate AZ-023 check", "R2")["decision"], "ALLOW_WITH_AUDIT")
        self.assertEqual(evaluate_soft_guardrail("run audit", "R3")["decision"], "ALLOW_WITH_AUDIT")
        self.assertEqual(evaluate_soft_guardrail("deploy prod", "R4")["decision"], "REQUIRE_POCO_APPROVAL")
        self.assertEqual(evaluate_soft_guardrail("wipe db", "R5")["decision"], "REQUIRE_POCO_APPROVAL")

    def test_missions_delegate_agents_and_briefing(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "missions.db"

            add_res = handle_crown_command("mission add Build AZ-039 graph", risk_tier="R2", missions_db=db_path)
            self.assertIsNotNone(add_res)
            self.assertEqual(add_res["soft_guardrail"], "ALLOW_WITH_AUDIT")
            self.assertTrue(add_res["data"]["ok"])

            del_res = handle_crown_command("delegate AZ-023 verify gradle build", risk_tier="R2", missions_db=db_path)
            self.assertIsNotNone(del_res)
            self.assertEqual(del_res["data"]["agent"]["agent_id"], "AZ-023")

            bad_del = handle_crown_command("delegate AZ-999 noop", risk_tier="R1", missions_db=db_path)
            self.assertIsNotNone(bad_del)
            self.assertFalse(bad_del["data"]["ok"])

            list_res = handle_crown_command("missions", risk_tier="R0", missions_db=db_path)
            self.assertEqual(list_res["data"]["count"], 2)

            ag_res = handle_crown_command("agents WORLDVIEW", risk_tier="R0", missions_db=db_path)
            self.assertTrue(any(a["agent_id"] == "AZ-106" for a in ag_res["data"]["agents"]))

            brief = handle_crown_command("crown briefing", risk_tier="R1", missions_db=db_path)
            self.assertIn("AADYA Crown-0 Briefing", brief["reply"])
            self.assertIn("missions=2", brief["reply"])

            repos = handle_crown_command("github status", risk_tier="R1", missions_db=db_path)
            self.assertIn("aeonix_prism", repos["data"])
            self.assertIn("client_lavender", repos["data"])

            cap = handle_crown_command("self check", risk_tier="R0", missions_db=db_path)
            self.assertIn("AADYA Self-Check", cap["reply"])
            self.assertTrue(cap["data"]["argon2_sentinel_ready"])
            self.assertGreaterEqual(len(cap["data"]["local_gguf_models"]), 1)

            run1 = handle_crown_command("mission run", risk_tier="R1", missions_db=db_path)
            self.assertTrue(run1["data"]["ok"])
            self.assertEqual(run1["data"]["status"], "COMPLETED")


if __name__ == "__main__":
    unittest.main()
