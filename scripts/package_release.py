"""Platform release ZIPs from the current Git tree (no private files or dependencies)."""
from pathlib import Path
import subprocess
import zipfile
import sys
ROOT=Path(__file__).resolve().parents[1]
common = ["i18n.py","desk.py","LICENSE","CHANGELOG.md","CONTRIBUTORS.md","README.md"]
backends={
 "Linux-GNOME":("start.sh","portal.py","linux_bootstrap.py"),
 "Windows":("start-windows.bat","native.py","requirements-native.txt"),
 "macOS":("start-macos.sh","start-macos.command","native.py","requirements-native.txt"),
 "Linux-Hyprland":("start-hyprland.sh","hyprland.py","portal.py","native.py","linux_bootstrap.py"),
}
import re
version=re.search(r'VERSION = "([^"]+)"', (ROOT/"desk.py").read_text()).group(1)
out=ROOT/"dist";out.mkdir(exist_ok=True)
tracked=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
for platform,specific in backends.items():
    prefix=f"FaraDesk-v{version}-{platform}"
    target=out/(prefix+".zip")
    allowed=set(common+list(specific))
    quick=ROOT/"docs"/"quickstart"/(platform+".md")
    with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for name in sorted(tracked):
            if not name or not (name in allowed or name.startswith("web/") or name.startswith("docs/")):continue
            local=ROOT/name
            if not local.is_file():continue
            arc="README.all-platforms.md" if name=="README.md" else name
            z.write(local, f"{prefix}/{arc}")
        z.write(quick,f"{prefix}/README.md")
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        files={v.removeprefix(prefix+"/") for v in z.namelist()}
        assert {"README.md","desk.py","i18n.py","web/index.html","web/index.en.html"}.issubset(files)
        assert specific[0] in files
        assert not any(v[0] in files for k,v in backends.items() if k!=platform)
        if platform in ("Windows","macOS"):
            assert "portal.py" not in files and "hyprland.py" not in files
    print(target.name,target.stat().st_size)
