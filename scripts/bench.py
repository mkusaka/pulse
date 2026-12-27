"""Measure key-to-frame latency through a real zsh in an isolated PTY."""

import argparse
from collections import defaultdict
import math
import os
from pathlib import Path
import pty
import select
import signal
import statistics
import subprocess
import tempfile
import time


def generate(history, n, cwd):
    history.parent.mkdir(mode=0o700, exist_ok=True)
    history.touch(mode=0o600)
    with history.open("w") as out:
        for i in range(n):
            directory = cwd if i % 20 == 4 else f"/work/project-{i % 20}"
            cmd = ("git status", "cargo test", "git diff --stat",
                   "docker compose up", f"git show feature/{i}",
                   f"rg TODO src/{i}", f"cd /work/{i}", f"echo build-{i}")[i % 8]
            if i == 0:
                cmd = "echo statusflag"
            print(f"{directory}\t{cmd}", file=out)


def bench(binary, n, rounds, base):
    env = dict(os.environ, HOME=str(base), XDG_DATA_HOME=str(base),
               PATH=f"{binary.parent}:{os.environ['PATH']}", ZDOTDIR=str(base),
               TERM="xterm", PS1="BENCH> ")
    subprocess.run([binary, "setup"], env=env, check=True, capture_output=True)
    generate(base / "pulse/history", n, os.getcwd())
    pid, fd = pty.fork()
    if not pid:
        os.execvpe("zsh", ["zsh", "-f"], env)
    results = defaultdict(list)

    def step(keys, marker, label=None):
        start = time.perf_counter_ns()
        os.write(fd, keys)
        data = b""
        while marker not in data:
            if not select.select([fd], [], [], 10)[0]:
                raise RuntimeError((label, data[-160:]))
            data += os.read(fd, 8192)
        if label and iteration:
            results[label].append((time.perf_counter_ns() - start) / 1e6)

    try:
        step(b"", b"BENCH> ")
        step(b"source ~/.zshrc\r", b"BENCH> ")
        for iteration in range(rounds + 1):
            step(b":\r", b"BENCH> ", "record + prompt")
            step(b"\x12", b"> :", "Ctrl+R")
            for key in b"git":
                step(bytes([key]), b"> ", "type git (per key)")
            step(b"\x12", b"[directory]", "switch directory")
            step(b"\x12", b"[global]", "switch global")
            step(b"\x03", b"BENCH> ")
            step(b"\x1b[A", b"> :", "Up")
            step(b"\x03", b"BENCH> ")
            # The other rows contain the required characters in the wrong order.
            step(b"stflag\x12", b"(1)\r\n> echo statusflag", "oldest match")
            step(b"\x03", b"BENCH> stflag")
            step(b"\x15", b"\x08")
            for query, label in [(b"zzzzzz", "absent byte"),
                                 (b"zzrare", "absent first byte"),
                                 (b"tttttt", "no subsequence")]:
                step(query + b"\x12", b"(0)", label)
                step(b"x", b"(0)", "extend no match")
                step(b"\x03", b"BENCH> " + query)
                step(b"\x15", b"\x08")
    finally:
        os.kill(pid, signal.SIGKILL)
        os.close(fd)
        os.waitpid(pid, 0)
    for key, values in results.items():
        print(f"{n:8} {key:20} {statistics.median(values):9.3f} "
              f"{sorted(values)[math.ceil(.95 * len(values))-1]:9.3f}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--rounds", type=int, default=30)
    parser.add_argument("--sizes", nargs="+", type=int, default=[10000, 100000])
    args = parser.parse_args()
    print("    rows operation               p50 ms    p95 ms")
    with tempfile.TemporaryDirectory() as tmp:
        for size in args.sizes:
            bench(args.binary.absolute(), size, args.rounds, Path(tmp))
