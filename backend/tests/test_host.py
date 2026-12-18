import unittest
from unittest.mock import patch
from app.host import _read_os_release, _command_output, discover_tools

class HostInspectorTests(unittest.TestCase):
    @patch("app.host.Path.read_text", return_value='ID=debian\nVERSION_CODENAME=trixie\nPRETTY_NAME="Debian GNU/Linux 13 (trixie)"\n')
    def test_os_release_parser(self, _):
        result = _read_os_release()
        self.assertEqual(result["ID"], "debian")
        self.assertEqual(result["VERSION_CODENAME"], "trixie")

    @patch("app.host.subprocess.run")
    def test_command_output_uses_argument_list_without_shell(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = "active\n"
        self.assertEqual(_command_output(["systemctl", "is-active", "apparmor"]), "active")
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["systemctl", "is-active", "apparmor"])
        self.assertFalse(kwargs.get("shell", False))

    @patch("app.host.shutil.which", side_effect=lambda name: "/usr/bin/" + name if name == "nmap" else None)
    def test_tool_discovery_is_allowlisted(self, _):
        tools = discover_tools()
        nmap = next(item for item in tools if item["binary"] == "nmap")
        self.assertTrue(nmap["installed"])
        self.assertEqual(nmap["path"], "/usr/bin/nmap")
        self.assertTrue(all("binary" in item for item in tools))

if __name__ == "__main__":
    unittest.main()
