"""
AADYA PRIME Wave 8 Comprehensive Test Suite
Validates Zero-Confusion Multi-Modal Identity Lock (REQ-AADYA-8.5-01, REQ-AADYA-8.5-02)
and Live Agent Topology Rewiring (SYNAPSE-REWIRE REQ-AADYA-8.5-03).
"""

import json
import math
import os
import tempfile
import time
import unittest

from core.aadya import AadyaCrownZero, FinancialQuarantineViolationError
from core.aadya_identity_lock import AadyaIdentityLockEngine, ProfileRouting
from core.aadya_topology_rewire import AadyaTopologyRewireEngine, RewireStatus
from core.db import init_database, query_db


class TestAadyaWave8IdentityTopology(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "aadya_w8_test.db")
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.identity = self.aadya.identity_lock
        self.topology = self.aadya.topology_rewire
        self.valid_password = "OperatorMasterRootPassword2026!"

        # Enrolled canonical reference face: norm = 1.0 (v[0]=1.0)
        self.ref_face = [0.0] * 512
        self.ref_face[0] = 1.0
        self.identity.enroll_biometric_face(self.ref_face)

        # Enrolled canonical reference voice: norm = 1.0 (v[0]=1.0)
        self.ref_voice = [0.0] * 192
        self.ref_voice[0] = 1.0
        self.identity.enroll_biometric_voice(self.ref_voice)

        # Valid POCO F5 Keystore hardware proof
        self.valid_hardware_proof = {
            "device_id": "POCO_F5",
            "keystore_signature_valid": True,
            "key_alias": "aadya_poco_keystore_root_key_2026",
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def _make_vector(dim: int, similarity_to_ref: float) -> list:
        """Constructs a unit vector with exact cosine similarity to [1.0, 0, 0, ...]."""
        v = [0.0] * dim
        sim = max(-1.0, min(1.0, similarity_to_ref))
        v[0] = sim
        v[1] = math.sqrt(max(0.0, 1.0 - sim * sim))
        return v

    # 1. Face embedding contract
    def test_01_face_embedding_contract(self):
        vec_512 = [0.0] * 512
        vec_512[0] = 1.0
        res = self.aadya.enroll_biometric_face(vec_512, metadata={"camera": "front_16mp"})
        self.assertEqual(res["status"], "ENROLLED")
        self.assertEqual(res["dimensions"], 512)
        self.assertIsNotNone(res["provenance_digest"])

        # Invalid dimension must reject
        with self.assertRaises(ValueError):
            self.aadya.enroll_biometric_face([0.1] * 256)

    # 2. Face threshold enforcement (0.78)
    def test_02_face_threshold_enforcement(self):
        # 0.82 similarity >= 0.78 -> verified
        face_match = self._make_vector(512, 0.85)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=face_match,
            hardware_proof=self.valid_hardware_proof,
            voice_sample=self.ref_voice,
        )
        self.assertEqual(res["decision"], "VERIFIED_PRIMARY_OWNER")
        self.assertEqual(res["profile_routing"], ProfileRouting.OWNER_PRIMARY.value)
        self.assertFalse(res["noema_locked"])

        # 0.70 similarity < 0.78 -> rejected into Guest profile (close genetic relative range)
        face_relative = self._make_vector(512, 0.72)
        res_rel = self.aadya.verify_multi_modal_identity(
            face_sample=face_relative,
            hardware_proof=self.valid_hardware_proof,
            voice_sample=self.ref_voice,
        )
        self.assertEqual(res_rel["decision"], "CLOSE_GENETIC_RELATIVE_DETECTED")
        self.assertEqual(res_rel["profile_routing"], ProfileRouting.GUEST_ISOLATED.value)
        self.assertTrue(res_rel["noema_locked"])

    # 3. Face liveness rejection
    def test_03_face_liveness_rejection(self):
        # Photo printout / screen replay with low liveness score (< 0.85)
        face_match = self._make_vector(512, 0.99)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=face_match,
            face_liveness_score=0.45,  # Fake/spoof
            hardware_proof=self.valid_hardware_proof,
        )
        self.assertEqual(res["decision"], "REJECTED_SPOOF_DETECTED")
        self.assertEqual(res["profile_routing"], ProfileRouting.REJECTED_DENIED.value)
        self.assertTrue(res["noema_locked"])

    # 4. Multiple-angle face handling
    def test_04_multiple_angle_face_handling(self):
        face_angle_yaw = self._make_vector(512, 0.80)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=face_angle_yaw,
            face_angle="yaw_left_30",
            hardware_proof=self.valid_hardware_proof,
            voice_sample=self.ref_voice,
        )
        self.assertGreaterEqual(res["face_score"], 0.78)
        self.assertEqual(res["profile_routing"], ProfileRouting.OWNER_PRIMARY.value)

    # 5. Lighting-state face handling
    def test_05_lighting_state_face_handling(self):
        face_backlight = self._make_vector(512, 0.85)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=face_backlight,
            lighting_state="backlight",
            hardware_proof=self.valid_hardware_proof,
            voice_sample=self.ref_voice,
        )
        self.assertGreaterEqual(res["face_score"], 0.78)

    # 6. Voiceprint embedding contract
    def test_06_voiceprint_embedding_contract(self):
        vec_192 = [0.0] * 192
        vec_192[0] = 1.0
        res = self.aadya.enroll_biometric_voice(vec_192)
        self.assertEqual(res["status"], "ENROLLED")
        self.assertEqual(res["dimensions"], 192)

        # Invalid dimension must reject
        with self.assertRaises(ValueError):
            self.aadya.enroll_biometric_voice([0.1] * 512)

    # 7. Voiceprint threshold enforcement
    def test_07_voiceprint_threshold_enforcement(self):
        voice_match = self._make_vector(192, 0.82)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self.ref_face,
            voice_sample=voice_match,
            hardware_proof=self.valid_hardware_proof,
        )
        self.assertGreaterEqual(res["voice_score"], 0.75)

    # 8. Voice spoof rejection
    def test_08_voice_spoof_rejection(self):
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self.ref_face,
            voice_sample=self.ref_voice,
            voice_spoof_detected=True,  # Replay or synthetic artifacts
            hardware_proof=self.valid_hardware_proof,
        )
        self.assertEqual(res["decision"], "REJECTED_VOICE_SPOOF")
        self.assertEqual(res["profile_routing"], ProfileRouting.REJECTED_DENIED.value)
        self.assertTrue(res["noema_locked"])

    # 9. Hardware possession proof
    def test_09_hardware_possession_proof(self):
        # Missing or invalid hardware proof
        bad_hw = {"device_id": "UNKNOWN_PHONE", "keystore_signature_valid": False}
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self.ref_face,
            voice_sample=self.ref_voice,
            hardware_proof=bad_hw,
        )
        # Without valid hardware possession, owner primary status cannot be granted
        self.assertNotEqual(res["profile_routing"], ProfileRouting.OWNER_PRIMARY.value)
        self.assertTrue(res["noema_locked"])

    # 10. BLE proximity contract
    def test_10_ble_proximity_contract(self):
        # Weak RSSI (-85 dBm) indicates subject is distant (not holding POCO)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self.ref_face,
            voice_sample=self.ref_voice,
            hardware_proof=self.valid_hardware_proof,
            ble_proximity_rssi=-88.0,
        )
        self.assertFalse(res["hardware_valid"])
        self.assertTrue(res["noema_locked"])

    # 11. Stylometry fusion
    def test_11_stylometry_fusion(self):
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self.ref_face,
            voice_sample=self.ref_voice,
            hardware_proof=self.valid_hardware_proof,
            stylometry_score=0.95,
        )
        self.assertEqual(res["stylometry_score"], 0.95)
        self.assertGreaterEqual(res["composite_confidence"], 0.90)

    # 12. Multi-modal confidence calculation
    def test_12_multimodal_confidence_calculation(self):
        face_vec = self._make_vector(512, 0.90)
        voice_vec = self._make_vector(192, 0.80)
        res = self.aadya.verify_multi_modal_identity(
            face_sample=face_vec,
            voice_sample=voice_vec,
            hardware_proof=self.valid_hardware_proof,
            stylometry_score=1.0,
        )
        # 0.90 * 0.35 + 0.80 * 0.25 + 1.0 * 0.25 + 1.0 * 0.15 = 0.315 + 0.20 + 0.25 + 0.15 = 0.915
        self.assertAlmostEqual(res["composite_confidence"], 0.915, places=2)

    # 13. Low-confidence lock
    def test_13_low_confidence_lock(self):
        # Unknown face (0.3 similarity)
        unknown_face = self._make_vector(512, 0.30)
        res = self.aadya.verify_multi_modal_identity(face_sample=unknown_face)
        self.assertTrue(res["noema_locked"])
        self.assertEqual(res["profile_routing"], ProfileRouting.REJECTED_DENIED.value)

    # 14. POCO password fallback
    def test_14_poco_password_fallback(self):
        # Lock NOEMA first
        self.aadya.verify_multi_modal_identity(face_sample=self._make_vector(512, 0.70))
        self.assertTrue(self.aadya.identity_lock.personal_noema_locked)

        # Unlock with valid root password
        unlock = self.aadya.unlock_noema_with_password(self.valid_password)
        self.assertEqual(unlock["status"], "UNLOCKED")
        self.assertTrue(unlock["unlocked"])
        self.assertFalse(self.aadya.identity_lock.personal_noema_locked)
        self.assertEqual(self.aadya.identity_lock.current_profile, ProfileRouting.OWNER_PRIMARY.value)

        # Short password rejected
        short_res = self.aadya.unlock_noema_with_password("short")
        self.assertEqual(short_res["status"], "REJECTED")

    # 15. Guest profile isolation
    def test_15_guest_profile_isolation(self):
        # Close relative (similarity 0.72) routed to GUEST_ISOLATED
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self._make_vector(512, 0.72),
            hardware_proof=self.valid_hardware_proof,
        )
        self.assertEqual(res["profile_routing"], ProfileRouting.GUEST_ISOLATED.value)
        self.assertTrue(res["noema_locked"])

    # 16. AURA profile isolation
    def test_16_aura_profile_isolation(self):
        # Ambiguous composite match (0.72) with lower face match
        res = self.aadya.verify_multi_modal_identity(
            face_sample=self._make_vector(512, 0.60),
            voice_sample=self._make_vector(192, 0.85),
            hardware_proof=self.valid_hardware_proof,
        )
        self.assertEqual(res["profile_routing"], ProfileRouting.AURA_AZ010.value)
        self.assertTrue(res["noema_locked"])

    # 17. NOEMA memory lock
    def test_17_noema_memory_lock(self):
        status = self.aadya.get_identity_lock_status()
        self.assertIn("personal_noema_locked", status)
        self.assertIn("thresholds", status)
        self.assertEqual(status["thresholds"]["face_similarity"], 0.78)

    # 18. Topology inspection
    def test_18_topology_inspection(self):
        topo = self.aadya.inspect_live_topology()
        self.assertEqual(topo["status"], "LIVE")
        self.assertEqual(topo["fleet_apex"], "AZ-001_AADYA")
        self.assertGreaterEqual(topo["nodes_count"], 10)
        self.assertGreaterEqual(topo["edges_count"], 5)
        node_ids = [n["agent_id"] for n in topo["nodes"]]
        self.assertIn("AZ-001", node_ids)
        self.assertIn("AZ-109", node_ids)
        self.assertIn("AZ-026", node_ids)

    # 19. Topology computation
    def test_19_topology_computation(self):
        new_node = {"agent_id": "AZ-099", "name": "NEXUS_CLONE", "role": "EDGE_PIPELINE", "mcp_tools": ["stream_io"]}
        new_edge = {"source_agent": "AZ-109", "target_agent": "AZ-099", "pipeline_type": "SUB_PIPELINE"}
        rewired = self.aadya.compute_rewired_topology(add_nodes=[new_node], add_edges=[new_edge])
        self.assertEqual(rewired["status"], "COMPUTED")
        self.assertTrue(rewired["is_valid_dag"])
        self.assertEqual(rewired["diff_summary"]["nodes_added"], 1)

    # 20. GHOST dry-run contract
    def test_20_ghost_dry_run_contract(self):
        rewired = self.aadya.compute_rewired_topology()
        ghost_res = self.aadya.dry_run_ghost_pipeline(rewired)
        self.assertEqual(ghost_res["status"], "PASSED")
        self.assertEqual(ghost_res["verdict"], "ZERO_DEADLOCK_VERIFIED")
        self.assertTrue(ghost_res["zero_deadlock_verified"])

    # 21. Rewire diff staging
    def test_21_rewire_diff_staging(self):
        new_node = {"agent_id": "AZ-055", "name": "TEST_AGENT", "role": "WORKER", "mcp_tools": ["local_tool"]}
        rewired = self.aadya.compute_rewired_topology(add_nodes=[new_node])
        staged = self.aadya.stage_topology_rewire(rewired)
        self.assertEqual(staged["status"], RewireStatus.STAGED.value)
        self.assertTrue(staged["requires_poco_root_password"])
        self.assertTrue(staged["plan_id"].startswith("rewire_"))

    # 22. Password-verified rewire commit
    def test_22_password_verified_rewire_commit(self):
        new_node = {"agent_id": "AZ-088", "name": "HOT_WORKER", "role": "HOT_LOADED", "mcp_tools": ["fast_mcp"]}
        rewired = self.aadya.compute_rewired_topology(add_nodes=[new_node])
        staged = self.aadya.stage_topology_rewire(rewired)

        # Rejection on weak password
        with self.assertRaises(PermissionError):
            self.aadya.verify_and_commit_topology_rewire(staged["plan_id"], "weak")

        # Success on root password
        committed = self.aadya.verify_and_commit_topology_rewire(staged["plan_id"], self.valid_password)
        self.assertEqual(committed["status"], RewireStatus.COMMITTED.value)
        self.assertTrue(committed["fleet_reloaded"])

        # Check live topology reflects changes
        live = self.aadya.inspect_live_topology()
        live_ids = [n["agent_id"] for n in live["nodes"]]
        self.assertIn("AZ-088", live_ids)

    # 23. RECOVERY VAULT snapshot
    def test_23_recovery_vault_snapshot(self):
        new_node = {"agent_id": "AZ-077", "name": "TEMP_NODE", "role": "TEMP", "mcp_tools": []}
        rewired = self.aadya.compute_rewired_topology(add_nodes=[new_node])
        staged = self.aadya.stage_topology_rewire(rewired)
        committed = self.aadya.verify_and_commit_topology_rewire(staged["plan_id"], self.valid_password)
        snapshot_id = committed["snapshot_id"]

        # Verify snapshot exists
        snaps = query_db("SELECT snapshot_id FROM aadya_topology_snapshots WHERE snapshot_id = ?", (snapshot_id,), db_path=self.db_path)
        self.assertEqual(len(snaps), 1)

        # Rollback using snapshot
        rolled = self.aadya.rollback_topology_rewire(snapshot_id)
        self.assertEqual(rolled["status"], "ROLLED_BACK")

        # AZ-077 should no longer be in live topology
        live = self.aadya.inspect_live_topology()
        self.assertNotIn("AZ-077", [n["agent_id"] for n in live["nodes"]])

    # 24. Hot-reload contract
    def test_24_hot_reload_contract(self):
        res = self.aadya.hot_reload_fleet()
        self.assertTrue(res["success"])
        self.assertGreater(res["reloaded_agents_count"], 0)

    # 25. Digest-bound audit event
    def test_25_digest_bound_audit_event(self):
        self.aadya.verify_multi_modal_identity(face_sample=self.ref_face, hardware_proof=self.valid_hardware_proof)
        audits = query_db(
            "SELECT action, details_json FROM audit_log WHERE action = 'IDENTITY_VERIFICATION_EVALUATED'",
            db_path=self.db_path,
        )
        self.assertTrue(len(audits) >= 1)

    # 26. TV-safe payload validation (operator directed to POCO F5)
    def test_26_tv_safe_payload_validation(self):
        deck = self.aadya.prepare_firetv_deck_payload()
        self.assertTrue(deck["ambient_safe"])
        self.assertFalse(deck["has_financial_data"])

    # 27. Financial quarantine
    def test_27_financial_quarantine(self):
        # Attempting to rewire topology with financial/crypto MCP tool
        bad_node = {"agent_id": "AZ-099", "name": "FIN_NODE", "role": "PAYMENT", "mcp_tools": ["crypto_wallet_mcp", "stripe_checkout"]}
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.compute_rewired_topology(add_nodes=[bad_node])

    # 28. Atomic transaction rollback
    def test_28_atomic_transaction_rollback(self):
        # Circular edge creation must be rejected before any staging write
        edge_cycle = {"source_agent": "AZ-109", "target_agent": "AZ-001", "pipeline_type": "CYCLIC_LOOP"}
        with self.assertRaises(ValueError):
            self.aadya.compute_rewired_topology(add_edges=[edge_cycle])

    # 29. Initialization failure
    def test_29_initialization_failure(self):
        bad_id = AadyaIdentityLockEngine(db_path="/proc/illegal_path")
        self.assertFalse(bad_id.is_initialized)
        self.assertEqual(bad_id.initialization_status, "INITIALIZATION_FAILED")

        bad_topo = AadyaTopologyRewireEngine(db_path="/proc/illegal_path")
        self.assertFalse(bad_topo.is_initialized)
        self.assertEqual(bad_topo.initialization_status, "INITIALIZATION_FAILED")

    # 30. Degraded-state handling
    def test_30_degraded_state_handling(self):
        self.aadya.topology_rewire._ghost_connected = False
        status = self.aadya.get_ghost_integration_status()
        self.assertFalse(status["connected"])

        rewired = self.aadya.compute_rewired_topology()
        ghost_res = self.aadya.dry_run_ghost_pipeline(rewired)
        self.assertEqual(ghost_res["status"], "DEGRADED")

    # 31. Backward compatibility with Waves 1–7
    def test_31_backward_compatibility_with_waves_1_7(self):
        # Wave 1 memory
        self.aadya.write_ephemeral("w8_compat", {"test": True}, ttl_seconds=60)
        # Wave 2 radar
        self.aadya.ingest_deadline(category="PROJECT_DEADLINE", title="W8 Deadline", target_epoch=time.time() + 86400)
        # Wave 3 focus shield
        self.aadya.start_focus_session("EXPLICIT_FOCUS")
        # Wave 4 decision shadowing
        self.aadya.shadow_decision("SOFTWARE", "W8 Decision", "Testing compatibility")
        # Wave 5 voice registers
        reg = self.aadya.select_voice_register({"task_type": "coding"})
        self.assertEqual(reg["selected_register"], "CODING_TROUBLESHOOTING")
        # Wave 6 sovereign staging
        tx = self.aadya.stage_sovereign_transaction("sys", "REGISTRY_CHANGE", proposed_content="a=1")
        self.assertEqual(tx["status"], "PENDING")
        # Wave 7 soul file & vigil
        soul = self.aadya.get_soul_profile()
        self.assertIn("categories", soul)
        vigil = self.aadya.run_vigil_cycle(force=True)
        self.assertEqual(vigil["status"], "COMPLETED")

    # 32. Backward compatibility with Stage 1–15
    def test_32_backward_compatibility_with_stage_1_15(self):
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.RANK, "CROWN-0")
        self.assertEqual(self.aadya.initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.identity_lock_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.topology_rewire_initialization_status, "INITIALIZED")


if __name__ == "__main__":
    unittest.main()
