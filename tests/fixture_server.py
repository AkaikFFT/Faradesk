"""Private loopback process used only by the automated browser test runner."""
import os
import i18n
import json
from pathlib import Path
from desk import Desk, Server, select_backend
from .fixtures import FixtureCapture

class InstrumentedDesk(Desk):
    """Expose mock input events exclusively to the browser test process."""
    def status(self):
        with self.lock:
            status=super().status()
            if self.state=="on":
                status["events"]=list(self.backend.events)
            return status

def main():
    i18n.set_language(os.environ.get("FARADESK_TEST_LANG", "ru"))
    with Server(0, InstrumentedDesk(FixtureCapture,12,1280,select_backend())) as server:
        if filename := os.environ.get("FARADESK_TEST_READY_FILE"):
            ready = Path(filename)
            temporary = ready.with_suffix(".tmp")
            temporary.write_text(json.dumps({"url": f"http://127.0.0.1:{server.server_port}", "code": server.desk.secret}), encoding="utf-8")
            temporary.replace(ready)
        print(f"Test fixture: http://127.0.0.1:{server.server_port}\nКод из терминала: {server.desk.secret}",flush=True)
        try:
            server.serve_forever()
        finally:
            server.desk.stop()

if __name__=="__main__":
    main()
