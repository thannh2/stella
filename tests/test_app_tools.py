"""App tool loop tests: fake inventory, mock HTTP, no Windows launches."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog
from core_brain.app_launcher import LaunchResult
from core_brain.app_tools import AppToolSession
from core_brain.task_manager import TaskManager


def call(name, args, call_id="call_1"):
    return {"id": call_id, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


class ToolSessionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = AppCatalog([{"Name": "Spotify", "AppID": "music"}])
        self.app = self.catalog.apps[0]
        self.confirm = MagicMock(return_value=True)
        self.manager = TaskManager()
        execution = self.manager.begin("Open Spotify")
        self.session = AppToolSession(self.confirm, task_manager=self.manager, task_id=execution.id)
        self.discover = patch("core_brain.app_tools.AppCatalog.discover", return_value=self.catalog).start()
        self.resolve = patch("core_brain.app_tools.resolve_app", return_value=self.app).start()
        self.open = patch("core_brain.app_tools.open_app",
                          return_value=LaunchResult(self.app.id, self.app.name)).start()
        self.addCleanup(patch.stopall)

    def find(self):
        return self.session.dispatch("find_apps", '{"query":"spotify"}')

    def launch(self):
        return self.session.dispatch("open_app", json.dumps({"app_id": self.app.id}))

    def test_id_not_found_this_turn_cannot_launch(self):
        self.assertEqual(self.launch()["status"], "error")
        self.open.assert_not_called()
        self.confirm.assert_not_called()

    def test_unique_match_and_human_approval_allow_one_launch(self):
        self.find()
        self.assertEqual(self.launch()["status"], "launch_requested")
        self.assertEqual(self.launch()["status"], "error")
        self.open.assert_called_once()
        self.assertEqual(self.open.call_args.args[0], self.app.id)
        self.confirm.assert_called_once()

    def test_ambiguous_matches_do_not_grant_opening(self):
        self.catalog.apps += AppCatalog([{"Name": "Spotify Tools", "AppID": "other"}]).apps
        self.assertTrue(self.find()["ambiguous"])
        self.assertEqual(self.launch()["status"], "error")
        self.open.assert_not_called()

    def test_human_decline_prevents_all_launch_attempts(self):
        self.confirm.return_value = False
        self.find()
        self.assertEqual(self.launch()["status"], "cancelled")
        self.assertEqual(self.launch()["status"], "error")
        self.open.assert_not_called()
        self.confirm.assert_called_once()

    def test_truthy_string_cannot_substitute_for_boolean_approval(self):
        self.confirm.return_value = "yes"
        self.find()
        self.assertEqual(self.launch()["status"], "cancelled")
        self.open.assert_not_called()

    def test_previous_session_results_are_not_launch_authority(self):
        self.find()
        other = AppToolSession(self.confirm)
        self.assertEqual(other.dispatch("open_app", json.dumps({"app_id": self.app.id}))["status"], "error")
        self.open.assert_not_called()

    def test_tools_follow_search_and_confirmation_state(self):
        self.assertEqual([t["function"]["name"] for t in self.session.available_tools()], ["find_apps"])
        self.find()
        tools = self.session.available_tools()
        self.assertEqual(tools[1]["function"]["parameters"]["properties"]["app_id"]["enum"], [self.app.id])
        tools[1]["function"]["parameters"]["properties"]["app_id"]["enum"].clear()
        self.assertTrue(self.session.available_tools()[1]["function"]["parameters"]["properties"]["app_id"]["enum"])
        self.launch()
        self.assertEqual(self.session.available_tools(), [])

    def test_new_search_revokes_previous_match(self):
        self.find()
        self.session.dispatch("find_apps", '{"query":"unknown"}')
        self.assertEqual(self.launch()["status"], "error")
        self.open.assert_not_called()

    def test_successful_search_clears_recoverable_error(self):
        self.launch()
        self.assertTrue(self.session.last_error)
        self.find()
        self.assertEqual(self.session.last_error, "")

    def test_unknown_tools_bad_json_and_extra_parameters_are_rejected(self):
        for name, args in [("run_shell", "{}"), ("open_app", "invalid"),
                           ("find_apps", "[]"), ("find_apps", '{"query":"spotify","command":"calc"}')]:
            self.assertEqual(self.session.dispatch(name, args)["status"], "error")
        self.open.assert_not_called()


if __name__ == "__main__":
    unittest.main()
