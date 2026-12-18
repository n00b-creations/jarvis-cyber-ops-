"""Opt-in Podman verification on an explicitly disposable Linux host.

Required opt-in:
  JARVIS_PODMAN_DISPOSABLE_HOST=YES
  JARVIS_RUN_PODMAN_INTEGRATION=YES
  JARVIS_PODMAN_TEST_IMAGE=<locally cached image@sha256:digest>

This harness never pulls images, uses shell=True, mounts host paths, publishes ports,
or enables networking. Tests are deliberately bounded and clean up in finally blocks.
It does not prove external network egress denial, kernel-level quota behavior under
stress, TTL supervision, or production readiness. Never run on a daily-use host.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import unittest
import uuid

OPT_IN = (
    os.environ.get("JARVIS_PODMAN_DISPOSABLE_HOST") == "YES"
    and os.environ.get("JARVIS_RUN_PODMAN_INTEGRATION") == "YES"
)
IMAGE = os.environ.get("JARVIS_PODMAN_TEST_IMAGE", "")
IMAGE_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]*@sha256:[a-f0-9]{64}$")
PODMAN = shutil.which("podman")
ENV = {**os.environ, "LC_ALL": "C"}


def run_podman(args: list[str], *, timeout: int = 20, check: bool = True):
    """Invoke only fixed Podman subcommands with argument arrays."""
    return subprocess.run(
        [PODMAN, *args], check=check, capture_output=True, text=True,
        timeout=timeout, shell=False, env=ENV,
    )


@unittest.skipUnless(OPT_IN, "requires explicit disposable-host integration opt-in")
class PodmanIsolationIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not PODMAN:
            raise unittest.SkipTest("Podman executable is not installed")
        if not IMAGE_RE.fullmatch(IMAGE):
            raise unittest.SkipTest(
                "JARVIS_PODMAN_TEST_IMAGE must be a locally cached sha256-pinned image"
            )
        info = run_podman(["info", "--format", "json"])
        try:
            rootless = json.loads(info.stdout).get("host", {}).get("security", {}).get("rootless")
        except (json.JSONDecodeError, AttributeError):
            rootless = None
        if rootless is not True:
            raise unittest.SkipTest("Podman did not positively report rootless mode")

    def create_lab(self, command: list[str]) -> str:
        name = "jarvis-isolation-test-" + uuid.uuid4().hex[:12]
        run_podman([
            "create", "--name", name, "--pull=never",
            "--network=none", "--read-only",
            "--security-opt=no-new-privileges", "--cap-drop=ALL",
            "--pids-limit=64", "--memory=512m", "--cpus=1",
            "--label", "jarvis.integration-test=true",
            IMAGE, *command,
        ], timeout=30)
        return name

    def remove_and_verify(self, name: str) -> None:
        run_podman(["rm", "--force", name], timeout=20)
        result = run_podman(["inspect", name], check=False)
        self.assertNotEqual(result.returncode, 0, "container still exists after cleanup")

    def test_network_none_and_read_only_rootfs(self):
        name = self.create_lab([
            "/bin/sh", "-c",
            "touch /.__jarvis_readonly_probe >/dev/null 2>&1 && exit 31; exit 0",
        ])
        try:
            record = json.loads(run_podman(["inspect", name]).stdout)[0]
            host = record.get("HostConfig", {})
            self.assertEqual(host.get("NetworkMode"), "none")
            self.assertTrue(host.get("ReadonlyRootfs"))
            self.assertEqual(host.get("PortBindings") or {}, {})
            self.assertEqual(host.get("Binds") or [], [])
            networks = record.get("NetworkSettings", {}).get("Networks") or {}
            self.assertEqual(networks, {}, "network-none container unexpectedly has network attachments")

            started = run_podman(["start", "--attach", name], check=False, timeout=30)
            self.assertEqual(started.returncode, 0, started.stderr)
        finally:
            run_podman(["rm", "--force", name], check=False)

    def test_network_namespace_has_no_non_loopback_route(self):
        name = self.create_lab(["/bin/sh", "-c", "cat /proc/net/route"])
        try:
            started = run_podman(["start", "--attach", name], check=False, timeout=30)
            self.assertEqual(started.returncode, 0, started.stderr)
            route_lines = [line for line in started.stdout.splitlines()[1:] if line.strip()]
            self.assertEqual(
                route_lines, [],
                "network-none container exposed a route; investigate runtime behavior",
            )
        finally:
            run_podman(["rm", "--force", name], check=False)

    def test_resource_limits_are_present_in_runtime_configuration(self):
        name = self.create_lab(["/bin/sh", "-c", "exit 0"])
        try:
            record = json.loads(run_podman(["inspect", name]).stdout)[0]
            host = record.get("HostConfig", {})
            self.assertEqual(host.get("Memory"), 512 * 1024 * 1024)
            self.assertEqual(host.get("NanoCpus"), 1_000_000_000)
            self.assertEqual(host.get("PidsLimit"), 64)
            self.assertIn("ALL", host.get("CapDrop", []))
            self.assertTrue(
                any("no-new-privileges" in item for item in host.get("SecurityOpt", []))
            )
        finally:
            run_podman(["rm", "--force", name], check=False)

    def test_forced_stop_and_cleanup_remove_container(self):
        name = self.create_lab([
            "/bin/sh", "-c", "while :; do sleep 1; done",
        ])
        try:
            run_podman(["start", name], timeout=30)
            run_podman(["kill", name], timeout=20)
            self.remove_and_verify(name)
        finally:
            run_podman(["rm", "--force", name], check=False)


if __name__ == "__main__":
    unittest.main()
