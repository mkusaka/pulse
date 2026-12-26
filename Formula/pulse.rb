class Pulse < Formula
  desc "Local fuzzy shell history search for zsh"
  homepage "https://github.com/mkusaka/pulse"
  version "0.1.0"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    depends_on macos: :sequoia
    url "https://github.com/mkusaka/pulse/releases/download/v0.1.0/pulse-macos-arm64.tar.gz"
    sha256 "fb075dfc9363052bcb2b0dfde2e69af8959ae672361635b611c9929d5e459234"
  end

  on_linux do
    if Hardware::CPU.arm?
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.0/pulse-linux-arm64.tar.gz"
      sha256 "5d3e4f4bd91ac2b17bbaf42ace52b3584348db56bcef0540636fce0de02cd51b"
    else
      url "https://github.com/mkusaka/pulse/releases/download/v0.1.0/pulse-linux-x86_64.tar.gz"
      sha256 "2e0841c884a0244ade32c5861b5415b328ade06dd61151f5537970c284b1564f"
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
