"""Check the frozen executable and HTTP server, never capture or control."""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen, Request
import json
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
                    match=re.search(r"http://127\.0\.0\.1:(\d+)",data)
                    code=re.search(r"(?:Pairing code|Код из терминала): ([A-Z2-9-]+)",data)
                    instance=re.search(r"(?:Instance ID|ID экземпляра): ([A-F0-9]{8})",data)
                    if match and code and instance and len(code.group(1).replace("-",""))==40:
                        url=match.group(0)
                        break
                    if proc.poll() is not None:
                        safe = re.sub(r"(?:Pairing code|Код из терминала): [^\r\n]+", "[redacted]", data)
                        raise RuntimeError(f"Frozen server exited ({proc.returncode}) before listening: {safe[-3000:]}")
                    time.sleep(.05)
                else:
                    safe = re.sub(r"(?:Pairing code|Код из терминала): [^\r\n]+", "[redacted]", data)
                    raise RuntimeError("Frozen server did not start in 60 seconds: " + safe[-3000:])
                for resource in ("/","/app.js","/style.css"):
                    with urlopen(url+resource,timeout=8) as response:
                        content=response.read()
                        assert response.status==200 and content, resource
                        if resource=="/":
                            assert f'lang="{lang}"'.encode() in content
                            assert instance.group(1).encode() in content
                            assert code.group(1).encode() not in content
                try:
                    urlopen(url+"/api/frame",timeout=8)
                except HTTPError as denied:
                    assert denied.code==401
                else:
                    raise RuntimeError("Unpaired screenshot unexpectedly available.")
                # Exercise the actual printed credential on each frozen OS build.
                # No capture/start request is made. Verify paired status is OFF.
                req=Request(url+"/api/pair",data=json.dumps({"secret":code.group(1).lower()+" \r\n"}).encode(),
                            headers={"Content-Type":"application/json","Origin":url},method="POST")
                with urlopen(req,timeout=8) as response:
                    assert response.status==200 and json.load(response)["ok"]
                    cookie=response.headers["Set-Cookie"].split(";",1)[0]
                with urlopen(Request(url+"/api/status",headers={"Cookie":cookie}),timeout=8) as response:
                    assert json.load(response)["state"]=="off"
                with urlopen(Request(url+"/api/frame",headers={"Cookie":cookie}),timeout=8) as response:
                    assert response.status==204
            finally:
                proc.terminate()
                proc.wait(timeout=15)
print("Frozen executable: runtime, actual terminal-code pairing, frontend and capture-denial checks passed.")
