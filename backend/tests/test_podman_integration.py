"""Opt-in Podman integration checks for a disposable, non-production Linux host.

These tests are skipped unless the operator explicitly sets both:
  JARVIS_PODMAN_DISPOSABLE_HOST=YES
  JARVIS_RUN_PODMAN_INTEGRATION=YES
and provides a locally cached, digest-pinned JARVIS_PODMAN_TEST_IMAGE.

The harness never pulls an image, uses shell=True, mounts host paths, publishes ports,
or enables networking. It creates one short-lived test container and removes it in
finally. Do not enable it on a workstation containing sensitive workloads.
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


@unittest.skipUnless(OPT_IN, "requires explicit disposable-host integration opt-in")
class PodmanIsolationIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not PODMAN:
            raise unittest.SkipTest("Podman executable is not installed")
        if not IMAGE_RE.fullmatch(IMAGE):
            raise unittest.SkipTest("JARVIS_PODMAN_TEST_IMAGE must be a locally cached sha256-pinned image")
        info = subprocess.run(
            [PODMAN, "info", "--format", "json"],
            check=True, capture_output=True, text=True, timeout=15,
            shell=False, env={**os.environ, "LC_ALL": "C"},
        )
        try:
            rootless = json.loads(info.stdout).get("host", {}).get("security", {}).get("rootless")
        except (json.JSONDecodeError, AttributeError):
            rootless = None
        if rootless is not True:
            raise unittest.SkipTest("Podman did not positively report rootless mode")

    def test_container_policy_is_applied_and_rootfs_is_read_only(self):
        name = "jarvis-isolation-test-" + uuid.uuid4().hex[:12]
        create = [
            PODMAN, "create", "--name", name, "--pull=never",
            "--network=none", "--read-only",
            "--security-opt=no-new-privileges", "--cap-drop=ALL",
            "--pids-limit=64", "--memory=512m", "--cpus=1",
            "--label", "jarvis.integration-test=true",
            IMAGE, "/bin/sh", "-c",
            "touch /.__jarvis_readonly_probe >/dev/null 2>&1 && exit 31; exit 0",
        ]
        try:
            created = subprocess.run(
                create, check=True, capture_output=True, text=True,
                timeout=30, shell=False, env={**os.environ, "LC_ALL": "C"},
            )
            inspect = subprocess.run(
                [PODMAN, "inspect", name], check=True, capture_output=True,
                text=True, timeout=15, shell=False,
                env={**os.environ, "LC_ALL": "C"},
            )
            record = json.loads(inspect.stdout)[0]
            host = record.get("HostConfig", {})
            self.assertEqual(host.get("NetworkMode"), "none")
            self.assertTrue(host.get("ReadonlyRootfs"))
            self.assertEqual(host.get("Memory"), 512 * 1024 * 1024)
            self.assertEqual(host.get("NanoCpus"), 1_000_000_000)
            self.assertEqual(host.get("PidsLimit"), 64)
            self.assertIn("ALL", host.get("CapDrop", []))
            self.assertTrue(any("no-new-privileges" in item for item in host.get("SecurityOpt", [])))

            started = subprocess.run(
                [PODMAN, "start", "--attach", name],
                check=False, capture_output=True, text=True,
                timeout=30, shell=False, env={**os.environ, "LC_ALL": "C"},
            )
            self.assertEqual(started.returncode, 0, started.stderr)
        finally:
            subprocess.run(
                [PODMAN, "rm", "--force", name],
                check=False, capture_output=True, text=True,
                timeout=15, shell=False, env={**os.environ, "LC_ALL": "C"},
            )


if __name__ == "__main__":
    unittest.main()
