import unittest


class TestAgentRegistry111(unittest.TestCase):
    def test_111_agents_complete_no_gaps(self):
        from core.agent_registry import AGENT_REGISTRY, get_agent, search_agents

        self.assertEqual(len(AGENT_REGISTRY), 111)
        for i in range(1, 112):
            aid = f"AZ-{i:03d}"
            self.assertIn(aid, AGENT_REGISTRY, f"Missing {aid}")
            agent = get_agent(aid)
            self.assertIsNotNone(agent)
            self.assertEqual(agent["agent_id"], aid)

    def test_canonical_collisions_and_110_111(self):
        from core.agent_registry import get_agent

        self.assertEqual(get_agent("AZ-001")["name"], "AADYA")
        self.assertEqual(get_agent("AZ-056")["name"], "SENTINEL")
        self.assertEqual(get_agent("AZ-057")["name"], "SIGNAL")
        self.assertEqual(get_agent("AZ-072")["name"], "RECON-X")
        self.assertIn("QUOTA", get_agent("AZ-072")["aliases"])
        self.assertEqual(get_agent("AZ-075")["name"], "SHADOW-WATCH")
        self.assertIn("DAEMON", get_agent("AZ-075")["aliases"])
        self.assertEqual(get_agent("AZ-076")["name"], "GEO-EYE")
        self.assertIn("VOLT", get_agent("AZ-076")["aliases"])
        self.assertEqual(get_agent("AZ-110")["name"], "EMPATH-PULSE")
        self.assertEqual(get_agent("AZ-111")["name"], "CONCIERGE-FLOW")

    def test_lavender_surface_remapping_zero_firetv(self):
        from core.agent_registry import AGENT_REGISTRY, get_agent, search_agents

        for aid in ("AZ-004", "AZ-033", "AZ-039", "AZ-049", "AZ-088", "AZ-106"):
            agent = get_agent(aid)
            self.assertEqual(agent["surface"], "lavender", f"{aid} not remapped to lavender")
            self.assertNotIn("firetv", agent["role"].lower())
            self.assertNotIn("leanback", agent["role"].lower())

        for aid, agent in AGENT_REGISTRY.items():
            blob = f"{agent['name']} {agent['role']} {agent['surface']}".lower()
            self.assertNotIn("fire tv", blob, f"{aid} still mentions Fire TV")
            self.assertNotIn("leanback", blob, f"{aid} still mentions Leanback")

        self.assertTrue(any(a["agent_id"] == "AZ-110" for a in search_agents("EMPATH")))
        self.assertTrue(any(a["agent_id"] == "AZ-075" for a in search_agents("DAEMON")))


if __name__ == "__main__":
    unittest.main()
