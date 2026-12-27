import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import saferun

PY = sys.executable


def works():
    """Is there a sandbox here that can start? Inside some containers bwrap is installed and not allowed to work."""
    if saferun.tool() is None:
        return False
    with tempfile.TemporaryDirectory() as place:
        place = os.path.realpath(place)
        return subprocess.run(saferun.command_line([PY, "-c", "pass"], place, place, saferun.tool()), capture_output=True).returncode == 0


class Keys(unittest.TestCase):
    def test_no_secret_comes_through(self):
        with mock.patch.dict(os.environ, {"DEMO_API_KEY": "x", "DB_PASSWORD": "x", "MY_NAME": "x"}):
            clean = saferun.environment("/h", "/t")
            self.assertFalse({"DEMO_API_KEY", "DB_PASSWORD", "MY_NAME"} & set(clean))
            self.assertIn("MY_NAME", saferun.environment("/h", "/t", keep=["MY_NAME"]))

    def test_home_and_temp_are_two_folders(self):
        clean = saferun.environment("/h", "/t")
        self.assertNotEqual(clean["HOME"], clean["TMPDIR"])

    def test_without_a_sandbox_nothing_is_started(self):
        with mock.patch.object(saferun, "tool", return_value=None):
            code, words = saferun.run([PY, "-c", "raise SystemExit(5)"])
        self.assertIsNone(code)
        self.assertIn("nothing was started", words)

    def test_keys_only_says_what_is_open(self):
        code, words = saferun.run([PY, "-c", "raise SystemExit(5)"], keys_only=True)
        self.assertEqual((code, "network: OPEN" in words, "writing: OPEN" in words), (5, True, True))


@unittest.skipUnless(works(), "no sandbox here")
class Sandbox(unittest.TestCase):
    def code(self, text):
        return saferun.run([PY, "-c", text])[0]

    def test_the_exit_code_comes_back(self):
        self.assertEqual(self.code("raise SystemExit(7)"), 7)

    def test_the_project_cannot_be_changed(self):
        self.assertNotEqual(self.code("open('was-here.txt', 'w')"), 0)
        self.assertFalse(os.path.exists("was-here.txt"))

    def test_the_two_folders_can_be_used(self):
        self.assertEqual(self.code("import os, tempfile; open(os.path.expanduser('~/a'), 'w').close(); tempfile.NamedTemporaryFile().close()"), 0)

    def test_no_other_computer(self):                       # 192.0.2.1 is an address for examples; nobody has it
        self.assertNotEqual(self.code("import socket; s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('192.0.2.1', 9)); s.send(b'x')"), 0)

    def test_a_server_inside_this_computer_works(self):
        self.assertEqual(self.code("import socket; a = socket.create_server(('127.0.0.1', 0)); b = socket.create_connection(a.getsockname(), 2); a.accept()[0].send(b'x'); assert b.recv(1) == b'x'"), 0)

    def test_files_left_behind_are_named_and_gone(self):
        _, words = saferun.run([PY, "-c", "import os; open(os.path.expanduser('~/left.txt'), 'w').close()"])
        self.assertIn("home/left.txt", words)


if __name__ == "__main__":
    unittest.main()
