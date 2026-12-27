class Pulse < Formula
  desc "Local fuzzy shell history search for zsh"
  homepage "https://github.com/mkusaka/pulse"
  version "0.1.3"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/mkusaka/pulse/releases/download/v0.1.3/pulse-macos-arm64.tar.gz"
    sha256 "c6ab3610ae76ab1ed2b3f13eaeeb9d5c34dda75254d81624b30153bc3ec2b326"
  end

  on_linux do
    if Hardware::CPU.arm?
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.3/pulse-linux-arm64.tar.gz"
      sha256 "950b984be77440cd8aac8f657a512a6425fb056e186a6c6bb5d4f40fe6c59097"
    else
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.3/pulse-linux-x86_64.tar.gz"
      sha256 "f9483374796b764653e130f50b8ee9ff7097bc25a25e200c4ba4c6eb724c0667"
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
