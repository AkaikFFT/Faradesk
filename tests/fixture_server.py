"""Private loopback process used only by the automated browser test runner."""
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
    with Server(0, InstrumentedDesk(FixtureCapture,12,1280,select_backend())) as server:
        print(f"Test fixture: http://127.0.0.1:{server.server_port}\nКод из терминала: {server.desk.secret}",flush=True)
        try:
            server.serve_forever()
        finally:
            server.desk.stop()

if __name__=="__main__":
    main()
