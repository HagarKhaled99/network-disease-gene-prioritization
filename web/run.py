"""Start the web interface:  python web/run.py   (then open http://localhost:8000)

The React front end is pre-built in web/frontend/dist, so Node.js is only needed to change the interface
(cd web/frontend && npm install && npm run build)."""
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))
PORT = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8000)

if __name__ == "__main__":
    if "--no-browser" not in sys.argv:
        threading.Timer(2.5, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    print(f"\n  Disease protein network explorer  ->  http://localhost:{PORT}\n")
    uvicorn.run("server:app", host="0.0.0.0", port=PORT, log_level="warning")
