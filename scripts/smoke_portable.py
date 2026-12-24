"""Check the frozen executable and HTTP server, never capture or control."""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError

exe=Path(sys.argv[1]).resolve()
env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONUTF8":"1"}
for arg in ("--version","--check-runtime"):
    subprocess.run([str(exe),arg],check=True,timeout=60,env=env)
for lang in ("en", "ru"):
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/"server.txt"
        with path.open("wb") as stream:
            proc=subprocess.Popen([str(exe),"--port","0","--lang",lang],cwd=temp, stdout=stream,stderr=subprocess.STDOUT,env=env)
            try:
                for _ in range(1200):
                    data=path.read_text("utf-8",errors="replace")
                    if match:=re.search(r"http://127\.0\.0\.1:(\d+)",data):
                        url=match.group(0)
                        break
                    if proc.poll() is not None:
                        safe = re.sub(r"[A-Za-z0-9_-]{30,}", "[redacted]", data)
                        raise RuntimeError(f"Frozen server exited ({proc.returncode}) before listening: {safe[-3000:]}")
                    time.sleep(.05)
                else:
                    safe = re.sub(r"[A-Za-z0-9_-]{30,}", "[redacted]", data)
                    raise RuntimeError("Frozen server did not start in 60 seconds: " + safe[-3000:])
                for resource in ("/","/app.js","/style.css"):
                    with urlopen(url+resource,timeout=8) as response:
                        content=response.read()
                        assert response.status==200 and content, resource
                        if resource=="/": assert f'lang="{lang}"'.encode() in content
                try:
                    urlopen(url+"/api/frame",timeout=8)
                except HTTPError as denied:
                    assert denied.code==401
                else:
                    raise RuntimeError("Unpaired screenshot unexpectedly available.")
            finally:
                proc.terminate()
                proc.wait(timeout=15)
print("Frozen executable: runtime, frontend and unpaired access checks passed.")
