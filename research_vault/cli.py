"""Owner command-line tools for local records and backups."""
import argparse
import json
import sys
from . import core

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    s=sub.add_parser("search")
    s.add_argument("query",nargs="?",default="")
    s.add_argument("--status",choices=["all","approved","unreviewed","rejected"],default="all")
    g=sub.add_parser("get");g.add_argument("id");g.add_argument("--version",type=int)
    a=sub.add_parser("add");a.add_argument("--json",action="store_true",help="Read record JSON from stdin")
    r=sub.add_parser("review");r.add_argument("id");r.add_argument("version",type=int)
    r.add_argument("decision",choices=core.DECISIONS);r.add_argument("--note",default="")
    b=sub.add_parser("backup");b.add_argument("destination")
    sub.add_parser("check")
    args=p.parse_args()
    try:
        if args.command=="search":
            result=core.search(args.query,status=args.status)
        elif args.command=="get":
            result=core.get(args.id,args.version)
        elif args.command=="add":
            result=core.add(**json.load(sys.stdin))
        elif args.command=="review":
            result=core.review(args.id,args.version,args.decision,args.note)
        elif args.command=="backup":
            result=core.backup(args.destination)
        else:
            result=core.check()
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if not isinstance(result,dict) or result.get("ok",True) else 1
    except (ValueError,TypeError,OSError,RuntimeError) as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 1
