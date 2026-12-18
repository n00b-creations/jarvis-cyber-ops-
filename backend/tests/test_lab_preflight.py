import unittest
from unittest.mock import patch

from app.lab_preflight import inspect_lab_isolation


class LabPreflightTests(unittest.TestCase):
    @patch("app.lab_preflight.inspect_podman", return_value={"available": True, "rootless": True})
    @patch("app.lab_preflight._link", side_effect=["net:[100]", "net:[1]"])
    @patch("app.lab_preflight._subid_range", return_value=True)
    @patch("app.lab_preflight._mapping", side_effect=[[(0, 1000, 1)], [(0, 1000, 1)]])
    @patch("app.lab_preflight._read")
    @patch("app.lab_preflight.os.getgid", return_value=1000)
    @patch("app.lab_preflight.os.getuid", return_value=1000)
    @patch("app.lab_preflight.pwd.getpwuid")
    def test_reports_read_only_candidate_when_all_observations_pass(
        self, getpwuid, getuid, getgid, read, mapping, subid, link, podman
    ):
        getpwuid.return_value.pw_name = "operator"
        def read_value(path):
            if path == "/proc/self/attr/current":
                return "profile (enforce)"
            if path == "/proc/self/status":
                return "Name:\ttest\nSeccomp:\t2"
            if path == "/sys/fs/cgroup/cgroup.controllers":
                return "cpu memory pids"
            return None
        read.side_effect = read_value

        result = inspect_lab_isolation()
        self.assertEqual(result["overall_status"], "ready")
        self.assertFalse(result["host_configuration_changed"])
        self.assertFalse(result["runtime_mutations_performed"])
        self.assertFalse(result["runtime_provisioning_enabled"])
        self.assertTrue(all(item["status"] == "pass" for item in result["checks"]))
        podman.assert_called_once_with()

    @patch("app.lab_preflight.inspect_podman", return_value={"available": False, "rootless": "unknown"})
    @patch("app.lab_preflight._link", return_value=None)
    @patch("app.lab_preflight._subid_range", return_value=False)
    @patch("app.lab_preflight._mapping", return_value=None)
    @patch("app.lab_preflight._read", return_value=None)
    @patch("app.lab_preflight.os.getgid", return_value=1000)
    @patch("app.lab_preflight.os.getuid", return_value=1000)
    @patch("app.lab_preflight.pwd.getpwuid")
    def test_missing_observations_are_unknown_and_missing_ranges_fail(
        self, getpwuid, getuid, getgid, read, mapping, subid, link, podman
    ):
        getpwuid.return_value.pw_name = "operator"
        result = inspect_lab_isolation()
        self.assertEqual(result["overall_status"], "blocked")
        states = {item["id"]: item["status"] for item in result["checks"]}
        self.assertEqual(states["uid_namespace_mapping"], "unknown")
        self.assertEqual(states["subordinate_uid_range"], "fail")
        self.assertEqual(states["podman_rootless_metadata"], "unknown")

    @patch("app.lab_preflight.inspect_podman", return_value={"available": True, "rootless": False})
    @patch("app.lab_preflight._link", side_effect=["net:[1]", "net:[1]"])
    @patch("app.lab_preflight._subid_range", return_value=True)
    @patch("app.lab_preflight._mapping", side_effect=[[(0, 1000, 1)], [(0, 1000, 1)]])
    @patch("app.lab_preflight._read")
    @patch("app.lab_preflight.os.getgid", return_value=1000)
    @patch("app.lab_preflight.os.getuid", return_value=1000)
    @patch("app.lab_preflight.pwd.getpwuid")
    def test_shared_network_namespace_and_rootful_podman_block_readiness(
        self, getpwuid, getuid, getgid, read, mapping, subid, link, podman
    ):
        getpwuid.return_value.pw_name = "operator"
        read.side_effect = lambda path: (
            "profile (enforce)" if path == "/proc/self/attr/current"
            else "Seccomp:\t2" if path == "/proc/self/status"
            else "cpu memory pids" if path == "/sys/fs/cgroup/cgroup.controllers"
            else None
        )
        result = inspect_lab_isolation()
        states = {item["id"]: item["status"] for item in result["checks"]}
        self.assertEqual(result["overall_status"], "blocked")
        self.assertEqual(states["current_process_network_namespace"], "fail")
        self.assertEqual(states["podman_rootless_metadata"], "fail")


if __name__ == "__main__":
    unittest.main()
