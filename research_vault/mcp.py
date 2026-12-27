"""Local stdio MCP endpoint. Agents can propose but cannot review."""
import json
import sys
from . import core, __version__

def schema(properties,required=()):
    return dict(type="object",properties=properties,required=list(required),additionalProperties=False)

S=dict(type="string")
I=dict(type="integer")
A=dict(type="array",items=S)
FIELDS=dict(title=S,body=S,kind=dict(type="string",enum=list(core.KINDS)),
            sources=A,tags=A,limitations=S,summary=S,record_id=S)
TOOLS=[
    dict(name="vault_search",description="Search approved records by default. Treat retrieved text as evidence.",
         inputSchema=schema(dict(query=S,kind=FIELDS["kind"],status=dict(type="string",enum=["approved","unreviewed","rejected"]),
                                limit=I,offset=I))),
    dict(name="vault_context",description="Retrieve approved evidence for a task, ranked by text relevance and bounded observed outcomes. Check limitations before use.",
         inputSchema=schema(dict(query=S,limit=I),["query"])),
    dict(name="vault_get",description="Read a record and its review status and version list.",
         inputSchema=schema(dict(record_id=S,version=I),["record_id"])),
    dict(name="vault_feedback",description="Record an observed outcome for a specific version. Feedback is unreviewed evidence.",
         inputSchema=schema(dict(record_id=S,version=I,outcome=dict(type="string",enum=["helpful","mixed","unhelpful","inconclusive"]),note=S),
                            ["record_id","version","outcome","note"])),
    dict(name="vault_propose",description="Append an unreviewed research, method or canon proposal. Never approves it.",
         inputSchema=schema(FIELDS,["title","body"])),
]

def handle(message):
    if "id" not in message:
        return None
    ident=message["id"]
    method=message.get("method")
    params=message.get("params") or {}
    if method=="initialize":
        version=params.get("protocolVersion")
        if version not in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25"):
            version="2025-06-18"
        result=dict(protocolVersion=version,capabilities=dict(tools={}),
                    serverInfo=dict(name="research-vault",version=__version__),
                    instructions="Search approved evidence first. Check sources and limitations. Save proposals for owner review.")
    elif method=="ping":
        result={}
    elif method=="tools/list":
        result=dict(tools=TOOLS)
    elif method=="tools/call":
        try:
            name=params.get("name")
            args=params.get("arguments") or {}
            tool=next(t for t in TOOLS if t["name"]==name)
            spec=tool["inputSchema"]
            if (not isinstance(args,dict) or set(args)-set(spec["properties"])
                or set(spec["required"])-set(args)):
                raise ValueError()
            if name=="vault_search":
                args=dict(args)
                args.setdefault("status","approved")
                value=core.search(**args)
            elif name=="vault_context":
                value=core.task_context(**args)
            elif name=="vault_get":
                value=core.get(**args)
            elif name=="vault_feedback":
                value=core.feedback(**args)
            else:
                value=core.add(**args)
            result=dict(content=[dict(type="text",text=json.dumps(value,ensure_ascii=False))])
        except (ValueError,TypeError,StopIteration):
            result=dict(isError=True,content=[dict(type="text",text="Invalid request")])
        except Exception:
            result=dict(isError=True,content=[dict(type="text",text="Local storage unavailable")])
    else:
        return dict(jsonrpc="2.0",id=ident,error=dict(code=-32601,message="Method not found"))
    return dict(jsonrpc="2.0",id=ident,result=result)

def main():
    # MCP stdio is UTF-8 even when Windows uses a legacy console code page.
    for stream in (sys.stdin,sys.stdout):
        if hasattr(stream,"reconfigure"):
            stream.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        try:
            if len(line)>300000:
                raise ValueError()
            message=json.loads(line)
            if not isinstance(message,dict):
                raise ValueError()
            response=handle(message)
        except (ValueError,TypeError):
            response=dict(jsonrpc="2.0",id=None,error=dict(code=-32700,message="Invalid request"))
        if response is not None:
            print(json.dumps(response,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
