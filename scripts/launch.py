import os
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.request import urlopen

import uvicorn

URL = "http://127.0.0.1:8000"


def ready():
    try:
        with urlopen(URL + "/api/health", timeout=1) as r:
            return b"max_seconds" in r.read()
    except OSError:
        return False


def open_browser():
    for _ in range(120):
        if ready():
            webbrowser.open(URL)
            return
        time.sleep(1)


def wait_for_stop(server, signal):
    while not server.should_exit:
        if signal.exists() and signal.read_text().strip() == str(os.getpid()):
            server.should_exit = True
            return
        time.sleep(0.25)


if __name__ == "__main__":
    browser = "--no-browser" not in sys.argv
    if ready():
        print("Already running at", URL)
        if browser:
            webbrowser.open(URL)
        sys.exit(0)
    if browser:
        threading.Thread(target=open_browser, daemon=True).start()
    pid = Path("voxguard.pid")
    signal = Path("voxguard.stop")
    signal.unlink(missing_ok=True)
    pid.write_text(str(os.getpid()))
    server = uvicorn.Server(
        uvicorn.Config("backend.app.main:app", host="127.0.0.1", port=8000, access_log=False)
    )
    threading.Thread(target=wait_for_stop, args=(server, signal), daemon=True).start()
    try:
        server.run()
        if not server.started:
            sys.exit(1)
    finally:
        if pid.exists() and pid.read_text() == str(os.getpid()):
            pid.unlink()
            signal.unlink(missing_ok=True)
