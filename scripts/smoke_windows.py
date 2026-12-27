"""Smoke-test the packaged Windows executables without touching user data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

release = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    env = dict(os.environ, VAULT_DB=str(Path(temp) / "test.sqlite3"))
    marker = Path(temp) / "desktop-ok.txt"
    subprocess.run([str(release / "ResearchVaultAtlas.exe"), "--smoke-test", str(marker)],
                   env=env, check=True, timeout=90)
    if not marker.is_file():
        raise RuntimeError("Desktop smoke test did not complete")
    message = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": {"protocolVersion": "2025-06-18"}}
    result = subprocess.run([str(release / "ResearchVaultAgent.exe")],
                            input=json.dumps(message) + "\n", text=True, encoding="utf-8",
                            capture_output=True, env=env, check=True, timeout=90)
    response = json.loads(result.stdout)
    if response["id"] != 1 or response["result"]["serverInfo"]["name"] != "research-vault":
        raise RuntimeError("Packaged MCP initialization failed")
print("Windows packaged smoke tests passed")
