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
# Wait for ZLE to finish starting a fresh prompt. A widget redraw on
# cancellation reuses the current editor and only clears the line.
PROMPT = b"READY> \x1b[K\x1b[?2004h"
REDRAW = b"READY> \x1b[K"
BIN = Path(os.environ.get("PULSE_TEST_BIN", ROOT / "pulse")).absolute()


class Pulse(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.history = self.base / "pulse/history"
        self.env = dict(os.environ, XDG_DATA_HOME=tmp.name, HOME=tmp.name,
                        PATH=f"{BIN.parent}:{os.environ['PATH']}", TERM="xterm", PS1="READY> ", ZDOTDIR=tmp.name)

    def shell(self, code):
        return subprocess.run(["zsh", "-fic", 'eval "$(pulse init zsh)" || exit 1; ' + code],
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
        self.assertNotEqual(self.record("blocked").returncode, 0)
        self.assertNotIn("blocked", self.history.read_text())

    def test_symlink_refused(self):
        self.history.parent.mkdir(mode=0o700)
        target = self.base / "other"
        target.touch(mode=0o600)
        self.history.symlink_to(target)
        self.assertNotEqual(self.record("bad").returncode, 0)
        self.assertEqual(target.read_bytes(), b"")

    def test_concurrent_writers(self):
        self.assertEqual(self.shell("true").returncode, 0)
        writers = [subprocess.Popen(["zsh", "-fic", f'eval "$(pulse init zsh)" && _pulse_record item{i}'],
                                    env=self.env, cwd=ROOT) for i in range(12)]
        for writer in writers:
            self.assertEqual(writer.wait(timeout=10), 0)
        self.assertCountEqual(self.history.read_text().splitlines(),
                              [f"{ROOT}\titem{i}" for i in range(12)])

    def record(self, command):
        return subprocess.run([BIN, "record"], env=self.env, capture_output=True,
                              input=f"/a\t{command}".encode())

    def test_setup(self):
        rc = self.base / ".zshrc"
        rc.write_text("export PRESERVE=yes")
        for _ in range(2):
            subprocess.run([BIN, "setup"], env=self.env, check=True, capture_output=True)
        self.assertEqual(rc.read_text(), 'export PRESERVE=yes\neval "$(pulse init zsh)"\n')
        self.assertEqual(subprocess.check_output([BIN, "--version"]), b"pulse 0.1.3\n")
        self.assertEqual(self.history.read_bytes(), b"")

    def test_setup_rejects_symlink(self):
        target = self.base / "other"
        target.write_text("unchanged")
        (self.base / ".zshrc").symlink_to(target)
        result = subprocess.run([BIN, "setup"], env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_text(), "unchanged")

    def test_large_history(self):
        self.history.parent.mkdir(mode=0o700)
        self.history.touch(mode=0o600)
        self.history.write_text("".join(f"/a\tshow {i}\n" for i in range(100000)))
        self.assertEqual(self.record("last").returncode, 0)
        self.assertEqual(len(self.history.read_text().splitlines()), 100001)

    def start_widget(self):
        subprocess.run([BIN, "setup"], env=self.env, check=True, capture_output=True)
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

        step(b"", PROMPT)
        step(b"source ~/.zshrc\r", PROMPT)
        return step

    # Shared behavior from Atuin crates/atuin/tests/e2e_pty.rs
    # at 1c0ee691f91544d0debcaef1bf234ca9e5eb602d, adapted to Pulse's ZLE keys.
    def test_empty_history_search_can_be_cancelled(self):
        step = self.start_widget()
        for key in (b"\x12", b"\x1b[A"):
            step(key, b"(0)")
            step(b"\x03", REDRAW)
        step(b"print RESUMED\r", b"\r\nRESUMED\r\n")
        self.assertEqual(self.history.read_text(), f"{ROOT}\tprint RESUMED\n")

    def test_filter_switching_changes_results(self):
        step = self.start_widget()
        self.history.write_text(f"{ROOT}\tprint MATCH_LOCAL\n"
                                f"{ROOT}/child\tprint MATCH_CHILD\n"
                                "/other\tprint MATCH_REMOTE\n/other\tprint unrelated\n")
        step(b"MATCH\x12", b"> print MATCH_REMOTE")
        step(b"\x1b[B", b"> print MATCH_CHILD")
        step(b"\x12", b"[directory] MATCH  (1)\r\n> print MATCH_LOCAL")
        step(b"\x12", b"[global] MATCH  (3)\r\n> print MATCH_REMOTE")
        step(b"\x03", b"READY> MATCH")

    def test_edit_and_run_from_both_bindings(self):
        step = self.start_widget()
        command = r"print -r -- 'literal $HOME * \path'  "
        for key in (b"\x12", b"\x1b[A"):
            self.history.write_text(f"{ROOT}\t{command}\n")
            step(b"literal" + key, b"> " + command.encode())
            step(b"\t", b"READY> print -r")
            self.assertEqual(len(self.history.read_text().splitlines()), 1)
            step(b"edited\r", PROMPT)
            edited = f"{ROOT}\t{command}edited"
            self.assertEqual(self.history.read_text().splitlines()[-1], edited)
            step(b"literal" + key, b"> " + command.encode() + b"edited")
            step(b"\r", PROMPT)
            self.assertEqual(self.history.read_text().splitlines()[1:], [edited, edited])

    def test_anchors_across_windows(self):
        step = self.start_widget()
        # Every window contains the probe characters, in the wrong order.
        self.history.write_text(f"{ROOT}\tgit status\n/other\tgit stats\n"
                                + "/other\tstatus git --short\n" * 20000
                                + f"{ROOT}\tgit status -s\n/other\techo git status\n")
        step(b"^git status\x12", b"(2)\r\n> git status -s\r\n  git status\r\n")
        step(b"$", b"(1)\r\n> git status\r\n")
        step(b"\x7f", b"(2)\r\n> git status -s\r\n")
        step(b"\x03", b"READY> ^git status")
        step(b"\x15status$\x1b[A", b"[directory] status$  (1)\r\n> git status\r\n")
        step(b"\x12", b"[global] status$  (2)\r\n> echo git status\r\n")
        step(b"\t", b"READY> echo git status")

    def test_probe_filter_on_disk(self):
        step = self.start_widget()
        self.history.write_text("/a\toldest statusflag\n/a\ttttttt\n/a\tKeep\n"
                                + "/a\ttest\n/a\tgit diff --stat\n/a\tpack\n" * 30000)
        for query, hit in [(b"stflag", b"oldest statusflag"), (b"tttttt", b"tttttt"),
                           (b"keep", "Keep".encode())]:
            step(query + b"\x12", b"(1)\r\n> " + hit + b"\r\n")
            step(b"\x03", b"READY> " + query)
            step(b"\x15", b"\x08")

    def test_widget(self):
        step = self.start_widget()
        # The oldest hit is beyond a large UTF-8 row and several read windows.
        self.history.write_text("/a\toldest_hit\n/a\t" + "é" * 40000 + "\n" +
                                "".join(f"/a\tshow {i}\n" for i in range(100000)))
        step(b"oldest\x12", b"> oldest_hit")
        step(b"\x03", b"READY> oldest")
        step(b"\x15show\x12", b"> show 99999")
        # Cross two page boundaries, then narrow and widen the query.
        for i in range(1, 41):
            step(b"\x1b[B", f"> show {99999 - i}\r\n".encode())
        step(b"0", b"> show 99990\r\n")
        step(b"\x7f", b"> show 99999\r\n")
        step(b"\x1b", b"READY> show")
        step(b"\x15print LOCAL_ONE\r", PROMPT)
        step(b"print LOCAL_TWO\r", PROMPT)
        step(b"cd /\r", PROMPT)
        step(b"print REMOTE\r", PROMPT)
        step(b"\x12", b"> print REMOTE")
        step(b"\x1b[200~ONE\x1b[201~", b"> print LOCAL_ONE")
        step(b"\x1b[200~bad\nprint ACCIDENT\x1b[201~", b"> print LOCAL_ONE")
        step(b"\x1b", REDRAW)
        self.assertNotIn("ACCIDENT", self.history.read_text())
        step(b"print\x1b[A", b"> print REMOTE")
        step(b"\x12", b"LOCAL_TWO")
        step(b"\x1b[B", b"> print LOCAL_TWO")
        step(b"\t", b"READY> print LOCAL_TWO")
        step(b"_EDIT\r", PROMPT)
        self.assertIn("/\tprint LOCAL_TWO_EDIT\n", self.history.read_text())
        step(b"LOCO\x12", b"> print LOCAL_TWO_EDIT")
        step(b"\x7f", b"LOCAL_ONE")
        step(b"\x1b", b"READY> LOCO")
        step(b"\x15REM\x12", b"> print REMOTE")
        step(b"\x03", b"READY> REM")
        step(b"\x12", b"> print REMOTE")
        step(b"\r", PROMPT)
        self.assertEqual(self.history.read_text().splitlines()[-1], "/\tprint REMOTE")


if __name__ == "__main__":
    unittest.main()
