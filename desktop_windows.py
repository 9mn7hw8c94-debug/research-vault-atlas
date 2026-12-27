"""Windows desktop entry point. The UI and database are shared with the web app."""
import json
import sys
import threading
from pathlib import Path
from urllib.request import Request, urlopen

from research_vault.server import VaultServer


def smoke_test(destination):
    """Exercise packaged static files, API authentication and the agent configuration."""
    server = VaultServer(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        with urlopen(base, timeout=10) as response:
            page = response.read()
        if b"Research Vault" not in page or server.token.encode() not in page:
            raise RuntimeError("Desktop interface was not served correctly")
        for path in ("/app.js", "/style.css", "/assets/icon.svg", "/assets/logo.svg"):
            with urlopen(base + path, timeout=10) as response:
                if not response.read():
                    raise RuntimeError("Missing desktop asset")
        request = Request(base + "/api/connection", headers={"X-Vault-Token": server.token})
        with urlopen(request, timeout=10) as response:
            config = json.load(response)
        if getattr(sys, "frozen", False) and not Path(config["command"]).is_file():
            raise RuntimeError("Packaged agent executable is missing")
        request = Request(base + "/api/overview", headers={"X-Vault-Token": server.token})
        with urlopen(request, timeout=10) as response:
            json.load(response)
        Path(destination).write_text("Desktop smoke test passed\n", encoding="utf-8")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test":
        smoke_test(sys.argv[2])
        return
    import webview

    server = VaultServer(("127.0.0.1", 0))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        webview.create_window(
            "Research Vault Atlas",
            f"http://127.0.0.1:{server.server_port}",
            width=1200, height=850, min_size=(760, 540),
        )
        webview.start(gui="edgechromium", debug=False, private_mode=True)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
