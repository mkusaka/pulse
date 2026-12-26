"""Exercise the native executable and real interactive ZLE sessions."""

import os
import pty
import select
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "pulse"


class Pulse(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.history = self.base / "pulse/history"
        self.env = dict(os.environ, XDG_DATA_HOME=tmp.name, HOME=tmp.name,
                        TERM="xterm", PS1="READY> ", ZDOTDIR=tmp.name)

    def shell(self, code):
        return subprocess.run(["zsh", "-fic", "source shell/pulse.zsh || exit 1; " + code],
                              env=self.env, cwd=ROOT, capture_output=True)

    def test_private_and_literal(self):
        result = self.shell("""_pulse_record ' hidden'
            _pulse_record 'echo $(false) * -n'
            _pulse_record $'one\\ntwo'
            _pulse_record $'bad\\e[1m'""")
        self.assertEqual(result.stderr, b"")
        self.assertEqual(self.history.read_text(), f"{ROOT}\techo $(false) * -n\n")
        self.assertEqual(self.history.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.history.parent.stat().st_mode & 0o777, 0o700)
        self.history.chmod(0o644)
        self.assertNotEqual(self.shell("true").returncode, 0)

    def test_symlink_refused(self):
        self.history.parent.mkdir(mode=0o700)
        target = self.base / "other"
        target.touch(mode=0o600)
        self.history.symlink_to(target)
        self.assertNotEqual(self.shell("_pulse_record bad").returncode, 0)
        self.assertEqual(target.read_bytes(), b"")

    def test_concurrent_writers(self):
        self.assertEqual(self.shell("true").returncode, 0)
        writers = [subprocess.Popen(["zsh", "-fic", f"source shell/pulse.zsh && _pulse_record item{i}"],
                                    env=self.env, cwd=ROOT) for i in range(12)]
        for writer in writers:
            self.assertEqual(writer.wait(timeout=10), 0)
        self.assertCountEqual(self.history.read_text().splitlines(),
                              [f"{ROOT}\titem{i}" for i in range(12)])

    def test_native_search(self):
        self.history.parent.mkdir()
        self.history.write_text("/a\tgit status\n/b\tgit show\n/a\tgit status\n")
        for scope, expected in [("directory", b"git status\n"), ("global", b"git status\ngit show\n")]:
            self.assertEqual(subprocess.check_output(
                [BIN, "search", scope, self.history], input=b"/a\tgs"), expected)

    def test_large_history(self):
        self.history.parent.mkdir()
        self.history.write_text("".join(f"/a\tshow {i}\n" for i in range(100000)))
        out = subprocess.check_output([BIN, "search", "global", self.history], input=b"/a\tshow ")
        self.assertEqual(len(out.splitlines()), 100000)
        self.assertTrue(out.startswith(b"show 99999\n"))

    def test_widget(self):
        pid, fd = pty.fork()
        if not pid:
            os.chdir(ROOT)
            os.execvpe("zsh", ["zsh", "-f"], self.env)

        def close():
            os.close(fd)
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)

        self.addCleanup(close)

        def step(keys, marker):
            os.write(fd, keys)
            deadline = time.monotonic() + 5
            data = b""
            while marker not in data and time.monotonic() < deadline:
                if select.select([fd], [], [], 0.1)[0]:
                    data += os.read(fd, 8192)
            self.assertIn(marker, data[-8192:])

        step(b"", b"READY>")
        step(b"source shell/pulse.zsh\r", b"READY>")
        step(b"print LOCAL_ONE\r", b"READY>")
        step(b"print LOCAL_TWO\r", b"READY>")
        step(b"cd /\r", b"READY>")
        step(b"print REMOTE\r", b"READY>")
        step(b"\x12", b"> print REMOTE")
        step(b"\x1b[200~ONE\x1b[201~", b"> print LOCAL_ONE")
        step(b"\x1b[200~bad\nprint ACCIDENT\x1b[201~", b"> print LOCAL_ONE")
        step(b"\x1b", b"READY>")
        self.assertNotIn("ACCIDENT", self.history.read_text())
        step(b"print\x1b[A", b"> print REMOTE")
        step(b"\x12", b"LOCAL_TWO")
        step(b"\x1b[B", b"> print LOCAL_TWO")
        step(b"\t", b"READY> print LOCAL_TWO")
        step(b"_EDIT\r", b"READY> \x1b")
        self.assertIn("/\tprint LOCAL_TWO_EDIT\n", self.history.read_text())
        step(b"LOCO\x12", b"> print LOCAL_TWO_EDIT")
        step(b"\x7f", b"LOCAL_ONE")
        step(b"\x1b", b"READY> LOCO")
        step(b"\x15REM\x12", b"> print REMOTE")
        step(b"\x03", b"READY> REM")
        step(b"\x12", b"> print REMOTE")
        step(b"\r", b"READY> \x1b")
        self.assertEqual(self.history.read_text().splitlines()[-1], "/\tprint REMOTE")


if __name__ == "__main__":
    unittest.main()
