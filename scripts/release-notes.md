Install with Homebrew on Apple Silicon (macOS 15+) or Linux (x86-64 or ARM64).

```sh
brew tap mkusaka/pulse https://github.com/mkusaka/pulse.git
brew install mkusaka/pulse/pulse
pulse setup
```

Disable other history hooks first and restart zsh after setup. Press Ctrl+R for global history or Up for the current directory. Press Ctrl+R during search to switch scope.

Pulse stores history locally in plaintext. Start a command with a space to exclude it from Pulse. Your shell may still record it.
