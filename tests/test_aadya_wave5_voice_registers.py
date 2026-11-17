"""
Tests for AADYA PRIME Wave 5: Adaptive Voice Cognitive Registers.
Strict source: Agents-That-Are-Important-1.pdf, Section 8.1, Upgrade Pillar 5.

Covers all 24 required test cases:
1. Coding register selection
2. Exam revision register selection
3. Living-room Fire TV register selection
4. Unknown context fallback
5. Coding response transformation
6. Exam response transformation
7. Living-room response transformation
8. Factual content preservation
9. Evidence reference preservation
10. TV-safe constraint enforcement
11. Bounded response length
12. One-response-at-a-time ownership
13. AADYA ownership preservation
14. VOX transport ownership preservation
15. ECHO correction recording
16. ECHO preference persistence
17. Preference matrix inspection
18. Digest-bound audit event
19. Financial quarantine
20. Atomic transaction rollback
21. Initialization failure
22. Degraded-state handling
23. Backward compatibility with Waves 1–4
24. Backward compatibility with Stage 1–15
"""

import json
import os
import tempfile
import time
import unittest

from core.aadya import (
    AadyaCrownZero,
    FinancialActionType,
    FinancialQuarantineViolationError,
)
from core.aadya_voice_registers import (
    AadyaVoiceRegistersEngine,
    CognitiveRegister,
    VerbosityLevel,
)
from core.db import init_database, query_db


