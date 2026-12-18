import json
import unittest
from unittest.mock import patch

from app.podman_inspector import inspect_podman


class PodmanInspectorTests(unittest.TestCase):
    @patch("app.podman_inspector.shutil.which", return_value=None)
    def test_reports_missing_podman_without_subprocess(self, _):
        with patch("app.podman_inspector.subprocess.run") as run:
            result = inspect_podman()
        run.assert_not_called()
        self.assertFalse(result["available"])
        self.assertEqual(result["rootless"], "unknown")
        self.assertFalse(result["runtime_mutations_performed"])

    @patch("app.podman_inspector.shutil.which", return_value="/usr/bin/podman")
    @patch("app.podman_inspector.subprocess.run")
    def test_reports_rootless_security_metadata(self, run, _):
        version = {"Client": {"Version": "5.4.0"}}
        info = {"host": {"security": {
            "rootless": True, "seccompEnabled": True,
            "apparmorEnabled": False, "selinuxEnabled": False,
        }}}
        run.side_effect = [
            type("Result", (), {"returncode": 0, "stdout": json.dumps(version), "stderr": ""})(),
            type("Result", (), {"returncode": 0, "stdout": json.dumps(info), "stderr": ""})(),
        ]
        result = inspect_podman()
        self.assertTrue(result["available"])
        self.assertEqual(result["version"], "5.4.0")
        self.assertIs(result["rootless"], True)
        self.assertEqual(result["security"]["seccomp"], "enabled")
        self.assertEqual(result["security"]["apparmor"], "disabled")
        self.assertEqual(run.call_args_list[0].args[0], ["/usr/bin/podman", "version", "--format", "json"])
        self.assertEqual(run.call_args_list[1].args[0], ["/usr/bin/podman", "info", "--format", "json"])
        for call in run.call_args_list:
            self.assertFalse(call.kwargs.get("shell", False))

    @patch("app.podman_inspector.shutil.which", return_value="/usr/bin/podman")
    @patch("app.podman_inspector.subprocess.run")
    def test_unknown_rootless_on_bad_json(self, run, _):
        run.side_effect = [
            type("Result", (), {"returncode": 0, "stdout": "{}", "stderr": ""})(),
            type("Result", (), {"returncode": 0, "stdout": "not-json", "stderr": ""})(),
        ]
        result = inspect_podman()
        self.assertEqual(result["rootless"], "unknown")
        self.assertEqual(result["capability_status"], "unparseable_info")

    @patch("app.podman_inspector.shutil.which", return_value="/usr/bin/podman")
    @patch("app.podman_inspector.subprocess.run")
    def test_rootful_runtime_is_not_a_candidate(self, run, _):
        run.side_effect = [
            type("Result", (), {"returncode": 0, "stdout": "{}", "stderr": ""})(),
            type("Result", (), {"returncode": 0, "stdout": json.dumps({"host": {"security": {"rootless": False}}}), "stderr": ""})(),
        ]
        result = inspect_podman()
        self.assertEqual(result["rootless"], False)
        self.assertEqual(result["capability_status"], "rootful_runtime_detected")

    @patch("app.podman_inspector.shutil.which", return_value="/usr/bin/podman")
    @patch("app.podman_inspector.subprocess.run")
    def test_nonzero_info_exit_is_reported(self, run, _):
        run.side_effect = [
            type("Result", (), {"returncode": 0, "stdout": "{}", "stderr": ""})(),
            type("Result", (), {"returncode": 125, "stdout": "", "stderr": "cannot connect"})(),
        ]
        result = inspect_podman()
        self.assertEqual(result["capability_status"], "podman_info_failed")
        self.assertEqual(result["rootless"], "unknown")


if __name__ == "__main__":
    unittest.main()
