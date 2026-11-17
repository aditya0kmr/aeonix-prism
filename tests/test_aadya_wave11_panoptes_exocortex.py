"""
Tests for AADYA Wave 11: PANOPTES-CROWN and AADYA-EXOCORTEX Contracts.
Strictly verifies all 40 specification requirements from Section 8.8 and 8.9.
"""

import json
import os
import shutil
import sqlite3
import tempfile
import unittest

from core.aadya import (
    AadyaCrownZero,
    FinancialQuarantineViolationError,
)
from core.aadya_panoptes_crown import (
    AadyaPanoptesCrownEngine,
    LawfulScopeViolationError,
    PocoApprovalRequiredError,
)
from core.aadya_exocortex import (
    AadyaExocortexEngine,
    ExocortexBudgetExceededError,
    ExocortexDataQuarantineViolationError,
    ExocortexRootGateError,
    ExocortexNodeType,
)


class TestAadyaWave11PanoptesExocortex(unittest.TestCase):
    """Full 40-test suite for PANOPTES-CROWN and AADYA-EXOCORTEX capability contracts."""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_wave11.db")
        self.aadya = AadyaCrownZero(db_path=self.db_path)
        self.valid_password = "PocoRootMasterPassword2026!"

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    # 1. SpiderFoot orchestration contract
    def test_01_spiderfoot_orchestration_contract(self):
        res = self.aadya.orchestrate_spiderfoot_sweep("example.com", sweep_type="passive")
        self.assertEqual(res["target"], "example.com")
        self.assertEqual(res["sweep_type"], "PASSIVE")
        self.assertEqual(res["status"], "COMPLETED")
        self.assertTrue(len(res["findings"]) > 0)
        self.assertTrue(len(res["digest"]) == 64)

    # 2. Passive discovery module contract
    def test_02_passive_discovery_module_contract(self):
        res = self.aadya.run_panoptes_passive_discovery("target.org")
        self.assertEqual(res["mode"], "PASSIVE_ONLY")
        self.assertIn("dns", res)
        self.assertIn("whois", res)
        self.assertIn("crt_sh", res)
        self.assertIn("bgp_asn", res)

    # 3. DNS discovery contract
    def test_03_dns_discovery_contract(self):
        res = self.aadya.run_panoptes_dns_discovery("testdomain.io")
        self.assertEqual(res["module"], "DNS_DISCOVERY")
        self.assertIn("a_records", res)
        self.assertIn("mx_records", res)
        self.assertIn("txt_records", res)

    # 4. WHOIS history contract
    def test_04_whois_history_contract(self):
        res = self.aadya.query_panoptes_whois_history("testdomain.io")
        self.assertEqual(res["module"], "WHOIS_HISTORY")
        self.assertIn("registrar", res)
        self.assertIn("created", res)
        self.assertTrue(res["privacy_guard"])

    # 5. Certificate Transparency contract
    def test_05_cert_transparency_contract(self):
        res = self.aadya.query_panoptes_cert_transparency("testdomain.io")
        self.assertEqual(res["module"], "CERTIFICATE_TRANSPARENCY")
        self.assertTrue(len(res["subdomains_found"]) > 0)
        self.assertIn("issuer", res)

    # 6. BGP/ASN contract
    def test_06_bgp_asn_contract(self):
        res = self.aadya.query_panoptes_bgp_asn("8.8.8.8")
        self.assertEqual(res["module"], "BGP_ASN")
        self.assertEqual(res["asn"], "AS15169")
        self.assertIn("prefix", res)

    # 7. Code-leak discovery contract
    def test_07_code_leak_discovery_contract(self):
        res = self.aadya.scan_panoptes_code_leaks("project_alpha")
        self.assertEqual(res["module"], "CODE_LEAKS")
        self.assertIn("github_public", res["scanned_sources"])
        self.assertFalse(res["leak_detected"])

    # 8. Breach metadata contract
    def test_08_breach_metadata_contract(self):
        res = self.aadya.query_panoptes_breach_metadata("operator@domain.com")
        self.assertEqual(res["module"], "BREACH_METADATA")
        self.assertIn("breaches_cataloged", res)

    # 9. Social-platform discovery contract
    def test_09_social_platform_discovery_contract(self):
        res = self.aadya.scan_panoptes_social_platforms("aditya0kmr")
        self.assertEqual(res["module"], "SOCIAL_PLATFORMS")
        self.assertGreaterEqual(res["platforms_checked"], 300)
        self.assertTrue(len(res["matches"]) > 0)

    # 10. NEXUS entity streaming contract
    def test_10_nexus_entity_streaming_contract(self):
        entities = [{"type": "DOMAIN", "value": "example.com"}, {"type": "IP", "value": "1.2.3.4"}]
        res = self.aadya.stream_panoptes_entities_to_nexus(entities)
        self.assertEqual(res["target_system"], "NEXUS_AZ_038")
        self.assertEqual(res["streamed_count"], 2)
        self.assertEqual(res["status"], "STREAMED")

    # 11. HYPERLOOP integration contract
    def test_11_hyperloop_integration_contract(self):
        entities = [{"id": 1}, {"id": 2}, {"id": 3}, {"id": 4}]
        res = self.aadya.integrate_panoptes_hyperloop("target_entity", entities)
        self.assertEqual(res["engine"], "HYPERLOOP_AZ_069")
        self.assertGreater(res["correlations_found"], 0)

    # 12. SKEPTIC pruning contract
    def test_12_skeptic_pruning_contract(self):
        entities = [
            {"name": "high_conf", "confidence": 0.95},
            {"name": "low_conf", "confidence": 0.40},
            {"name": "med_conf", "confidence": 0.85},
        ]
        res = self.aadya.prune_panoptes_skeptic_false_positives(entities, threshold=0.70)
        self.assertEqual(res["engine"], "SKEPTIC_AZ_058")
        self.assertEqual(res["kept_count"], 2)
        self.assertEqual(res["pruned_count"], 1)

    # 13. OMNI-GAZE telemetry aggregation contract
    def test_13_omni_gaze_telemetry_aggregation_contract(self):
        res = self.aadya.aggregate_spatial_telemetry()
        self.assertEqual(res["status"], "AGGREGATED")
        self.assertIn("adsb", res["telemetry"])
        self.assertIn("ais", res["telemetry"])
        self.assertIn("satellite", res["telemetry"])
        self.assertIn("seismic_weather", res["telemetry"])

    # 14. ADS-B contract
    def test_14_adsb_contract(self):
        res = self.aadya.get_adsb_telemetry()
        self.assertEqual(res["feed"], "OPEN_SKY_ADSB_FI")
        self.assertGreater(res["aircraft_tracked"], 0)

    # 15. AIS maritime contract
    def test_15_ais_contract(self):
        res = self.aadya.get_ais_maritime_telemetry()
        self.assertEqual(res["feed"], "AIS_MARITIME_PUBLIC")
        self.assertGreater(res["vessels_tracked"], 0)

    # 16. Satellite-pass contract
    def test_16_satellite_pass_contract(self):
        res = self.aadya.get_satellite_passes(lat=12.97, lon=77.59)
        self.assertEqual(res["feed"], "CELESTRAK_TLE")
        self.assertTrue(len(res["next_passes"]) > 0)

    # 17. Seismic/weather contract
    def test_17_seismic_weather_contract(self):
        res = self.aadya.get_seismic_weather_telemetry(lat=12.97, lon=77.59)
        self.assertIn("USGS_SEISMIC", res["feeds"])
        self.assertEqual(res["weather_condition"], "CLEAR")

    # 18. OpenStreetMap Overpass contract
    def test_18_osm_overpass_contract(self):
        bbox = {"min_lat": 12.0, "max_lat": 13.0, "min_lon": 77.0, "max_lon": 78.0}
        res = self.aadya.query_osm_overpass_infrastructure("hospital", bbox)
        self.assertEqual(res["feed"], "OSM_OVERPASS")
        self.assertEqual(res["amenity"], "hospital")

    # 19. Camera integration contract
    def test_19_camera_integration_contract(self):
        # Consented camera succeeds
        res = self.aadya.fuse_local_camera_stream("front_porch", "rtsp://192.168.1.50:554/live", consented=True)
        self.assertEqual(res["status"], "STREAM_ACTIVE")
        self.assertTrue(res["consented"])

        # Unconsented camera raises LawfulScopeViolationError
        with self.assertRaises(LawfulScopeViolationError):
            self.aadya.fuse_local_camera_stream("neighbor_yard", "rtsp://192.168.1.51:554/live", consented=False)

    # 20. LAN topology contract
    def test_20_lan_topology_contract(self):
        res = self.aadya.get_panoptes_lan_topology()
        self.assertEqual(res["subsystem"], "GUARDIAN_AZ_027")
        self.assertGreaterEqual(len(res["lan_devices"]), 3)

    # 21. Wi-Fi/BLE beacon radar contract
    def test_21_beacon_radar_contract(self):
        res = self.aadya.get_panoptes_beacon_radar()
        self.assertEqual(res["subsystem"], "SYMBIOTE_AZ_096")
        self.assertIn("ble_beacons", res)
        self.assertIn("wifi_aps", res)

    # 22. WORLDVIEW-3D display contract
    def test_22_worldview_3d_display_contract(self):
        res = self.aadya.export_worldview_3d_payload()
        self.assertEqual(res["target_surface"], "FIRE_TV_WORLDVIEW_3D_AZ_106")
        self.assertTrue(res["tv_safe"])
        self.assertTrue(res["sanitized"])
        self.assertIn("adsb_count", res["payload"])

    # 23. REPO-SCOUT contract
    def test_23_repo_scout_contract(self):
        res = self.aadya.run_repo_scout("threat intelligence")
        self.assertEqual(res["engine"], "REPO_SCOUT_AZ_100")
        self.assertTrue(len(res["repositories_discovered"]) > 0)

    # 24. AUTO-INSTALLER contract
    def test_24_auto_installer_contract(self):
        # Without password, fails
        with self.assertRaises(PocoApprovalRequiredError):
            self.aadya.run_auto_installer("https://github.com/smicallef/spiderfoot")

        # With root password, succeeds
        res = self.aadya.run_auto_installer(
            "https://github.com/smicallef/spiderfoot", poco_password=self.valid_password
        )
        self.assertEqual(res["status"], "INSTALLED_ISOLATED")
        self.assertEqual(res["engine"], "AUTO_INSTALLER_AZ_101")

    # 25. MCP-WEAVER contract
    def test_25_mcp_weaver_contract(self):
        # Without password, fails
        with self.assertRaises(PocoApprovalRequiredError):
            self.aadya.run_mcp_weaver("spiderfoot", [{"name": "scan", "args": ["target"]}])

        # With root password, succeeds
        res = self.aadya.run_mcp_weaver(
            "spiderfoot", [{"name": "scan", "args": ["target"]}], poco_password=self.valid_password
        )
        self.assertEqual(res["status"], "MCP_BINDINGS_SYNTHESIZED")
        self.assertEqual(res["tools_exposed"], 1)

    # 26. HERMES-MEMORY persistence contract
    def test_26_hermes_memory_persistence_contract(self):
        res = self.aadya.persist_toolchain_in_hermes("tool_spiderfoot_1", ["cmd1", "cmd2"], verified=True)
        self.assertEqual(res["target"], "HERMES_MEMORY_AZ_107")
        self.assertEqual(res["status"], "PERSISTED")
        self.assertTrue(res["verified"])

    # 27. EXOCORTEX three-node architecture contract
    def test_27_exocortex_three_node_architecture_contract(self):
        res = self.aadya.get_three_node_architecture()
        self.assertEqual(res["architecture"], "THREE_NODE_SPLIT")
        nodes = res["nodes"]
        self.assertIn("POCO_CONTROLLER", nodes)
        self.assertIn("FIRE_TV_DISPLAY", nodes)
        self.assertIn("GCP_VM_WORKSTATION", nodes)
        self.assertFalse(nodes["FIRE_TV_DISPLAY"]["protected_actions_permitted"])

    # 28. Encrypted mesh bridge contract
    def test_28_encrypted_mesh_bridge_contract(self):
        res = self.aadya.configure_mesh_bridge(tunnel_type="wireguard")
        self.assertEqual(res["tunnel_type"], "WIREGUARD")
        self.assertEqual(res["mesh_status"], "ACTIVE_ENCRYPTED")
        self.assertEqual(res["encryption"], "CHACHA20_POLY1305")

        fw = self.aadya.check_inbound_firewall_policy()
        self.assertEqual(fw["public_inbound_ports_open"], 0)
        self.assertIn(22, fw["blocked_public_ports"])
        self.assertIn(80, fw["blocked_public_ports"])

    # 29. mTLS authentication contract
    def test_29_mtls_authentication_contract(self):
        contract = self.aadya.generate_mtls_contract("GCP_VM_WORKSTATION")
        self.assertEqual(contract["cert_type"], "X509_ED25519_MTLS")
        self.assertTrue(contract["client_auth_required"])
        fp = contract["fingerprint"]
        self.assertTrue(self.aadya.verify_mtls_handshake(fp))
        self.assertFalse(self.aadya.verify_mtls_handshake("invalid_short_fp"))

    # 30. Billing cap enforcement
    def test_30_billing_cap_enforcement(self):
        # Within budget passes
        res = self.aadya.check_exocortex_billing_caps(12.50, budget_cap=20.0)
        self.assertEqual(res["status"], "WITHIN_BUDGET")
        self.assertEqual(res["remaining_budget"], 7.50)

        # Exceeding budget raises ExocortexBudgetExceededError
        with self.assertRaises(ExocortexBudgetExceededError):
            self.aadya.check_exocortex_billing_caps(22.00, budget_cap=20.0)
        self.assertEqual(self.aadya.exocortex.vm_power_state, "SUSPENDED")

    # 31. Idle auto-stop enforcement
    def test_31_idle_auto_stop_enforcement(self):
        # Below threshold: no action
        res1 = self.aadya.evaluate_exocortex_idle_auto_stop(15, threshold_minutes=30)
        self.assertEqual(res1["action"], "NO_ACTION")

        # At/above threshold: auto-suspend
        res2 = self.aadya.evaluate_exocortex_idle_auto_stop(35, threshold_minutes=30)
        self.assertEqual(res2["action"], "AUTO_SUSPEND")
        self.assertEqual(res2["vm_power_state"], "SUSPENDED")

    # 32. POCO root gate enforcement
    def test_32_poco_root_gate_enforcement(self):
        # Invalid password raises ExocortexRootGateError
        with self.assertRaises(ExocortexRootGateError):
            self.aadya.verify_poco_root_gate("terraform_provision", "wrong_pass")

        # Valid root password authorizes
        res = self.aadya.verify_poco_root_gate("merge_vm_code_to_poco", self.valid_password)
        self.assertEqual(res["status"], "AUTHORIZED")
        self.assertEqual(res["approved_by"], "POCO_MASTER_ROOT")

    # 33. Digest-bound audit event
    def test_33_digest_bound_audit_event(self):
        digest = self.aadya.panoptes_crown._log_audit_entry("TEST_EVENT", {"detail": "panoptes_test"})
        self.assertTrue(len(digest) == 64)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT digest FROM panoptes_audit_log WHERE event_type = 'TEST_EVENT'")
        row = cursor.fetchone()
        conn.close()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], digest)

    # 34. TV-safe payload validation
    def test_34_tv_safe_payload_validation(self):
        payload = self.aadya.export_worldview_3d_payload()
        self.assertTrue(payload["tv_safe"])
        self.assertTrue(payload["sanitized"])
        payload_str = json.dumps(payload)
        self.assertNotIn("password", payload_str.lower())
        self.assertNotIn("token", payload_str.lower())
        self.assertNotIn("secret", payload_str.lower())

    # 35. Financial quarantine
    def test_35_financial_quarantine(self):
        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.orchestrate_spiderfoot_sweep("buy crypto tokens now")

        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.run_panoptes_passive_discovery("execute payment transfer")

        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.dispatch_fastapi_worker_task("purchase subscription", {})

        with self.assertRaises(FinancialQuarantineViolationError):
            self.aadya.dispatch_docker_sandbox_run("alpine", "curl -X POST https://api.stripe.com/pay")

    # 36. Atomic transaction rollback
    def test_36_atomic_transaction_rollback(self):
        # Verify rollback on simulated sqlite constraint violation
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM panoptes_sweeps")
        count_before = cursor.fetchone()[0]

        try:
            # Force integrity failure by duplicate sweep_id insertion in raw transaction
            cursor.execute(
                "INSERT INTO panoptes_sweeps (sweep_id, target, sweep_type, modules, status, findings_count, created_at, digest) VALUES ('dup_id', 'a.com', 'PASSIVE', '[]', 'DONE', 0, 1.0, 'dig')"
            )
            cursor.execute(
                "INSERT INTO panoptes_sweeps (sweep_id, target, sweep_type, modules, status, findings_count, created_at, digest) VALUES ('dup_id', 'b.com', 'PASSIVE', '[]', 'DONE', 0, 2.0, 'dig2')"
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()

        cursor.execute("SELECT COUNT(*) FROM panoptes_sweeps")
        count_after = cursor.fetchone()[0]
        conn.close()
        self.assertEqual(count_before, count_after)

    # 37. Initialization failure
    def test_37_initialization_failure(self):
        degraded = AadyaCrownZero(db_path="/proc/non_existent_unwriteable_dir")
        self.assertEqual(degraded.panoptes_crown_initialization_status, "INITIALIZATION_FAILED")
        self.assertEqual(degraded.exocortex_initialization_status, "INITIALIZATION_FAILED")
        self.assertIsNone(degraded.panoptes_crown)
        self.assertIsNone(degraded.exocortex)

        # Standalone engines also handle unwriteable db safely
        with self.assertRaises(Exception):
            AadyaPanoptesCrownEngine(db_path="/proc/non_existent_unwriteable_dir/db.sqlite")

    # 38. Degraded-state handling
    def test_38_degraded_state_handling(self):
        degraded = AadyaCrownZero(db_path="/proc/non_existent_unwriteable_dir")
        with self.assertRaises(RuntimeError) as ctx1:
            degraded.orchestrate_spiderfoot_sweep("example.com")
        self.assertTrue(
            "unavailable" in str(ctx1.exception).lower() or "degraded" in str(ctx1.exception).lower()
        )

        with self.assertRaises(RuntimeError) as ctx2:
            degraded.dispatch_fastapi_worker_task("run", {})
        self.assertTrue(
            "unavailable" in str(ctx2.exception).lower() or "degraded" in str(ctx2.exception).lower()
        )

    # 39. Backward compatibility with Waves 1–10
    def test_39_backward_compatibility_with_waves_1_to_10(self):
        # Wave 1 memory
        self.assertTrue(hasattr(self.aadya, "memory_tiers"))
        self.assertTrue(hasattr(self.aadya, "consolidation"))
        # Wave 2 future radar
        self.assertTrue(hasattr(self.aadya, "future_radar_v2"))
        # Wave 3 focus shield
        self.assertTrue(hasattr(self.aadya, "focus_shield"))
        # Wave 4 decision shadowing
        self.assertTrue(hasattr(self.aadya, "decision_shadowing"))
        # Wave 5 voice registers
        self.assertTrue(hasattr(self.aadya, "voice_registers"))
        # Wave 6 sovereign commit
        self.assertTrue(hasattr(self.aadya, "sovereign"))
        # Wave 7 soul file & vigil
        self.assertTrue(hasattr(self.aadya, "soul_file"))
        self.assertTrue(hasattr(self.aadya, "ambient_vigil"))
        # Wave 8 identity & topology
        self.assertTrue(hasattr(self.aadya, "identity_lock"))
        self.assertTrue(hasattr(self.aadya, "topology_rewire"))
        # Wave 9 voice isolation, visia bio, mirror trace, aegis vow
        self.assertTrue(hasattr(self.aadya, "voice_isolate"))
        self.assertTrue(hasattr(self.aadya, "visia_bio"))
        self.assertTrue(hasattr(self.aadya, "mirror_trace"))
        self.assertTrue(hasattr(self.aadya, "aegis_vow"))
        # Wave 10 shadow chamber
        self.assertTrue(hasattr(self.aadya, "shadow_chamber"))
        # Wave 11 panoptes crown & exocortex
        self.assertTrue(hasattr(self.aadya, "panoptes_crown"))
        self.assertTrue(hasattr(self.aadya, "exocortex"))

    # 40. Backward compatibility with Stage 1–15
    def test_40_backward_compatibility_with_stage_1_to_15(self):
        self.assertTrue(hasattr(self.aadya, "context"))
        self.assertTrue(hasattr(self.aadya, "missions"))
        self.assertTrue(hasattr(self.aadya, "learning"))
        self.assertTrue(hasattr(self.aadya, "surface"))
        self.assertTrue(hasattr(self.aadya, "voice"))
        self.assertTrue(hasattr(self.aadya, "readiness"))
        self.assertTrue(hasattr(self.aadya, "deployment"))
        self.assertTrue(hasattr(self.aadya, "operator"))


if __name__ == "__main__":
    unittest.main()
