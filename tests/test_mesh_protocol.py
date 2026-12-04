import os
import tempfile
import unittest

os.environ["AEONIX_TEST_MODE"] = "1"


class TestMeshProtocol(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_14_canonical_states_map_to_11_anhms_states(self):
        from core.mesh_protocol import (
            ANHMSCharacterState,
            MeshRuntimeState,
            RUNTIME_TO_ANHMS_STATE,
            build_mesh_event,
        )

        self.assertEqual(len(MeshRuntimeState), 14)
        self.assertEqual(len(ANHMSCharacterState), 11)
        for state in MeshRuntimeState:
            self.assertIn(state, RUNTIME_TO_ANHMS_STATE)
            mapped = RUNTIME_TO_ANHMS_STATE[state]
            self.assertIsInstance(mapped, ANHMSCharacterState)

        evt = build_mesh_event(
            state=MeshRuntimeState.APPROVAL_REQUIRED,
            agent_id="AZ-056",
            correlation_id="corr-1",
            payload={"risk_tier": "R4"},
        )
        self.assertEqual(evt["state"], "APPROVAL_REQUIRED")
        self.assertEqual(evt["anhms_state"], "GUARDED")
        self.assertGreaterEqual(evt["seq"], 1)

        with self.assertRaises(ValueError):
            build_mesh_event(state="BOGUS_STATE", agent_id="AZ-001")

    def test_idempotent_command_id_and_monotonic_seq(self):
        from core.mesh_protocol import MeshRuntimeState, MeshStateStore

        store = MeshStateStore()
        e1 = store.record_command("cmd-123", MeshRuntimeState.QUEUED, "AZ-001", {"text": "hi"})
        e2 = store.record_command("cmd-123", MeshRuntimeState.QUEUED, "AZ-001", {"text": "hi"})
        e3 = store.record_command("cmd-124", MeshRuntimeState.RUNNING, "AZ-001", {"text": "go"})

        self.assertEqual(e1["seq"], e2["seq"])
        self.assertEqual(e1["event_id"], e2["event_id"])
        self.assertEqual(e3["seq"], e1["seq"] + 1)

    def test_mesh_rest_and_ws_auth_and_lavender_r4_block(self):
        from starlette.testclient import TestClient
        from core.auth import ROLE_LAVENDER_CLIENT, ROLE_POCO_CORE, issue_device_token
        from core.server import app

        client = TestClient(app)
        # Unauthenticated rejected
        self.assertEqual(client.get("/api/mesh/state").status_code, 401)

        lavender_tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        poco_tok = issue_device_token("poco_core", ROLE_POCO_CORE)

        # Authenticated state & 111-agent search
        r_state = client.get("/api/mesh/state", headers={"Authorization": f"Bearer {lavender_tok}"})
        self.assertEqual(r_state.status_code, 200)
        self.assertIn("state", r_state.json())

        r_agents = client.get("/api/mesh/agents?q=EMPATH", headers={"Authorization": f"Bearer {lavender_tok}"})
        self.assertEqual(r_agents.status_code, 200)
        self.assertTrue(any(a["agent_id"] == "AZ-110" for a in r_agents.json()["agents"]))

        # Lavender hard-blocked from R4/R5 approval commands
        r_r4 = client.post(
            "/api/mesh/command",
            headers={"Authorization": f"Bearer {lavender_tok}"},
            json={"command_id": "c-r4", "action": "sentinel_approve", "risk_tier": "R4"},
        )
        self.assertEqual(r_r4.status_code, 403)

        # Normal command from Lavender executes R0-R3 transition chain with idempotency
        r_ok1 = client.post(
            "/api/mesh/command",
            headers={"Authorization": f"Bearer {lavender_tok}"},
            json={"command_id": "c-ok-1", "action": "status briefing", "agent_id": "AZ-001"},
        )
        self.assertEqual(r_ok1.status_code, 200)
        body1 = r_ok1.json()
        self.assertEqual(body1["event"]["state"], "COMPLETED")
        self.assertEqual(len(body1["transitions"]), 4)
        self.assertEqual(body1["transitions"], sorted(body1["transitions"]))

        r_ok2 = client.post(
            "/api/mesh/command",
            headers={"Authorization": f"Bearer {lavender_tok}"},
            json={"command_id": "c-ok-1", "action": "status briefing", "agent_id": "AZ-001"},
        )
        self.assertEqual(r_ok2.json()["event"]["seq"], body1["transitions"][0])

        # /ws/mesh rejects ?token= query param
        with self.assertRaises(Exception):
            with client.websocket_connect(f"/ws/mesh?token={lavender_tok}"):
                pass

        # /ws/mesh accepts Authorization: Bearer and emits canonical MESH envelope
        with client.websocket_connect("/ws/mesh", headers={"Authorization": f"Bearer {poco_tok}"}) as ws:
            msg = ws.receive_json()
            self.assertEqual(msg["type"], "mesh_event")
            self.assertIn("anhms_state", msg)
            self.assertIn("seq", msg)

        # 4-digit PIN pairing flow (single-use + Lavender cannot issue PINs)
        self.assertEqual(
            client.post("/api/mesh/pair/pin", headers={"Authorization": f"Bearer {lavender_tok}"}).status_code,
            403,
        )
        r_pin = client.post("/api/mesh/pair/pin", headers={"Authorization": f"Bearer {poco_tok}"})
        self.assertEqual(r_pin.status_code, 200)
        pin = r_pin.json()["pin"]
        self.assertEqual(len(pin), 4)

        r_pair = client.post("/api/mesh/pair", json={"pin": pin, "device_id": "redmi_lavender"})
        self.assertEqual(r_pair.status_code, 200)
        exchanged_tok = r_pair.json()["token"]
        self.assertEqual(
            client.get("/api/mesh/state", headers={"Authorization": f"Bearer {exchanged_tok}"}).status_code,
            200,
        )
        # Reused PIN rejected
        self.assertEqual(client.post("/api/mesh/pair", json={"pin": pin}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
