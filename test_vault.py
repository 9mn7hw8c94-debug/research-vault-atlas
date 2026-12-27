import concurrent.futures
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from research_vault import core, mcp

class VaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"vault.db"
    def tearDown(self):
        self.tmp.cleanup()
    def add(self,**kwargs):
        return core.add("Character silhouettes","Use clear shapes",tags=["design"],path=self.path,**kwargs)
    def test_versions_and_reviews(self):
        a=self.add()
        core.review(a["id"],1,"approved",path=self.path)
        b=core.add("Revision","Different shapes",record_id=a["id"],path=self.path)
        self.assertEqual(b["version"],2)
        self.assertEqual(core.get(a["id"],path=self.path)["status"],"unreviewed")
        self.assertEqual(core.search("silhouettes",status="approved",path=self.path)[0]["version"],1)
        core.review(a["id"],2,"rejected",note="Needs work",path=self.path)
        self.assertEqual(core.get(a["id"],2,path=self.path)["status"],"rejected")
        self.assertEqual(core.get(a["id"],1,path=self.path)["status"],"approved")
    def test_immutable_and_audit(self):
        self.add()
        with core.connect(self.path) as c:
            for sql in ("UPDATE versions SET title='x'","DELETE FROM versions","DELETE FROM audit"):
                with self.assertRaises(sqlite3.DatabaseError):
                    c.execute(sql)
        self.assertTrue(core.check(self.path)["ok"])
    def test_feedback_and_context(self):
        a=self.add()
        self.assertEqual(core.task_context("character silhouettes",path=self.path),[])
        core.review(a["id"],1,"approved",path=self.path)
        core.feedback(a["id"],1,"helpful","Readable at thumbnail size",path=self.path)
        result=core.task_context("How to design character silhouettes",path=self.path)
        self.assertEqual(result[0]["feedback"][0]["outcome"],"helpful")
    def test_feedback_changes_context_ranking_without_approving(self):
        first=self.add()
        second=self.add()
        pending=self.add()
        for record in (first,second):
            core.review(record["id"],1,"approved",path=self.path)
        baseline=core.task_context("character silhouettes",path=self.path)
        self.assertEqual(len(baseline),2)
        for _ in range(3):
            core.feedback(baseline[0]["id"],1,"unhelpful","Did not work",path=self.path)
            core.feedback(baseline[1]["id"],1,"helpful","Worked well",path=self.path)
        ranked=core.task_context("character silhouettes",path=self.path)
        self.assertEqual(ranked[0]["id"],baseline[1]["id"])
        self.assertGreater(ranked[0]["retrieval"]["feedback_signal"],0)
        self.assertNotIn(pending["id"],[r["id"] for r in ranked])

    def test_backup_restores(self):
        a=self.add()
        dest=Path(self.tmp.name)/"backup.db"
        self.assertTrue(core.backup(dest,self.path)["ok"])
        self.assertEqual(core.get(a["id"],path=dest)["checksum"],a["checksum"])
        with self.assertRaises(ValueError):core.backup(dest,self.path)
    def test_validation(self):
        for url in ("file:///etc/passwd","https://user:password@example.org"):
            with self.assertRaises(ValueError):self.add(sources=[url])
        with self.assertRaises(ValueError):self.add(record_id="not-a-uuid")
        with self.assertRaises(ValueError):core.search(limit=101,path=self.path)
        with self.assertRaises(ValueError):core.review("00000000-0000-0000-0000-000000000000",1,"approved",path=self.path)
    def test_search_special_characters(self):
        self.add()
        self.assertEqual(len(core.search('"character" OR',path=self.path)),0)
        self.assertEqual(len(core.search("silhouettes",path=self.path)),1)
        self.assertEqual(core.search("!!!",path=self.path),[])
    def test_concurrent_revisions(self):
        a=self.add()
        def revise(i):
            return core.add("Revision "+str(i),"Content",record_id=a["id"],path=self.path)["version"]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            versions=list(pool.map(revise,range(8)))
        self.assertEqual(sorted(versions),list(range(2,10)))
        self.assertTrue(core.check(self.path)["ok"])
    def test_legacy_is_not_overwritten(self):
        with closing(sqlite3.connect(self.path)) as c:
            c.execute("CREATE TABLE versions(id TEXT)");c.commit()
        with self.assertRaisesRegex(ValueError,"Legacy"):
            core.check(self.path)
        with closing(sqlite3.connect(self.path)) as c:
            self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0],0)
    def test_review_queue_uses_latest_version(self):
        a=self.add()
        b=core.add("Revision","New evidence",record_id=a["id"],path=self.path)
        core.review(b["id"],2,"approved",path=self.path)
        self.assertEqual(core.search(status="unreviewed",path=self.path),[])
        self.assertEqual(core.search(status="approved",path=self.path)[0]["version"],2)
    def test_external_folder_versions_and_preview(self):
        root=Path(self.tmp.name)/"notes";root.mkdir()
        f=root/"study.md";f.write_text("First finding")
        (root/"password.txt").write_text("Excluded")
        p=core.folder_preview(root,self.path)
        self.assertEqual(len(p["files"]),1)
        self.assertEqual(core.folder_import(root,p["fingerprint"],self.path)["imported"],1)
        self.assertEqual(core.folder_import(root,p["fingerprint"],self.path)["unchanged"],1)
        f.write_text("Revised finding")
        with self.assertRaises(ValueError):core.folder_import(root,p["fingerprint"],self.path)
        p=core.folder_preview(root,self.path)
        self.assertEqual(p["files"][0]["state"],"changed")
        self.assertEqual(core.folder_import(root,p["fingerprint"],self.path)["imported"],1)
        self.assertEqual(core.check(self.path)["versions"],2)
        self.assertEqual(len(core.folder_roots(self.path)),1)
    def test_mcp_cannot_approve(self):
        result=mcp.handle(dict(jsonrpc="2.0",id=1,method="tools/call",
            params=dict(name="vault_review",arguments={})))
        self.assertTrue(result["result"]["isError"])
        tools=mcp.handle(dict(jsonrpc="2.0",id=2,method="tools/list"))["result"]["tools"]
        self.assertNotIn("vault_review",[t["name"] for t in tools])
    def test_mcp_initialization(self):
        response=mcp.handle(dict(jsonrpc="2.0",id=1,method="initialize",params=dict(protocolVersion="2025-06-18")))
        self.assertEqual(response["result"]["protocolVersion"],"2025-06-18")
        self.assertIsNone(mcp.handle(dict(jsonrpc="2.0",method="notifications/initialized")))
    def test_mcp_utf8_with_legacy_console_encoding(self):
        message=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(
            name="vault_propose",arguments=dict(title="音楽",body="Café")))
        result=subprocess.run([sys.executable,"-B",str(Path(__file__).parent/"mcp_server.py")],
            input=(json.dumps(message,ensure_ascii=False)+"\n").encode("utf-8"),
            capture_output=True,check=True,
            env=dict(os.environ,VAULT_DB=str(self.path),PYTHONIOENCODING="ascii"))
        response=json.loads(result.stdout.decode("utf-8"))
        self.assertFalse(response["result"].get("isError",False))
        self.assertIn("音楽",core.search("音楽",path=self.path)[0]["title"])
if __name__=="__main__":
    unittest.main()
