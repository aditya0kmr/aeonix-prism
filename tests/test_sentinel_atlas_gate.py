import os
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ["AEONIX_TEST_MODE"] = "1"


class TestSentinelAtlasGate(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        os.environ["AEONIX_SECRETS_DIR"] = self._tmpdir.name

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_argon2_fail_closed_when_missing_or_non_argon2id_hash(self):
        import argon2
        from core.aadya_sovereign import AadyaSovereignEngine

        eng = AadyaSovereignEngine(db_path=os.path.join(self._tmpdir.name, "test.db"))
        pwd = "super-secure-poco-root-passphrase-2026"
        valid_hash = argon2.PasswordHasher().hash(pwd)

        # Valid Argon2id passes
        self.assertTrue(eng.verify_password_contract(pwd, stored_hash=valid_hash))

        # Missing stored_hash or non-$argon2id$ hash MUST fail closed
        self.assertFalse(eng.verify_password_contract(pwd, stored_hash=None))
        self.assertFalse(eng.verify_password_contract(pwd, stored_hash="plain_sha256_deadbeef"))

        # Missing argon2 module MUST fail closed (never fall back to len >= 16)
        with patch.dict(sys.modules, {"argon2": None}):
            self.assertFalse(eng.verify_password_contract(pwd, stored_hash=valid_hash))

    def test_single_use_nonce_consumption_and_lavender_r4_blocked(self):
        import argon2
        from starlette.testclient import TestClient
        from core.aadya_sovereign import AadyaSovereignEngine
        from core.auth import ROLE_LAVENDER_CLIENT, issue_device_token
        from core.db import init_database
        from core.server import app

        tx_db = os.path.join(self._tmpdir.name, "tx.db")
        init_database(tx_db)
        eng = AadyaSovereignEngine(db_path=tx_db)
        pwd = "super-secure-poco-root-passphrase-2026"
        stored_hash = argon2.PasswordHasher().hash(pwd)

        target_file = os.path.join(self._tmpdir.name, "sentinel_policy.json")
        with open(target_file, "w") as f:
            f.write('{"tier": "R4"}')
        staged = eng.stage_transaction(
            subsystem="sentinel_policy",
            transaction_type="REGISTRY_CHANGE",
            target_path=target_file,
            original_content='{"tier": "R4"}',
            proposed_content='{"tier": "R5"}',
        )
        staged_id = staged["staged_id"]
        challenge = eng.generate_root_commit_challenge(staged_id)
        nonce = challenge["nonce"]

        # First commit succeeds
        res1 = eng.verify_and_commit(
            staged_id=staged_id,
            operator_password=pwd,
            nonce=nonce,
            current_payload=None,
            stored_hash=stored_hash,
        )
        self.assertTrue(res1.get("success") or res1.get("status") == "COMMITTED")

        # Replayed nonce MUST raise ValueError
        with self.assertRaises(ValueError):
            eng.verify_and_commit(
                staged_id=staged_id,
                operator_password=pwd,
                nonce=nonce,
                current_payload=None,
                stored_hash=stored_hash,
            )

        # Lavender client MUST be blocked (403) from /api/sentinel/resolve
        lavender_tok = issue_device_token("redmi_lavender", ROLE_LAVENDER_CLIENT)
        client = TestClient(app)
        resp = client.post(
            "/api/sentinel/resolve",
            headers={"Authorization": f"Bearer {lavender_tok}"},
            json={"request_id": "req-1", "approved": True},
        )
        self.assertEqual(resp.status_code, 403)

    def test_ram_guard_16_proc_and_500mb_rss_and_zero_firetv_in_atlas_watch(self):
        from core import atlas_watch, ram_guard

        with patch("core.ram_guard.get_child_process_count", return_value=16):
            res = ram_guard.check_ram_guard()
            self.assertFalse(res["process_limit_ok"])

        with patch("core.ram_guard.get_process_rss_mb", return_value=512.0):
            res = ram_guard.check_ram_guard()
            self.assertFalse(res["rss_limit_ok"])
            self.assertFalse(res["is_safe"])

        # Zero Fire TV ADB hardcoded targets in atlas_watch
        self.assertFalse(hasattr(atlas_watch, "DEFAULT_FIRETV_ADB_TARGET"))
        self.assertFalse(hasattr(atlas_watch, "FIRETV_COMPONENT"))


if __name__ == "__main__":
    unittest.main()
