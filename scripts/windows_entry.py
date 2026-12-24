"""Console entry for the standalone Windows distribution."""
import sys
from desk import main, ROOT

if __name__ == "__main__":
    if sys.argv[1:] == ["--check-runtime"]:
        import mss
        from PIL import Image
        import mss.windows
        from native import Native
        assert (ROOT / "web" / "index.html").is_file()
        assert (ROOT / "web" / "index.en.html").is_file()
        print("Windows dependencies and web assets available")
    else:
        if "--backend" not in sys.argv and not any(a.startswith("--backend=") for a in sys.argv[1:]):
            sys.argv[1:1] = ["--backend", "windows"]
        main()
