"""Console entry point for the native macOS distribution."""
import sys

from desk import main

if __name__ == "__main__":
    # Explicit, native platform selection; never route to GNOME.
    if sys.argv[1:] == ["--check-runtime"]:
        import mss
        from PIL import Image
        import Quartz
        import ApplicationServices
        import AppKit
        from native import Native
        from desk import ROOT
        assert (ROOT / "web" / "index.html").is_file()
        assert (ROOT / "web" / "index.en.html").is_file()
        print("macOS dependencies and web assets available")
    else:
        sys.argv.insert(1, "--backend")
        sys.argv.insert(2, "macos")
        main()