class TestAadyaWave5VoiceRegisters(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_vault_wave5.db")
        init_database(self.db_path)
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.engine = self.aadya.voice_registers
        self.assertIsNotNone(self.engine)

    def tearDown(self):
        self.temp_dir.cleanup()

    # 1. Coding register selection
    def test_01_coding_register_selection(self):
        ctx = {"active_window": "Termux: vim core/aadya.py", "task_type": "debugging"}
        sel = self.aadya.select_voice_register(ctx)
        self.assertEqual(sel["selected_register"], CognitiveRegister.CODING_TROUBLESHOOTING.value)
        self.assertEqual(sel["context_mode"], "CODING")

    # 2. Exam revision register selection
    def test_02_exam_revision_register_selection(self):
        ctx = {"task_type": "exam_revision", "study_mode": True}
        sel = self.aadya.select_voice_register(ctx)
        self.assertEqual(sel["selected_register"], CognitiveRegister.EXAM_REVISION.value)
        self.assertEqual(sel["context_mode"], "EXAM")

    # 3. Living-room Fire TV register selection
    def test_03_living_room_fire_tv_register_selection(self):
        ctx = {"surface": "FIRE_TV", "location": "living_room"}
        sel = self.aadya.select_voice_register(ctx)
        self.assertEqual(sel["selected_register"], CognitiveRegister.LIVING_ROOM_FIRE_TV.value)
        self.assertEqual(sel["context_mode"], "FIRE_TV")

    # 4. Unknown context fallback
    def test_04_unknown_context_fallback(self):
        ctx = {"random_variable": 42}
        sel = self.aadya.select_voice_register(ctx)
        self.assertEqual(sel["selected_register"], CognitiveRegister.DEFAULT_FALLBACK.value)
        self.assertEqual(sel["context_mode"], "GENERAL")

    # 5. Coding response transformation
    def test_05_coding_response_transformation(self):
        raw = "Hello! Starlette test client deprecation warning detected. Install httpx2. Fix test fixture import."
        res = self.aadya.transform_voice_response(
            raw,
            register=CognitiveRegister.CODING_TROUBLESHOOTING
        )
        speech = res["transformed_speech"]
        self.assertIn("•", speech)
        self.assertNotIn("Hello!", speech)
        self.assertIn("Starlette", speech)

    # 6. Exam response transformation
    def test_06_exam_response_transformation(self):
        raw = "Transformers use multi-head self-attention whereas state-space models compute recurrence in linear time."
        res = self.aadya.transform_voice_response(
            raw,
            register=CognitiveRegister.EXAM_REVISION
        )
        speech = res["transformed_speech"]
        self.assertTrue("Recall" in speech or "checkpoint" in speech)
        self.assertIn("Transformers", speech)

    # 7. Living-room response transformation
    def test_07_living_room_response_transformation(self):
        raw = "All 4 backup jobs completed successfully without errors."
        res = self.aadya.transform_voice_response(
            raw,
            register=CognitiveRegister.LIVING_ROOM_FIRE_TV,
            surface="FIRE_TV"
        )
        speech = res["transformed_speech"]
        self.assertIn("Here is the overview", speech)
        self.assertIn("progressing steadily", speech)

    # 8. Factual content preservation
    def test_08_factual_content_preservation(self):
        raw = "Node 192.168.1.5 reported packet loss at 14:02 UTC."
        res = self.aadya.transform_voice_response(
            raw,
            register=CognitiveRegister.CODING_TROUBLESHOOTING
        )
        self.assertIn("14:02", res["transformed_speech"])
        self.assertIn("packet loss", res["transformed_speech"])

    # 9. Evidence reference preservation
    def test_09_evidence_reference_preservation(self):
        raw = "Kernel watchdog trigger verified [ref:hist_software_01] with evidence [Source:audit_log_4]."
        res = self.aadya.transform_voice_response(
            raw,
            register=CognitiveRegister.CODING_TROUBLESHOOTING,
            evidence_links=["https://aeonix.local/doc/3"]
        )
        links = res["preserved_evidence_links"]
        self.assertTrue(any("hist_software_01" in l for l in links))
        self.assertTrue(any("audit_log_4" in l for l in links))
        self.assertTrue(any("https://aeonix.local/doc/3" in l for l in links))

    # 10. TV-safe constraint enforcement
    def test_10_tv_safe_constraint_enforcement(self):
        raw = "Debug session running from /data/data/com.termux/files/home/secret_keys.json with token 4f9e8a7b6c5d4e3f2a1b0c9d8e7f6a5b"
        res = self.aadya.transform_voice_response(
            raw,
            register=CognitiveRegister.LIVING_ROOM_FIRE_TV,
            surface="FIRE_TV"
        )
        speech = res["transformed_speech"]
        self.assertNotIn("/data/data/com.termux", speech)
        self.assertNotIn("4f9e8a7b6c5d4e3f2a1b0c9d8e7f6a5b", speech)
        self.assertTrue(res["is_tv_safe"])

    # 11. Bounded response length
    def test_11_bounded_response_length(self):
        long_text = "This is a very detailed sentence explaining system internals. " * 20
        res = self.aadya.transform_voice_response(
            long_text,
            register=CognitiveRegister.DEFAULT_FALLBACK
        )
        self.assertLessEqual(len(res["transformed_speech"]), 320)
        self.assertTrue(res["transformed_speech"].endswith("..."))

    # 12. One-response-at-a-time ownership
    def test_12_one_response_at_a_time_ownership(self):
        # When lock is acquired, another attempt in another thread or simultaneous call must fail closed
        with self.engine._speech_lock:
            with self.assertRaises(RuntimeError) as ctx:
                self.engine.transform_response("Test concurrent prompt", register="CODING_TROUBLESHOOTING")
            self.assertIn("VoiceBusyError", str(ctx.exception))

    # 13. AADYA ownership preservation
    def test_13_aadya_ownership_preservation(self):
        res = self.aadya.transform_voice_response(
            "System telemetry synchronized.",
            register=CognitiveRegister.DEFAULT_FALLBACK
        )
        self.assertEqual(res["cognitive_owner"], "AZ-001_AADYA")

    # 14. VOX transport ownership preservation
    def test_14_vox_transport_ownership_preservation(self):
        res = self.aadya.transform_voice_response(
            "Audio pipeline ready.",
            register=CognitiveRegister.DEFAULT_FALLBACK
        )
        self.assertEqual(res["transport_agent"], "AZ-067_VOX")
        self.assertEqual(res["voice_profile"], "en_IN-spicor-medium")

    # 15. ECHO correction recording
    def test_15_echo_correction_recording(self):
        corr = self.aadya.record_echo_voice_preference(
            context_mode="CODING",
            register_style=CognitiveRegister.CODING_TROUBLESHOOTING,
            verbosity_level=VerbosityLevel.CONCISE,
            reason="User prefers zero filler during terminal sessions"
        )
        self.assertEqual(corr["context_mode"], "CODING")
        self.assertEqual(corr["register_style"], "CODING_TROUBLESHOOTING")
        self.assertEqual(corr["provenance_source"], "ECHO_AZ021_CORRECTION")

    # 16. ECHO preference persistence
    def test_16_echo_preference_persistence(self):
        self.aadya.record_echo_voice_preference(
            context_mode="CUSTOM_FLOW",
            register_style=CognitiveRegister.EXAM_REVISION,
            verbosity_level=VerbosityLevel.DETAILED,
            socratic_enabled=True
        )
        matrix = self.aadya.get_active_voice_preference_matrix()
        self.assertIn("CUSTOM_FLOW", matrix)
        self.assertEqual(matrix["CUSTOM_FLOW"]["register_style"], "EXAM_REVISION")
        self.assertTrue(matrix["CUSTOM_FLOW"]["socratic_enabled"])

    # 17. Preference matrix inspection
    def test_17_preference_matrix_inspection(self):
        matrix = self.aadya.get_active_voice_preference_matrix()
        self.assertIn("CODING", matrix)
        self.assertIn("EXAM", matrix)
        self.assertIn("FIRE_TV", matrix)
        self.assertIn("GENERAL", matrix)
        for mode, data in matrix.items():
            self.assertIn("register_style", data)
            self.assertIn("sha256_digest", data)

    # 18. Digest-bound audit event
    def test_18_digest_bound_audit_event(self):
        res = self.aadya.transform_voice_response(
            "Verifying SHA-256 provenance in voice synthesis.",
            register=CognitiveRegister.DEFAULT_FALLBACK
        )
        self.assertEqual(len(res["sha256_digest"]), 64)
        audit_rows = query_db(
            "SELECT action, target, details_json FROM audit_log WHERE target = ?",
            (res["transform_id"],),
            db_path=self.db_path
        )
        self.assertTrue(len(audit_rows) >= 1)
        details = json.loads(audit_rows[0][2])
        self.assertEqual(details["sha256_digest"], res["sha256_digest"])

    # 19. Financial quarantine
    def test_19_financial_quarantine(self):
        with self.assertRaises(ValueError) as ctx:
            self.aadya.transform_voice_response(
                "Authorize Bitcoin crypto purchase now",
                register=CognitiveRegister.DEFAULT_FALLBACK
            )
        self.assertIn("FINANCIAL_QUARANTINE_TRIGGERED", str(ctx.exception))

    # 20. Atomic transaction rollback
    def test_20_atomic_transaction_rollback(self):
        with self.assertRaises(ValueError):
            self.engine.record_echo_voice_preference(
                context_mode="",
                register_style="INVALID_REG"
            )

    # 21. Initialization failure
    def test_21_initialization_failure(self):
        bad_engine = AadyaVoiceRegistersEngine(db_path="/proc/illegal_voice_path")
        self.assertFalse(bad_engine.is_initialized)
        self.assertEqual(bad_engine.initialization_status, "INITIALIZATION_FAILED")
        with self.assertRaises(RuntimeError):
            bad_engine.select_register()

    # 22. Degraded-state handling
    def test_22_degraded_state_handling(self):
        self.engine.set_echo_connection(False)
        e_status = self.engine.get_echo_integration_status()
        self.assertEqual(e_status["status"], "DEGRADED")
        self.assertFalse(e_status["synced"])

        self.engine.set_vox_connection(False)
        v_status = self.engine.get_vox_integration_status()
        self.assertEqual(v_status["status"], "DEGRADED")
        self.assertFalse(v_status["synced"])

        with self.assertRaises(RuntimeError) as ctx:
            self.engine.transform_response("Hello", register="DEFAULT_FALLBACK")
        self.assertIn("degraded state", str(ctx.exception))

    # 23. Backward compatibility with Waves 1–4
    def test_23_backward_compatibility_with_waves_1_4(self):
        # Wave 1 memory
        mem = self.aadya.write_ephemeral("w5_check", {"tier": "ephemeral"}, ttl_seconds=60)
        self.assertEqual(mem["tier"], "EPHEMERAL")

        # Wave 2 future radar
        dl = self.aadya.ingest_deadline(title="W5 Radar Test", category="PROJECT_DEADLINE", target_epoch=time.time() + 86400)
        self.assertIsNotNone(dl["id"])

        # Wave 3 focus shield
        f_sess = self.aadya.start_focus_session(focus_type="EXPLICIT_FOCUS")
        self.assertTrue(f_sess["is_active"])

        # Wave 4 decision shadowing
        dec = self.aadya.shadow_decision(domain="SOFTWARE", title="W5 Shadow", decision_summary="Testing compatibility")
        self.assertEqual(dec["status"], "SHADOWED")

    # 24. Backward compatibility with Stage 1–15
    def test_24_backward_compatibility_with_stage_1_15(self):
        # Stage 1 Identity
        self.assertEqual(self.aadya.IDENTITY_ID, "AZ-001")
        self.assertEqual(self.aadya.RANK, "CROWN-0")

        # Stage 1 Financial quarantine
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.enforce_financial_quarantine(FinancialActionType.PAYMENT, {"amount": 75})

        # Stage 6 Voice command processing compatibility
        res = self.aadya.voice.classify_voice_intent("What is my morning briefing?")
        self.assertEqual(res["intent"], "BRIEFING_REQUEST")


if __name__ == "__main__":
    unittest.main()
