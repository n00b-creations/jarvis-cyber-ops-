import tempfile
import unittest
from pathlib import Path

from app.network_topology import collect_topology, _default_route_interface


class NetworkTopologyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.net = self.root / "sys" / "class" / "net"
        self.net.mkdir(parents=True)
        self.route = self.root / "proc" / "net" / "route"
        self.route.parent.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def add_interface(self, name: str, state: str):
        directory = self.net / name
        directory.mkdir()
        (directory / "operstate").write_text(state, encoding="ascii")

    def test_collects_local_interfaces_and_default_route_without_gateway_ip(self):
        self.add_interface("lo", "unknown")
        self.add_interface("eth0", "up")
        self.route.write_text(
            "Iface Destination Gateway Flags RefCnt Use Metric Mask\n"
            "eth0 00000000 0101A8C0 0003 0 0 100 00000000\n",
            encoding="ascii",
        )
        result = collect_topology(self.net, self.route)
        self.assertEqual(result["collection_mode"], "passive_read_only")
        self.assertEqual(result["summary"]["interface_count"], 2)
        self.assertTrue(result["summary"]["default_route_present"])
        self.assertIn({"source": "interface:eth0", "target": "route:default", "kind": "default_route"}, result["edges"])
        self.assertNotIn("0101A8C0", str(result))
        self.assertFalse(result["summary"]["active_probing_enabled"])

    def test_ignores_invalid_interface_names_and_normalizes_state(self):
        self.add_interface("eth0", "unexpected-state")
        self.add_interface("bad name", "up")
        result = collect_topology(self.net, self.route)
        self.assertEqual(result["summary"]["interface_count"], 1)
        interface = next(node for node in result["nodes"] if node["kind"] == "interface")
        self.assertEqual(interface["state"], "unknown")

    def test_default_route_requires_up_flag(self):
        self.route.write_text(
            "Iface Destination Gateway Flags RefCnt Use Metric Mask\n"
            "eth0 00000000 0101A8C0 0002 0 0 100 00000000\n",
            encoding="ascii",
        )
        self.assertIsNone(_default_route_interface(self.route))

    def test_missing_procfs_and_sysfs_returns_unavailable_snapshot(self):
        result = collect_topology(self.root / "missing", self.root / "missing-route")
        self.assertEqual(result["telemetry_status"], "unavailable")
        self.assertEqual(result["nodes"][0]["id"], "host:local")

    def test_snapshot_id_is_stable_for_same_topology(self):
        self.add_interface("eth0", "up")
        first = collect_topology(self.net, self.route)
        second = collect_topology(self.net, self.route)
        self.assertEqual(first["snapshot_id"], second["snapshot_id"])
        self.assertNotEqual(first["generated_at"], "")


if __name__ == "__main__":
    unittest.main()
