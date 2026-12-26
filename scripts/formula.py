"""Render the binary formula from the exact archives uploaded to a release."""

from pathlib import Path
import hashlib
import re
import sys

version = Path("VERSION").read_text().strip()
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
    sys.exit("Expected a numeric release version")

base = f"https://github.com/mkusaka/pulse/releases/download/v{version}"


def digest(host):
    filename = Path("dist") / f"pulse-{host}.tar.gz"
    return hashlib.sha256(filename.read_bytes()).hexdigest()


print(f'''class Pulse < Formula
  desc "Local fuzzy shell history search for zsh"
  homepage "https://github.com/mkusaka/pulse"
  version "{version}"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "{base}/pulse-macos-arm64.tar.gz"
    sha256 "{digest("macos-arm64")}"
  end

  on_linux do
    if Hardware::CPU.arm?
      url "{base}/pulse-linux-arm64.tar.gz"
      sha256 "{digest("linux-arm64")}"
    else
      url "{base}/pulse-linux-x86_64.tar.gz"
      sha256 "{digest("linux-x86_64")}"
    end
  end

  def install
    bin.install "pulse"
  end

  def caveats
    "Run pulse setup and restart zsh. History is stored locally in plaintext."
  end

  test do
    ENV["ZDOTDIR"] = testpath
    ENV["XDG_DATA_HOME"] = testpath/"data"
    assert_equal "pulse #{{version}}", shell_output("#{{bin}}/pulse --version").strip
    2.times {{ system bin/"pulse", "setup" }}
    assert_equal 'eval "$(pulse init zsh)"', (testpath/".zshrc").read.strip
    assert_match "_pulse_search", shell_output("#{{bin}}/pulse init zsh")
  end
end''')
