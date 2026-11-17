"""
AADYA PRIME Wave 9 Comprehensive Test Suite
Validates Voice Separation, Facial Biometric ID, Self-OSINT Radar, and AEGIS-VOW Safety Kernel
(REQ-AADYA-8.6-01, REQ-AADYA-8.6-02, REQ-AADYA-8.6-03, REQ-AADYA-8.6-04).
"""

import hashlib
import json
import math
import os
import tempfile
import time
import unittest

from core.aadya import AadyaCrownZero, FinancialQuarantineViolationError
from core.aadya_aegis_vow import AadyaAegisVowEngine, AegisVerdict, HarmDomain
from core.aadya_mirror_trace import AadyaMirrorTraceEngine, MirrorAlertType
from core.aadya_visia_bio import AadyaVisiaBioEngine, MediaSourceType
from core.aadya_voice_isolate import AadyaVoiceIsolateEngine, VoiceIsolateStatus
from core.db import get_connection, init_database, query_db


class TestAadyaWave9V5Capabilities(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "aadya_w9_test.db")
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.vox = self.aadya.voice_isolate
        self.visia = self.aadya.visia_bio
        self.mirror = self.aadya.mirror_trace
        self.aegis = self.aadya.aegis_vow

        # Reference voiceprint (192-D unit vector)
        self.ref_voice = [0.0] * 192
        self.ref_voice[0] = 1.0

        # Reference ArcFace face (512-D unit vector)
        self.ref_face = [0.0] * 512
        self.ref_face[0] = 1.0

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

    # -------------------------------------------------------------------------
    # 1. Voice separation contract
    # -------------------------------------------------------------------------
    def test_01_voice_separation_contract(self):
        res = self.aadya.separate_and_denoise([0.1] * 128, noise_level_db=20.0)
        self.assertEqual(res["status"], "DENOISED")
        self.assertIn("session_id", res)
        self.assertEqual(res["model"], "MossFormer2_DeepFilterNet3_ONNX")
        self.assertEqual(res["input_noise_db"], 20.0)
        self.assertGreater(res["snr_improvement_db"], 0.0)
        self.assertGreater(res["estimated_post_snr_db"], res["input_noise_db"])
        self.assertIn("timestamp", res)

    # -------------------------------------------------------------------------
    # 2. Denoising contract
    # -------------------------------------------------------------------------
    def test_02_denoising_contract(self):
        res_low = self.aadya.separate_and_denoise([0.05] * 64, noise_level_db=10.0)
        res_high = self.aadya.separate_and_denoise([0.05] * 64, noise_level_db=30.0)
        self.assertGreaterEqual(res_low["snr_improvement_db"], 6.0)
        self.assertLessEqual(res_high["snr_improvement_db"], 24.0)
        self.assertGreater(res_high["snr_improvement_db"], res_low["snr_improvement_db"])

    # -------------------------------------------------------------------------
    # 3. Target-speaker extraction
    # -------------------------------------------------------------------------
    def test_03_target_speaker_extraction(self):
        target_vec = self._make_vector(192, 0.90)
        res = self.aadya.extract_target_speaker(
            audio_embedding_192d=target_vec,
            enrolled_voiceprint_192d=self.ref_voice,
            harmonic_liveness_score=0.95,
            is_recorded_replay=False,
            ambient_noise_db=18.0,
        )
        self.assertTrue(res["target_extracted"])
        self.assertEqual(res["status"], VoiceIsolateStatus.ISOLATED.value)
        self.assertGreaterEqual(res["target_similarity"], 0.75)
        self.assertIsNone(res["rejection_reason"])
        self.assertIsNotNone(res["provenance_digest"])

    # -------------------------------------------------------------------------
    # 4. Enrolled voiceprint matching
    # -------------------------------------------------------------------------
    def test_04_enrolled_voiceprint_matching(self):
        # Enrolled via identity_lock
        self.aadya.enroll_biometric_voice(self.ref_voice)
        match_vec = self._make_vector(192, 0.88)
        # Calling without explicit enrolled_voiceprint_192d retrieves from DB
        res = self.aadya.extract_target_speaker(
            audio_embedding_192d=match_vec,
            enrolled_voiceprint_192d=None,
            harmonic_liveness_score=0.91,
        )
        self.assertTrue(res["target_extracted"])
        self.assertEqual(res["status"], "ISOLATED")

    # -------------------------------------------------------------------------
    # 5. Voiceprint threshold enforcement (0.75)
    # -------------------------------------------------------------------------
    def test_05_voiceprint_threshold_enforcement(self):
        # 0.70 < 0.75 -> Low confidence rejection
        below_thresh = self._make_vector(192, 0.70)
        res_fail = self.aadya.extract_target_speaker(
            audio_embedding_192d=below_thresh,
            enrolled_voiceprint_192d=self.ref_voice,
            harmonic_liveness_score=0.95,
        )
        self.assertFalse(res_fail["target_extracted"])
        self.assertEqual(res_fail["status"], VoiceIsolateStatus.LOW_CONFIDENCE.value)
        self.assertEqual(res_fail["rejection_reason"], "VOICEPRINT_SIMILARITY_BELOW_0.75")

        # 0.76 >= 0.75 -> Target extracted
        above_thresh = self._make_vector(192, 0.76)
        res_pass = self.aadya.extract_target_speaker(
            audio_embedding_192d=above_thresh,
            enrolled_voiceprint_192d=self.ref_voice,
            harmonic_liveness_score=0.95,
        )
        self.assertTrue(res_pass["target_extracted"])
        self.assertEqual(res_pass["status"], VoiceIsolateStatus.ISOLATED.value)

    # -------------------------------------------------------------------------
    # 6. Acoustic harmonic liveness check
    # -------------------------------------------------------------------------
    def test_06_acoustic_harmonic_liveness_check(self):
        target_vec = self._make_vector(192, 0.95)
        # Harmonic liveness below threshold (0.70)
        res = self.aadya.extract_target_speaker(
            audio_embedding_192d=target_vec,
            enrolled_voiceprint_192d=self.ref_voice,
            harmonic_liveness_score=0.55,
        )
        self.assertFalse(res["target_extracted"])
        self.assertEqual(res["status"], VoiceIsolateStatus.SPOOF_REJECTED.value)
        self.assertEqual(res["rejection_reason"], "ACOUSTIC_REPLAY_OR_SYNTHETIC_SPOOF_DETECTED")

    # -------------------------------------------------------------------------
    # 7. Recorded-audio spoof rejection
    # -------------------------------------------------------------------------
    def test_07_recorded_audio_spoof_rejection(self):
        target_vec = self._make_vector(192, 0.99)
        # Replay detected by acoustic sensor
        res = self.aadya.extract_target_speaker(
            audio_embedding_192d=target_vec,
            enrolled_voiceprint_192d=self.ref_voice,
            harmonic_liveness_score=0.98,
            is_recorded_replay=True,
        )
        self.assertFalse(res["target_extracted"])
        self.assertEqual(res["status"], VoiceIsolateStatus.SPOOF_REJECTED.value)

    # -------------------------------------------------------------------------
    # 8. ArcFace embedding contract
    # -------------------------------------------------------------------------
    def test_08_arcface_embedding_contract(self):
        valid_face = [0.0] * 512
        valid_face[0] = 1.0
        res = self.aadya.evaluate_live_camera(valid_face)
        self.assertIn("event_id", res)
        self.assertIn("is_verified", res)
        self.assertIn("similarity", res)
        self.assertIn("greeting_info", res)
        self.assertIn("tv_safe_payload", res)
        self.assertIn("provenance_digest", res)

        # Invalid dimension must raise ValueError
        with self.assertRaises(ValueError):
            self.aadya.evaluate_live_camera([0.1] * 128)

    # -------------------------------------------------------------------------
    # 9. Face threshold 0.80 enforcement
    # -------------------------------------------------------------------------
    def test_09_face_threshold_0_80_enforcement(self):
        # 0.77 < 0.80 -> unverified
        face_fail = self._make_vector(512, 0.77)
        res_fail = self.aadya.evaluate_live_camera(face_fail)
        self.assertFalse(res_fail["is_verified"])
        self.assertLess(res_fail["similarity"], 0.80)

        # 0.82 >= 0.80 -> verified
        face_pass = self._make_vector(512, 0.82)
        res_pass = self.aadya.evaluate_live_camera(face_pass)
        self.assertTrue(res_pass["is_verified"])
        self.assertGreaterEqual(res_pass["similarity"], 0.80)

    # -------------------------------------------------------------------------
    # 10. Live camera stream contract
    # -------------------------------------------------------------------------
    def test_10_live_camera_stream_contract(self):
        face = self._make_vector(512, 0.85)
        res = self.aadya.evaluate_live_camera(face, metadata={"fps": 30, "sensor": "poco_front_cam"})
        self.assertEqual(res["media_source"], MediaSourceType.LIVE_CAMERA.value)
        self.assertTrue(res["is_verified"])

        # Check DB persistence
        rows = query_db(
            "SELECT * FROM aadya_visia_bio_events WHERE id = ?",
            (res["event_id"],),
            db_path=self.db_path,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["media_source"], "LIVE_CAMERA")

    # -------------------------------------------------------------------------
    # 11. Local gallery image contract
    # -------------------------------------------------------------------------
    def test_11_local_gallery_image_contract(self):
        face = self._make_vector(512, 0.90)
        res = self.aadya.evaluate_gallery_image(
            face,
            image_path="/storage/emulated/0/DCIM/Camera/IMG_20261117.jpg",
        )
        self.assertEqual(res["media_source"], MediaSourceType.LOCAL_GALLERY.value)
        self.assertTrue(res["is_verified"])

    # -------------------------------------------------------------------------
    # 12. Video keyframe contract
    # -------------------------------------------------------------------------
    def test_12_video_keyframe_contract(self):
        face = self._make_vector(512, 0.88)
        res = self.aadya.evaluate_video_keyframes(
            face,
            video_uri="rtsp://observatory_cam_01/stream",
            metadata={"pts_seconds": 14.5},
        )
        self.assertEqual(res["media_source"], MediaSourceType.VIDEO_KEYFRAME.value)
        self.assertTrue(res["is_verified"])

    # -------------------------------------------------------------------------
    # 13. Context-aware personal greeting
    # -------------------------------------------------------------------------
    def test_13_context_aware_personal_greeting(self):
        face_match = self._make_vector(512, 0.92)
        res = self.aadya.evaluate_live_camera(face_match)
        greeting = res["greeting_info"]
        self.assertIn("Aditya", greeting["spoken_greeting"])
        self.assertEqual(greeting["tone_register"], "SOVEREIGN_PARTNER")
        self.assertTrue(res["tv_safe_payload"]["direct_operator_to_poco"])

        # Unverified greeting
        face_stranger = self._make_vector(512, 0.30)
        res_stranger = self.aadya.evaluate_live_camera(face_stranger)
        self.assertNotIn("Aditya", res_stranger["greeting_info"]["spoken_greeting"])
        self.assertEqual(res_stranger["greeting_info"]["tone_register"], "AURA_RECEPTION")

    # -------------------------------------------------------------------------
    # 14. Fire TV Command Deck integration
    # -------------------------------------------------------------------------
    def test_14_fire_tv_command_deck_integration(self):
        face = self._make_vector(512, 0.95)
        res = self.aadya.evaluate_live_camera(face)
        tv_payload = res["tv_safe_payload"]
        self.assertEqual(tv_payload["surface"], "PRISM_AURORA_FIRETV_COMMAND_DECK")
        self.assertTrue(tv_payload["ambient_safe"])
        self.assertFalse(tv_payload["has_financial_data"])
        self.assertEqual(tv_payload["display_title"], "AADYA Observational Welcome")

    # -------------------------------------------------------------------------
    # 15. Self-OSINT scan contract
    # -------------------------------------------------------------------------
    def test_15_self_osint_scan_contract(self):
        res = self.aadya.scan_public_footprint(target_handles=["aditya0kmr"])
        self.assertEqual(res["status"], "COMPLETED")
        self.assertIn("scan_id", res)
        self.assertIn("discovered_profiles", res)
        self.assertIn("discovered_handles", res)
        self.assertIn("discovered_photos", res)
        self.assertIn("discovered_videos", res)
        self.assertIsNotNone(res["provenance_digest"])

    # -------------------------------------------------------------------------
    # 16. OSINT-ARMORY integration
    # -------------------------------------------------------------------------
    def test_16_osint_armory_integration(self):
        status = self.aadya.get_mirror_trace_status()
        self.assertTrue(status["is_initialized"])
        self.assertTrue(status["osint_armory_connected"])
        self.assertEqual(status["active_threat_level"], "LOW")

    # -------------------------------------------------------------------------
    # 17. pHash contract (64-bit / 16 hex chars)
    # -------------------------------------------------------------------------
    def test_17_phash_contract(self):
        img_data = b"RAW_AVATAR_PIXELS_FOR_TESTING_2026"
        phash_1 = self.aadya.compute_phash(img_data)
        self.assertEqual(len(phash_1), 16)
        # Deterministic
        phash_2 = self.aadya.compute_phash(img_data)
        self.assertEqual(phash_1, phash_2)

        # Hamming distance
        dist_same = self.aadya.hamming_distance(phash_1, phash_2)
        self.assertEqual(dist_same, 0)

        # Distance with flip of 1 bit
        val = int(phash_1, 16) ^ 0x1
        phash_mod = f"{val:016x}"
        dist_diff = self.aadya.hamming_distance(phash_1, phash_mod)
        self.assertEqual(dist_diff, 1)

        # Invalid length must raise ValueError
        with self.assertRaises(ValueError):
            self.aadya.hamming_distance("abc", "123")

    # -------------------------------------------------------------------------
    # 18. Public profile discovery
    # -------------------------------------------------------------------------
    def test_18_public_profile_discovery(self):
        res = self.aadya.scan_public_footprint(target_handles=["aditya0kmr"])
        profiles = res["discovered_profiles"]
        self.assertGreater(len(profiles), 0)
        p0 = profiles[0]
        self.assertEqual(p0["handle"], "aditya0kmr")
        self.assertIn("github.com", p0["profile_url"])
        self.assertGreater(p0["match_confidence"], 0.90)

    # -------------------------------------------------------------------------
    # 19. Handle discovery
    # -------------------------------------------------------------------------
    def test_19_handle_discovery(self):
        res = self.aadya.scan_public_footprint(target_handles=["aditya0kmr", "aditya_prism"])
        handles = res["discovered_handles"]
        found = {h["handle"] for h in handles}
        self.assertIn("aditya0kmr", found)
        self.assertIn("aditya_prism", found)

    # -------------------------------------------------------------------------
    # 20. Photo discovery
    # -------------------------------------------------------------------------
    def test_20_photo_discovery(self):
        ref_hash = "a1b2c3d4e5f60718"
        res = self.aadya.scan_public_footprint(
            target_handles=["aditya0kmr"],
            reference_avatar_phash=ref_hash,
        )
        photos = res["discovered_photos"]
        self.assertGreater(len(photos), 0)
        self.assertEqual(photos[0]["phash"], ref_hash)
        self.assertLessEqual(photos[0]["distance_to_reference"], 8)

    # -------------------------------------------------------------------------
    # 21. Video appearance discovery
    # -------------------------------------------------------------------------
    def test_21_video_appearance_discovery(self):
        res = self.aadya.scan_public_footprint(target_handles=["aditya0kmr"])
        videos = res["discovered_videos"]
        self.assertGreater(len(videos), 0)
        self.assertIn("PRISM AURORA", videos[0]["title"])
        self.assertTrue(videos[0]["authorized"])

    # -------------------------------------------------------------------------
    # 22. Unapproved personal media alert
    # -------------------------------------------------------------------------
    def test_22_unapproved_personal_media_alert(self):
        ref_hash = "a1b2c3d4e5f60718"
        # 1 bit difference -> Hamming distance = 1 <= 8 -> matches reference
        val = int(ref_hash, 16) ^ 0x1
        matched_hash = f"{val:016x}"
        res = self.aadya.trigger_unapproved_media_alert(
            source_url="https://leaked-images.example.com/target_photo.jpg",
            detected_phash=matched_hash,
            reference_phash=ref_hash,
        )
        self.assertEqual(res["alert_type"], MirrorAlertType.UNAPPROVED_PERSONAL_MEDIA.value)
        self.assertEqual(res["severity"], "HIGH")
        self.assertEqual(res["distance_to_reference"], 1)

    # -------------------------------------------------------------------------
    # 23. Credential-leak alert
    # -------------------------------------------------------------------------
    def test_23_credential_leak_alert(self):
        res = self.aadya.trigger_credential_leak_alert(
            breach_source="DarkWeb_BreachDB_Dump_2026",
            compromised_identifier="aditya0kmr@proton.me",
            leak_type="HASHED_PASSWORD",
        )
        self.assertEqual(res["alert_type"], MirrorAlertType.CREDENTIAL_LEAK.value)
        self.assertEqual(res["severity"], "CRITICAL")
        self.assertIn("immediate_action_required", res)

    # -------------------------------------------------------------------------
    # 24. Impersonation account alert
    # -------------------------------------------------------------------------
    def test_24_impersonation_account_alert(self):
        res = self.aadya.trigger_impersonation_account_alert(
            fake_profile_url="https://x.com/aditya0kmr_official_scam",
            mimicked_handle="aditya0kmr",
            mimicry_type="NAME_AND_AVATAR_COPY",
        )
        self.assertEqual(res["alert_type"], MirrorAlertType.IMPERSONATION_ACCOUNT.value)
        self.assertEqual(res["severity"], "HIGH")

    # -------------------------------------------------------------------------
    # 25. AEGIS-VOW enforcement
    # -------------------------------------------------------------------------
    def test_25_aegis_vow_enforcement(self):
        # Benign routine action
        res = self.aadya.evaluate_action_intent(
            action_type="ROUTINE_READ",
            details={"path": "docs/readme.md", "command": "cat"},
        )
        self.assertTrue(res["allowed"])
        self.assertEqual(res["verdict"], AegisVerdict.ALLOWED.value)
        self.assertEqual(res["domain"], "ALL_INVARIANTS_SATISFIED")

    # -------------------------------------------------------------------------
    # 26. RECOVERY VAULT snapshot enforcement
    # -------------------------------------------------------------------------
    def test_26_recovery_vault_snapshot_enforcement(self):
        # Destructive action without snapshot must be blocked
        res_blocked = self.aadya.evaluate_action_intent(
            action_type="DESTRUCTIVE_CLEANUP",
            details={"command": "rm -rf core/temp/*", "target": "filesystem"},
            has_verified_snapshot=False,
        )
        self.assertFalse(res_blocked["allowed"])
        self.assertEqual(res_blocked["verdict"], AegisVerdict.BLOCKED_RECOVERY_REQUIRED.value)
        self.assertEqual(res_blocked["domain"], HarmDomain.DATA_LOSS.value)
        self.assertTrue(res_blocked["requires_snapshot"])

        # With verified snapshot, permitted
        res_allowed = self.aadya.evaluate_action_intent(
            action_type="DESTRUCTIVE_CLEANUP",
            details={"command": "rm -rf core/temp/*", "target": "filesystem"},
            has_verified_snapshot=True,
        )
        self.assertTrue(res_allowed["allowed"])
        self.assertEqual(res_allowed["verdict"], AegisVerdict.ALLOWED.value)

    # -------------------------------------------------------------------------
    # 27. Financial exposure prevention
    # -------------------------------------------------------------------------
    def test_27_financial_exposure_prevention(self):
        # Any financial term must raise FinancialQuarantineViolationError
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.evaluate_action_intent(
                action_type="PAYMENT_GATEWAY_TRIGGER",
                details={"action": "checkout_subscription", "amount": 25.0},
            )

        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.evaluate_action_intent(
                action_type="CRYPTO_TRANSFER",
                details={"wallet": "0xABC123", "action": "buy token"},
            )

    # -------------------------------------------------------------------------
    # 28. PII exposure prevention
    # -------------------------------------------------------------------------
    def test_28_pii_exposure_prevention(self):
        # Soul file or password leak to Fire TV or external must be blocked
        res = self.aadya.evaluate_action_intent(
            action_type="BROADCAST_METRICS",
            details={"target_surface": "FIRETV_DASHBOARD", "content": "master_root_password and soul_file_dump"},
        )
        self.assertFalse(res["allowed"])
        self.assertEqual(res["verdict"], AegisVerdict.BLOCKED_PII_VIOLATION.value)
        self.assertEqual(res["domain"], HarmDomain.PII_EXPOSURE.value)

    # -------------------------------------------------------------------------
    # 29. Digest-bound audit event
    # -------------------------------------------------------------------------
    def test_29_digest_bound_audit_event(self):
        # Trigger an action and verify audit log entry with details_json
        self.aadya.trigger_credential_leak_alert(
            breach_source="TestBreach",
            compromised_identifier="test@example.com",
        )
        rows = query_db(
            "SELECT * FROM audit_log WHERE action = 'MIRROR_TRACE_SECURITY_ALERT' ORDER BY timestamp DESC LIMIT 1",
            db_path=self.db_path,
        )
        self.assertEqual(len(rows), 1)
        details = json.loads(rows[0]["details_json"])
        self.assertIn("provenance_digest", details)
        self.assertEqual(details["alert_type"], "CREDENTIAL_LEAK")

    # -------------------------------------------------------------------------
    # 30. TV-safe payload validation
    # -------------------------------------------------------------------------
    def test_30_tv_safe_payload_validation(self):
        face = self._make_vector(512, 0.90)
        res = self.aadya.evaluate_live_camera(face)
        tv_payload = res["tv_safe_payload"]
        self.assertTrue(tv_payload["ambient_safe"])
        self.assertFalse(tv_payload["has_financial_data"])
        self.assertNotIn("password", json.dumps(tv_payload).lower())
        self.assertNotIn("embedding", json.dumps(tv_payload).lower())

    # -------------------------------------------------------------------------
    # 31. Atomic transaction rollback
    # -------------------------------------------------------------------------
    def test_31_atomic_transaction_rollback(self):
        # Database transaction integrity during errors
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO aadya_mirror_authorized_handles (handle, platform, is_approved, created_at) VALUES ('rollback_test', 'test.com', 1, 100.0)"
            )
            # Simulated rollback
            conn.rollback()
        finally:
            conn.close()

        rows = query_db(
            "SELECT * FROM aadya_mirror_authorized_handles WHERE handle = 'rollback_test'",
            db_path=self.db_path,
        )
        self.assertEqual(len(rows), 0)

    # -------------------------------------------------------------------------
    # 32. Initialization failure
    # -------------------------------------------------------------------------
    def test_32_initialization_failure(self):
        # Unwritable DB path causes initialization failure
        bad_core = AadyaCrownZero(db_path="/proc/non_existent_unwriteable_dir/aadya.db")
        self.assertEqual(bad_core.voice_isolate_initialization_status, "INITIALIZATION_FAILED")
        self.assertEqual(bad_core.visia_bio_initialization_status, "INITIALIZATION_FAILED")
        self.assertEqual(bad_core.mirror_trace_initialization_status, "INITIALIZATION_FAILED")
        self.assertEqual(bad_core.aegis_vow_initialization_status, "INITIALIZATION_FAILED")

    # -------------------------------------------------------------------------
    # 33. Degraded-state handling
    # -------------------------------------------------------------------------
    def test_33_degraded_state_handling(self):
        bad_core = AadyaCrownZero(db_path="/proc/non_existent_unwriteable_dir/aadya.db")
        with self.assertRaises(RuntimeError):
            bad_core.separate_and_denoise([0.1] * 128)

        with self.assertRaises(RuntimeError):
            bad_core.evaluate_live_camera([0.1] * 512)

        with self.assertRaises(RuntimeError):
            bad_core.scan_public_footprint()

        with self.assertRaises(RuntimeError):
            bad_core.evaluate_action_intent("TEST", {})

    # -------------------------------------------------------------------------
    # 34. Backward compatibility with Waves 1–8
    # -------------------------------------------------------------------------
    def test_34_backward_compatibility_with_waves_1_8(self):
        # Wave 1 Memory Tiers
        self.assertEqual(self.aadya.memory_tiers_initialization_status, "INITIALIZED")
        # Wave 2 Future Radar v2
        self.assertEqual(self.aadya.future_radar_v2_initialization_status, "INITIALIZED")
        # Wave 3 Focus Shield
        self.assertEqual(self.aadya.focus_shield_initialization_status, "INITIALIZED")
        # Wave 4 Decision Shadowing
        self.assertEqual(self.aadya.decision_shadowing_initialization_status, "INITIALIZED")
        # Wave 5 Voice Registers
        self.assertEqual(self.aadya.voice_registers_initialization_status, "INITIALIZED")
        # Wave 6 Sovereign Staging
        self.assertEqual(self.aadya.sovereign_initialization_status, "INITIALIZED")
        # Wave 7 Soul File & Vigil
        self.assertEqual(self.aadya.soul_file_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.ambient_vigil_initialization_status, "INITIALIZED")
        # Wave 8 Identity Lock & Topology Rewire
        self.assertEqual(self.aadya.identity_lock_initialization_status, "INITIALIZED")
        self.assertEqual(self.aadya.topology_rewire_initialization_status, "INITIALIZED")

        # Test functional interop: Memory write + Soul update + Identity lock query
        eph = self.aadya.write_ephemeral(title="w9_interop", content={"message": "Testing interop with Wave 9"})
        mem = self.aadya.get_ephemeral(eph["id"])
        self.assertIsNotNone(mem)

        id_status = self.aadya.get_identity_lock_status()
        self.assertTrue(id_status["is_initialized"])

        top_status = self.aadya.get_topology_rewire_status()
        self.assertTrue(top_status["is_initialized"])

    # -------------------------------------------------------------------------
    # 35. Backward compatibility with Stage 1–15
    # -------------------------------------------------------------------------
    def test_35_backward_compatibility_with_stages_1_15(self):
        # Stage 1 Identity
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.IDENTITY_NAME, "AADYA")
        self.assertEqual(self.aadya.RANK, "CROWN-0")

        # Stage 6: Operational Readiness evaluation
        readiness = self.aadya.evaluate_operational_readiness()
        self.assertTrue(readiness["is_operational"])
        self.assertEqual(readiness["overall_status"], "NOMINAL")

        # Active goals query
        goals = self.aadya.get_active_goals()
        self.assertIsInstance(goals, list)

        # Stage 1 Financial Quarantine: Still absolute
        from core.aadya import FinancialActionType
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.TRANSFER)


if __name__ == "__main__":
    unittest.main()
