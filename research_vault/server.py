"""Authenticated loopback-only browser interface."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import json
import secrets
import sys
from . import core, assistant

ROOT=Path(__file__).resolve().parent.parent
STATIC={"/":("index.html","text/html; charset=utf-8"),
        "/app.js":("app.js","text/javascript; charset=utf-8"),
        "/style.css":("style.css","text/css; charset=utf-8"),
        "/assets/icon.svg":("assets/icon.svg","image/svg+xml"),
        "/assets/logo.svg":("assets/logo.svg","image/svg+xml")}

def agent_connection():
    """Return a usable local stdio command for source and packaged desktop builds."""
    if getattr(sys,"frozen",False) and sys.platform=="win32":
        return dict(command=str(Path(sys.executable).parent/"ResearchVaultAgent.exe"),args=[])
    return dict(command=sys.executable,args=["-B",str(ROOT/"mcp_server.py")])

class VaultServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address):
        self.token=secrets.token_urlsafe(32)
        super().__init__(address,Handler)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def send(self,code,body,kind="application/json"):
        if isinstance(body,str):
            body=body.encode("utf-8")
        self.send_response(code)
        for k,v in {
            "Content-Type":kind,"Content-Length":str(len(body)),
            "Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
            "Referrer-Policy":"no-referrer","X-Frame-Options":"DENY",
            "Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        }.items():
            self.send_header(k,v)
        self.end_headers()
        self.wfile.write(body)
    def reply(self,code,obj):
        self.send(code,json.dumps(obj,ensure_ascii=False))
    def valid_host(self):
        return self.headers.get("Host")=="127.0.0.1:"+str(self.server.server_port)
    def authorized(self):
        origin=self.headers.get("Origin")
        expected="http://127.0.0.1:"+str(self.server.server_port)
        return (self.valid_host() and (not origin or origin==expected) and
                secrets.compare_digest(self.headers.get("X-Vault-Token",""),self.server.token))
    def do_GET(self):
        if not self.valid_host():
            return self.reply(403,{"error":"Forbidden"})
        url=urlsplit(self.path)
        if url.path in STATIC:
            name,kind=STATIC[url.path]
            body=(ROOT/name).read_bytes()
            if url.path=="/":
                body=body.replace(b"__TOKEN__",self.server.token.encode())
            return self.send(200,body,kind)
        if not self.authorized():
            return self.reply(403,{"error":"Local session required"})
        try:
            params=parse_qs(url.query)
            if url.path=="/api/folders":
                return self.reply(200,core.folder_roots())
            if url.path=="/api/overview":
                return self.reply(200,core.overview())
            if url.path=="/api/connection":
                return self.reply(200,agent_connection())
            if url.path=="/api/search":
                return self.reply(200,core.search(query=params.get("q",[""])[0],
                    kind=params.get("kind",[""])[0],status=params.get("status",["all"])[0],
                    limit=int(params.get("limit",["30"])[0]),offset=int(params.get("offset",["0"])[0])))
            if url.path=="/api/record":
                version=params.get("version",[None])[0]
                return self.reply(200,core.get(params.get("id",[""])[0],
                    int(version) if version is not None else None))
            return self.reply(404,{"error":"Not found"})
        except (ValueError,TypeError):
            return self.reply(400,{"error":"Invalid request"})
    def do_POST(self):
        if not self.authorized():
            return self.reply(403,{"error":"Local session required"})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=250000:
                raise ValueError()
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):
                raise ValueError()
            if self.path=="/api/folder/preview" and set(data)=={"folder"}:
                return self.reply(200,core.folder_preview(data["folder"]))
            if self.path=="/api/folder/import" and set(data)=={"folder","fingerprint"}:
                return self.reply(200,core.folder_import(data["folder"],data["fingerprint"]))
            if self.path=="/api/assistant/chat" and set(data)<= {"query","model","history","public_query"}:
                return self.reply(200,assistant.chat(**data))
            if self.path=="/api/assistant/search" and set(data)=={"query"}:
                return self.reply(200,assistant.public_search(data["query"]))
            allowed={"/api/add":{"title","body","kind","sources","tags","limitations","summary","record_id"},
                     "/api/review":{"record_id","version","decision","note"},
                     "/api/feedback":{"record_id","version","outcome","note"}}
            if self.path not in allowed or set(data)-allowed[self.path]:
                raise ValueError()
            if self.path=="/api/add":
                result=core.add(**data)
            elif self.path=="/api/review":
                result=core.review(**data)
            elif self.path=="/api/feedback":
                result=core.feedback(**data)
            else:
                return self.reply(404,{"error":"Not found"})
            return self.reply(200,result)
        except (ValueError,TypeError,UnicodeError):
            return self.reply(400,{"error":"Invalid request"})
        except Exception:
            return self.reply(500,{"error":"Operation failed. Check the local model or network connection and try again."})

def main():
    import argparse
    p=argparse.ArgumentParser(description="Run Research Vault locally")
    p.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    server=VaultServer(("127.0.0.1",args.port))
    print("Open http://127.0.0.1:"+str(server.server_port),flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__=="__main__":
    main()
