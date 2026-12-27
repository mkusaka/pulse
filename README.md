# Pulse

Local fuzzy history search for zsh, written in Blood. Pulse runs on macOS
15+ (Apple Silicon) and Linux (x86-64 and ARM64, glibc).

## Install

Disable other history hooks, including Atuin, before enabling Pulse.

```sh
brew tap mkusaka/pulse https://github.com/mkusaka/pulse.git
brew install mkusaka/pulse/pulse
pulse setup
```

Restart zsh. The Homebrew formula installs a prebuilt executable. You do
not need a compiler or a checkout. Upgrade with `brew upgrade pulse`.

Setup creates a private history file and appends the following line once
to `$ZDOTDIR/.zshrc` (default `~/.zshrc`). If you manage dotfiles yourself,
add it manually after configuring your key bindings instead of running setup.

```zsh
eval "$(pulse init zsh)"
```

Setup refuses symlinks, hard links, files owned by other users, and
group- or world-writable startup files. For a symlinked .zshrc, use the
manual option in the file you manage.

## Keys

| Key | Action |
| --- | --- |
| Ctrl+R | Start with all directories |
| Up | Start with the exact current directory |
| Ctrl+R while searching | Switch scope and keep the query |
| Up / Down | Select a result |
| Enter | Run the selection |
| Tab | Insert for editing |
| Esc / Ctrl+C | Restore the original buffer |

Both entry points start with your current input. Type to filter or use
Backspace to shorten the query. Matching uses Unicode lowercasing and
ordered subsequences. Results show the newest occurrence of each matching
command in scope. Directory matching uses the shell's logical PWD.
Use anchors for contiguous, case-insensitive matches across the whole query.

| Query | Matches |
| --- | --- |
| `^git` | Commands starting with `git` |
| `status$` | Commands ending with `status` |
| `^git status$` | Only `git status`, ignoring case |
| `\^git` or `cost\$` | A literal leading caret or trailing dollar sign in a fuzzy query |

A lone `^` or `$` is literal. Interior characters such as the `$` in
`echo $HOME` are literal too. Spaces are significant. No regular expressions
or shell expansions are evaluated during search.

A count such as `7+` is a lower bound. Moving down loads older matches
without changing the result order.

## Privacy and storage

**History is plaintext.** Pulse does not recognize secrets. Prefix a
command with a space to omit it from Pulse. Zsh's own history, terminal
and backups may still retain it. Only run commands you trust.

Pulse starts empty. It records the directory and unexpanded command
before execution in `${XDG_DATA_HOME:-$HOME/.local/share}/pulse/history`.
Each UTF-8 record is a tab-separated pair ending with a newline. Leading
whitespace, multiline commands and control characters are excluded.
The history directory and file are created with modes 0700 and 0600.
Commands and queries travel through pipes. There is no network client,
background service, synchronization or automatic import.

To uninstall, remove the initialization line, restart zsh and run
`brew uninstall pulse`. Uninstalling leaves the history file intact.
To clear it, close active sessions and remove the file separately.

## Development

Install Git, curl, shasum, zsh, Python 3 and Clang 16 or newer. On Linux
install LLD too. On macOS use Xcode Command Line Tools.

```sh
git clone https://github.com/mkusaka/pulse.git
cd pulse
sh scripts/setup.sh
sh scripts/test.sh
```

The development setup verifies the Blood archive against a pinned
SHA-256 digest and installs the compiler in `.tools/`. The test script
builds `./pulse` and runs native and interactive tests with synthetic history.
To try a checkout, run `zsh -f` and then `source ./shell/pulse.zsh`.

Blood owns persistence, terminal state, key handling, filtering and
rendering. A single search process reads a snapshot of the history and
uses the controlling terminal for the UI. The embedded zsh bridge installs
hooks and applies the selection to ZLE.

For Codex Cloud, run `sh scripts/cloud-setup.sh` in the network-enabled
setup phase on a Debian-based image. Installing missing build tools
requires root. Atuin is cloned into a sibling directory for reference.

## Performance

Search starts with a 32 KiB window at the end of the file and stops
when the current page and one more candidate are available. ASCII windows
missing the
first or last query character in both cases can be skipped.
For longer scans, Pulse samples 4 KiB to select uncommon query bytes,
then reads 128 KiB windows. SIMD masks check 64 bytes at a time for
line boundaries and required characters. Rows containing non-ASCII
bytes retain the Unicode matching path. Extending the query filters
the hits already found before reading older rows. Backspace and scope
changes start at the newest row again. A rare or absent match can still
require a scan of the whole file. No persistent search index is created.

To measure input-to-output latency on your machine, run:

```sh
python3 scripts/bench.py ./pulse --rounds 30 --sizes 10000 100000 1000000
```

The benchmark drives zsh in a pseudo-terminal with synthetic history
under a temporary home. It reports median and p95 milliseconds after
one warm-up round. Times include the shell and exclude terminal emulator
painting. `record + prompt` includes running the zsh no-op and redrawing
the prompt. The no-match cases cover a missing final byte, a missing first byte
and a query whose characters occur but never in the requested order.

## Release

Keep VERSION, the package version, CLI version and version test in sync.
A change to VERSION on main, a matching vX.Y.Z tag or a manual dispatch
starts the release workflow. All three native builds must pass before
publication. The release includes tarballs, SHA256SUMS and pulse.rb.
Copy the verified release formula to Formula/pulse.rb in this repository.
The Homebrew workflow verifies the published formula on each platform
and synchronizes release instructions from scripts/release-notes.md.
A scoped HOMEBREW_TAP_TOKEN optionally dispatches a second copy to
mkusaka/homebrew-tap. The installation above needs no cross-repository token.
