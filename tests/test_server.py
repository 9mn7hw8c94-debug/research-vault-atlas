import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from research_vault.server import VaultServer

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=os.environ.get("VAULT_DB")
        os.environ["VAULT_DB"]=str(Path(self.tmp.name)/"vault.db")
        self.server=VaultServer(("127.0.0.1",0))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.origin="http://127.0.0.1:"+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
        if self.old is None:os.environ.pop("VAULT_DB",None)
        else:os.environ["VAULT_DB"]=self.old
        self.tmp.cleanup()
    def request(self,path,data=None,token=None,origin=None):
        headers={}
        if token:headers["X-Vault-Token"]=token
        if origin:headers["Origin"]=origin
        if data is not None:headers["Content-Type"]="application/json"
        req=Request(self.origin+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
        with urlopen(req,timeout=5) as response:
            return response.read()
    def test_static_and_authentication(self):
        self.assertIn(b"Research Vault",self.request("/"))
        self.assertIn(b"<svg",self.request("/assets/icon.svg"))
        with self.assertRaises(HTTPError) as e:self.request("/api/search")
        self.assertEqual(e.exception.code,403)
        with self.assertRaises(HTTPError) as e:
            self.request("/api/add",dict(title="X",body="Y"),self.server.token,"https://example.org")
        self.assertEqual(e.exception.code,403)
    def test_save_review_search(self):
        token=self.server.token
        r=json.loads(self.request("/api/add",dict(title="Example",body="Evidence"),token))
        self.request("/api/review",dict(record_id=r["id"],version=1,decision="approved"),token)
        rows=json.loads(self.request("/api/search?q=Evidence",token=token))
        self.assertEqual(rows[0]["status"],"approved")
        with self.assertRaises(HTTPError):
            self.request("/api/add",dict(title="X",body="Y",path="/tmp/not-allowed"),token)

    def test_overview_and_connection(self):
        token=self.server.token
        overview=json.loads(self.request("/api/overview",token=token))
        self.assertEqual(overview["total"],0)
        r=json.loads(self.request("/api/add",dict(title="Example",body="Evidence"),token))
        overview=json.loads(self.request("/api/overview",token=token))
        self.assertEqual(overview["gap_count"],1)
        self.assertEqual(overview["statuses"]["unreviewed"],1)
        config=json.loads(self.request("/api/connection",token=token))
        self.assertEqual(config["args"][-1].split("/")[-1].split(chr(92))[-1],"mcp_server.py")

class ConnectionTests(unittest.TestCase):
    def test_packaged_windows_agent_path(self):
        from unittest.mock import patch
        from research_vault.server import agent_connection
        with patch("research_vault.server.sys.frozen",True,create=True), \
             patch("research_vault.server.sys.platform","win32"), \
             patch("research_vault.server.sys.executable",str(Path("app")/"ResearchVaultAtlas.exe")):
            config=agent_connection()
        self.assertEqual(config["command"],str(Path("app")/"ResearchVaultAgent.exe"))
        self.assertEqual(config["args"],[])
