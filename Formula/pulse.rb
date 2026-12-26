class Pulse < Formula
  desc "Local fuzzy shell history search for zsh"
  homepage "https://github.com/mkusaka/pulse"
  version "0.1.1"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/mkusaka/pulse/releases/download/v0.1.1/pulse-macos-arm64.tar.gz"
    sha256 "aff0209b4996f1068d93a6218ecacf0b1ccc33ed361d154ab1e5f9c1349b5dd0"
  end

  on_linux do
    if Hardware::CPU.arm?
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.1/pulse-linux-arm64.tar.gz"
      sha256 "894032a300f819c66ec43513848935c1877cbcd965ed50f2a4a68fd2bc2d8287"
    else
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.1/pulse-linux-x86_64.tar.gz"
      sha256 "45a383af83002a86238d30f6ca91a916a25c7517735d3d5fc508efa871cf4e62"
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
