class Pulse < Formula
  desc "Local fuzzy shell history search for zsh"
  homepage "https://github.com/mkusaka/pulse"
  version "0.1.2"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/mkusaka/pulse/releases/download/v0.1.2/pulse-macos-arm64.tar.gz"
    sha256 "08e97bfe73d5949ed4c675d0fc6e95e1026787719302c640fbf93da2de5d6220"
  end

  on_linux do
    if Hardware::CPU.arm?
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.2/pulse-linux-arm64.tar.gz"
      sha256 "48258b24fbed4e5a8ac378e5417f5068b7b3a239ac0033e6c7afe6fd8947641c"
    else
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.2/pulse-linux-x86_64.tar.gz"
      sha256 "aa15920e93fd738d2e877dfed78d03c4311baa6b55be2bd8543a56c2614b5c52"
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
    assert_equal "pulse #{version}", shell_output("#{bin}/pulse --version").strip
    2.times { system bin/"pulse", "setup" }
    assert_equal 'eval "$(pulse init zsh)"', (testpath/".zshrc").read.strip
    assert_match "_pulse_search", shell_output("#{bin}/pulse init zsh")
  end
end
