import asyncio
import sys
import unittest
from unittest.mock import patch

REPO_ROOT = "/data/data/com.termux/files/home/aeonix-prism"
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import core.server as server


class UiCommandLaneTestCase(unittest.TestCase):
    """Reflex lane must only push whitelisted, surface-only UI commands."""

    def test_tab_whitelist_is_bounded(self):
        self.assertEqual(server._UI_COMMAND_TABS["apps"], "APPLICATIONS")
        self.assertEqual(server._UI_COMMAND_TABS["home"], "HOME")
        self.assertNotIn("approve", server._UI_COMMAND_TABS)
        self.assertNotIn("execute", server._UI_COMMAND_TABS)

    def _run_pipeline(self, action, captured):
        async def fake_broadcast(message):
            captured.append(message)

        async def scenario():
            with patch.object(server, "match_fast_path", return_value=(action, 0.99)), \
                 patch.object(server, "execute_fast_path", return_value={
                     "success": True, "action": action,
                     "speech": "ok", "layout_intent": {"screen": "living_surface"}
                 }), \
                 patch.object(server, "broadcast_message", fake_broadcast):
                await server.process_intent_pipeline("test directive")

        asyncio.run(scenario())

    def test_mode_workspace_emits_display_command(self):
        captured = []
        self._run_pipeline("mode_workspace", captured)
        commands = [m for m in captured if m.get("type") == "ui_command"]
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0]["command"], "display")
        self.assertEqual(commands[0]["mode"], "workspace")

    def test_mode_media_emits_navigate_command(self):
        captured = []
        self._run_pipeline("mode_media", captured)
        commands = [m for m in captured if m.get("type") == "ui_command"]
        self.assertEqual(len(commands), 1)
        self.assertEqual(commands[0]["command"], "navigate")
        self.assertEqual(commands[0]["tab"], "MEDIA")

    def test_unknown_mode_emits_no_command(self):
        captured = []
        self._run_pipeline("mode_approve_transfer", captured)
        self.assertEqual([m for m in captured if m.get("type") == "ui_command"], [])

    def test_reflex_phrases_resolve_to_display_modes(self):
        from aeonix.core.fast_path import match_fast_path
        self.assertEqual(match_fast_path("switch to workspace")[0], "mode_workspace")
        self.assertEqual(match_fast_path("entertainment mode")[0], "mode_entertainment")
        self.assertIsNone(match_fast_path("approve the transfer"))


if __name__ == "__main__":
    unittest.main()
