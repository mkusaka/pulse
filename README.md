# Pulse

Local fuzzy history search for interactive zsh on Linux (x86-64 and arm64)
and macOS (Apple Silicon, macOS 15+). Inspired by Atuin. Blood filters
records and searches history. Zsh handles key bindings and display via ZLE.

## Build

Install Git, curl, shasum, zsh, Python 3 and Clang 16 or newer. On Linux
install LLD too. On macOS use Xcode Command Line Tools.

```sh
git clone https://github.com/mkusaka/pulse.git
cd pulse
sh scripts/setup.sh
sh scripts/test.sh
```

Setup downloads Blood 0.0.24, verifies the host archive against the committed
SHA-256 digest, then extracts it under `.tools/`. The test script builds
`./pulse` and runs unit tests and isolated integration tests, including
an interactive zsh session. Tests use synthetic history only.

To try Pulse in a clean interactive shell from this directory, run
`zsh -f` and then `source ./shell/pulse.zsh`. To keep it, source the
script by absolute path at the end of your `.zshrc` after setting up
your keymap. Disable other history hooks such as Atuin first. Keep the
checkout in a trusted location. Restart the shell after removing the
source line to disable Pulse.

## Keys

| Key | Action |
| --- | --- |
| Ctrl+R | Search all directories |
| Up | Search the exact current directory |
| Ctrl+R in search | Switch scope without losing the query |
| Up / Down | Move selection |
| Enter | Execute the selection |
| Tab | Insert for editing |
| Esc / Ctrl+C | Restore the original buffer |

Both entry points use the current buffer as the initial query. Type to
filter or use Backspace to shorten the query. Matching uses Unicode
lowercasing and ordered subsequences. Results show the newest occurrence
of each matching command in the selected scope. Directory matching uses
the shell's logical PWD.

## Data boundaries

Pulse starts empty. It appends the directory and unexpanded command line
to `${XDG_DATA_HOME:-$HOME/.local/share}/pulse/history` before execution.
Each UTF-8 record is a tab-separated pair ending in a newline. Pulse
skips leading whitespace, multiline commands, and control characters.
The hook creates a private directory (0700) and file (0600) and refuses
symlinks or group/other access on either. Commands and queries travel
through pipes. Pulse has no network client or background service.

**History is plaintext.** Pulse does not detect secrets. Use a leading
space to skip recording in Pulse. Your shell, terminal and backups may
still retain the command. Review zsh's own history settings separately.
Only press Enter on trusted commands. Use Tab to inspect before running.
To clear Pulse history, close active sessions and remove the file above.

Search scans the whole file on query changes. The format deliberately
omits execution metadata, synchronization and automatic imports.

## Codex Cloud

Use `sh scripts/cloud-setup.sh` from the repository root during the
network-enabled setup phase on a Debian-based image with Git, curl,
shasum and Python 3. Package installation needs root if the build tools
are missing. This installs Blood and clones Atuin into a sibling
directory for reference only. Run `sh scripts/test.sh` in the task.
