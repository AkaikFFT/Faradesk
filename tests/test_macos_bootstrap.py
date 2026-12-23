"""Launcher behavior with a fake interpreter, without installing or capturing."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

@unittest.skipIf(os.name=="nt","POSIX shell launcher")
class MacBootstrapTests(unittest.TestCase):
    def test_dependency_setup_once(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            shutil.copy(ROOT/"start-macos.sh",folder)
            (folder/"requirements-native.txt").write_text("fixture\n")
            for name, body in {
                "uname":"#!/bin/sh\necho Darwin\n",
                "python3":'''#!/bin/sh
if [ "$1" = "-c" ]; then
 case "$2" in
  *version_info*) exit 0;;
  *import*) test -f .venv/installed; exit $?;;
 esac
elif [ "$1" = "-m" ] && [ "$2" = "venv" ]; then
 mkdir -p .venv/bin
 cp "$0" .venv/bin/python
 chmod +x .venv/bin/python
elif [ "$1" = "-m" ] && [ "$2" = "pip" ]; then
 echo installed >> .venv/installed
elif [ "$1" = "desk.py" ]; then
 echo "fixture launched"
else
 exit 3
fi
''',
            }.items():
                file=folder/name;file.write_text(body);file.chmod(0o755)
            env={**os.environ,"PATH":str(folder)+os.pathsep+os.environ["PATH"]}
            for _ in range(2):
                result=subprocess.run(["/bin/sh","start-macos.sh"],cwd=folder,env=env,capture_output=True,text=True,timeout=10)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn("fixture launched",result.stdout)
            self.assertEqual((folder/".venv/installed").read_text().splitlines(),["installed"])

if __name__=="__main__":
    unittest.main()
