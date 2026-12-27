"""Immutable records, explicit reviews, local search and verified SQLite backups."""
from contextlib import contextmanager, closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid
from urllib.parse import urlsplit

KINDS = ("research", "canon", "method")
DECISIONS = ("approved", "rejected")
EXTERNAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS external_files(
 source_key TEXT PRIMARY KEY, record_id TEXT NOT NULL, version INTEGER NOT NULL,
 fingerprint TEXT NOT NULL, root TEXT NOT NULL, relative TEXT NOT NULL, updated TEXT NOT NULL,
 FOREIGN KEY(record_id,version) REFERENCES versions(id,version));
CREATE TABLE IF NOT EXISTS external_history(
 id INTEGER PRIMARY KEY, source_key TEXT NOT NULL, record_id TEXT NOT NULL, version INTEGER NOT NULL,
 fingerprint TEXT NOT NULL, created TEXT NOT NULL,
 FOREIGN KEY(record_id,version) REFERENCES versions(id,version));
CREATE TRIGGER IF NOT EXISTS external_history_no_update BEFORE UPDATE ON external_history
 BEGIN SELECT RAISE(ABORT,'immutable source history'); END;
CREATE TRIGGER IF NOT EXISTS external_history_no_delete BEFORE DELETE ON external_history
 BEGIN SELECT RAISE(ABORT,'immutable source history'); END;
PRAGMA user_version=3;
"""
FEEDBACK_SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback(
 id INTEGER PRIMARY KEY, record_id TEXT NOT NULL, version INTEGER NOT NULL,
 outcome TEXT NOT NULL CHECK(outcome IN ('helpful','mixed','unhelpful','inconclusive')),
 note TEXT NOT NULL, created TEXT NOT NULL,
 FOREIGN KEY(record_id,version) REFERENCES versions(id,version));
CREATE TRIGGER IF NOT EXISTS feedback_no_update BEFORE UPDATE ON feedback
 BEGIN SELECT RAISE(ABORT,'immutable feedback'); END;
CREATE TRIGGER IF NOT EXISTS feedback_no_delete BEFORE DELETE ON feedback
 BEGIN SELECT RAISE(ABORT,'immutable feedback'); END;
PRAGMA user_version=2;
"""
SCHEMA = """
CREATE TABLE IF NOT EXISTS versions(
 row_id INTEGER PRIMARY KEY, id TEXT NOT NULL, version INTEGER NOT NULL,
 created TEXT NOT NULL, payload TEXT NOT NULL, checksum TEXT NOT NULL,
 UNIQUE(id,version));
CREATE TABLE IF NOT EXISTS decisions(
 id INTEGER PRIMARY KEY, record_id TEXT NOT NULL, version INTEGER NOT NULL,
 decision TEXT NOT NULL CHECK(decision IN ('approved','rejected')),
 note TEXT NOT NULL, created TEXT NOT NULL,
 FOREIGN KEY(record_id,version) REFERENCES versions(id,version));
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY, event TEXT NOT NULL, record_id TEXT NOT NULL,
 version INTEGER NOT NULL, created TEXT NOT NULL);
CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
 title, body, tags, tokenize='unicode61');
CREATE TRIGGER IF NOT EXISTS versions_no_update BEFORE UPDATE ON versions
 BEGIN SELECT RAISE(ABORT,'immutable version'); END;
CREATE TRIGGER IF NOT EXISTS versions_no_delete BEFORE DELETE ON versions
 BEGIN SELECT RAISE(ABORT,'immutable version'); END;
CREATE TRIGGER IF NOT EXISTS decisions_no_update BEFORE UPDATE ON decisions
 BEGIN SELECT RAISE(ABORT,'immutable review'); END;
CREATE TRIGGER IF NOT EXISTS decisions_no_delete BEFORE DELETE ON decisions
 BEGIN SELECT RAISE(ABORT,'immutable review'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
 BEGIN SELECT RAISE(ABORT,'immutable audit'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
 BEGIN SELECT RAISE(ABORT,'immutable audit'); END;
PRAGMA user_version=1;
"""

def now():
    return datetime.now(timezone.utc).isoformat()

def default_path():
    return Path(os.environ.get("VAULT_DB", Path.home()/".research-vault"/"vault-v1.sqlite3")).expanduser()

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def text(value, name, limit, required=True):
    if not isinstance(value, str) or len(value)>limit or (required and not value.strip()):
        raise ValueError("Invalid "+name)
    return value

def strings(value, name, limit=40, length=300):
    if not isinstance(value,list) or len(value)>limit:
        raise ValueError("Invalid "+name)
    return [text(v,name,length) for v in value]

def identifier(value):
    try:
        return str(uuid.UUID(value))
    except (TypeError, ValueError, AttributeError):
        raise ValueError("Invalid record ID") from None

def payload(title,body,kind="research",sources=None,tags=None,limitations="",summary=""):
    if kind not in KINDS:
        raise ValueError("Invalid kind")
    sources=strings([] if sources is None else sources,"sources",50,2000)
    for url in sources:
        u=urlsplit(url)
        if u.scheme not in ("https","http") or not u.hostname or u.username or u.password:
            raise ValueError("Sources must be HTTP(S) links without credentials")
    return dict(title=text(title,"title",300),body=text(body,"body",100000),
                kind=kind,sources=sources,tags=strings([] if tags is None else tags,"tags",40,100),
                limitations=text(limitations,"limitations",10000,False),
                summary=text(summary,"summary",10000,False))

@contextmanager
def connect(path=None):
    path=Path(path) if path is not None else default_path()
    if path.is_symlink():
        raise ValueError("Database symlinks are not supported")
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    except FileExistsError:
        pass
    else:
        os.close(fd)
    c=sqlite3.connect(str(path),timeout=15)
    c.row_factory=sqlite3.Row
    try:
        c.execute("PRAGMA foreign_keys=ON")
        version=c.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0,1,2,3):
            raise ValueError("Unsupported database schema")
        if version==0:
            if c.execute("SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1").fetchone():
                raise ValueError("Legacy database detected. Preserve it and use a new VAULT_DB path.")
            c.executescript(SCHEMA)
        if version<2:
            c.executescript(FEEDBACK_SCHEMA)
        if version<3:
            c.executescript(EXTERNAL_SCHEMA)
        yield c
    finally:
        c.close()

def add(title,body,kind="research",sources=None,tags=None,limitations="",summary="",record_id=None,path=None,_origin=None):
    data=payload(title,body,kind,sources,tags,limitations,summary)
    encoded=canonical(data)
    ident=identifier(record_id) if record_id else str(uuid.uuid4())
    with connect(path) as c, c:
        c.execute("BEGIN IMMEDIATE")
        if _origin:
            prior=c.execute("SELECT * FROM external_files WHERE source_key=?",(_origin["key"],)).fetchone()
            if prior and prior["fingerprint"]==_origin["sha256"]:
                return dict(id=prior["record_id"],version=prior["version"],status="unchanged")
            if prior:
                ident=prior["record_id"];record_id=ident
        last=c.execute("SELECT max(version) FROM versions WHERE id=?",(ident,)).fetchone()[0]
        if record_id and last is None:
            raise ValueError("Unknown record")
        version=(last or 0)+1
        stamp=now()
        cur=c.execute("INSERT INTO versions(id,version,created,payload,checksum) VALUES(?,?,?,?,?)",
                      (ident,version,stamp,encoded,digest(encoded)))
        c.execute("INSERT INTO search_index(rowid,title,body,tags) VALUES(?,?,?,?)",
                  (cur.lastrowid,title,body+" "+summary," ".join(data["tags"])))
        if _origin:
            c.execute("""INSERT INTO external_files VALUES(?,?,?,?,?,?,?)
              ON CONFLICT(source_key) DO UPDATE SET record_id=excluded.record_id,version=excluded.version,
              fingerprint=excluded.fingerprint,root=excluded.root,relative=excluded.relative,updated=excluded.updated""",
              (_origin["key"],ident,version,_origin["sha256"],_origin["root"],_origin["relative"],stamp))
            c.execute("INSERT INTO external_history(source_key,record_id,version,fingerprint,created) VALUES(?,?,?,?,?)",
                      (_origin["key"],ident,version,_origin["sha256"],stamp))
        c.execute("INSERT INTO audit(event,record_id,version,created) VALUES(?,?,?,?)",
                  ("external_import" if _origin else "add",ident,version,stamp))
    return dict(id=ident,version=version,status="unreviewed",checksum=digest(encoded))

def review(record_id,version,decision,note="",path=None):
    ident=identifier(record_id)
    if type(version) is not int or version<1 or decision not in DECISIONS:
        raise ValueError("Invalid review")
    text(note,"review note",10000,False)
    with connect(path) as c, c:
        c.execute("BEGIN IMMEDIATE")
        if not c.execute("SELECT 1 FROM versions WHERE id=? AND version=?",(ident,version)).fetchone():
            raise ValueError("Unknown version")
        stamp=now()
        c.execute("INSERT INTO decisions(record_id,version,decision,note,created) VALUES(?,?,?,?,?)",
                  (ident,version,decision,note,stamp))
        c.execute("INSERT INTO audit(event,record_id,version,created) VALUES(?,?,?,?)",
                  ("review:"+decision,ident,version,stamp))
    return dict(id=ident,version=version,status=decision)

STATUS = """coalesce((SELECT d.decision FROM decisions d WHERE d.record_id=v.id
 AND d.version=v.version ORDER BY d.id DESC LIMIT 1),'unreviewed')"""

def unpack(row):
    return dict(json.loads(row["payload"]),id=row["id"],version=row["version"],
                created=row["created"],checksum=row["checksum"],status=row["status"])

def get(record_id,version=None,path=None):
    ident=identifier(record_id)
    if version is not None and (type(version) is not int or version<1):
        raise ValueError("Invalid version")
    with connect(path) as c:
        sql="SELECT v.*,"+STATUS+" AS status FROM versions v WHERE v.id=?"
        params=[ident]
        if version is not None:
            sql+=" AND v.version=?";params.append(version)
        row=c.execute(sql+" ORDER BY v.version DESC LIMIT 1",params).fetchone()
        if not row:
            raise ValueError("Unknown record")
        result=unpack(row)
        result["reviews"]=[dict(x) for x in c.execute(
            "SELECT decision,note,created FROM decisions WHERE record_id=? AND version=? ORDER BY id",
            (ident,row["version"]))]
        result["external_sources"]=[dict(x) for x in c.execute(
            "SELECT source_key,fingerprint,created FROM external_history WHERE record_id=? AND version=?",
            (ident,row["version"]))]
        result["feedback"]=[dict(x) for x in c.execute(
            "SELECT outcome,note,created FROM feedback WHERE record_id=? AND version=? ORDER BY id",
            (ident,row["version"]))]
        result["versions"]=[x[0] for x in c.execute(
            "SELECT version FROM versions WHERE id=? ORDER BY version",(ident,))]
        return result

def search(query="",kind="",status="all",limit=30,offset=0,path=None,match_any=False):
    text(query,"query",500,False)
    if kind and kind not in KINDS or status not in ("all","approved","rejected","unreviewed"):
        raise ValueError("Invalid filter")
    if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or offset<0:
        raise ValueError("Invalid pagination")
    terms=re.findall(r"\w+",query,flags=re.UNICODE)[:30]
    match=(" OR " if match_any else " AND ").join('"'+t+'"' for t in terms)
    if query.strip() and not terms:
        return []
    # Select the newest version in the requested review state before searching.
    condition=" WHERE status=?" if status=="approved" else ""
    sql=("WITH states AS (SELECT v.*,"+STATUS+" AS status FROM versions v), "
         "chosen AS (SELECT *,row_number() OVER(PARTITION BY id ORDER BY version DESC) AS rn FROM states"
         +condition+") SELECT v.* FROM chosen v ")
    args=[status] if status=="approved" else []
    if match:
        sql+="JOIN search_index ON search_index.rowid=v.row_id "
    sql+="WHERE v.rn=1 "
    if match:
        sql+="AND search_index MATCH ? ";args.append(match)
    if status in ("unreviewed","rejected"):
        sql+="AND v.status=? ";args.append(status)
    if kind:
        sql+="AND json_extract(v.payload,'$.kind')=? ";args.append(kind)
    sql+=("ORDER BY bm25(search_index),v.created DESC " if match else "ORDER BY v.created DESC ")
    sql+="LIMIT ? OFFSET ?";args.extend([limit,offset])
    with connect(path) as c:
        return [unpack(row) for row in c.execute(sql,args)]

def check(path=None):
    with connect(path) as c:
        integrity=[r[0] for r in c.execute("PRAGMA integrity_check")]
        fk=list(c.execute("PRAGMA foreign_key_check"))
        rows=c.execute("SELECT row_id,payload,checksum FROM versions").fetchall()
        bad=sum(digest(r["payload"])!=r["checksum"] for r in rows)
        missing=c.execute("SELECT count(*) FROM versions v LEFT JOIN search_index s ON s.rowid=v.row_id WHERE s.rowid IS NULL").fetchone()[0]
        extra=c.execute("SELECT count(*) FROM search_index s LEFT JOIN versions v ON v.row_id=s.rowid WHERE v.row_id IS NULL").fetchone()[0]
        return dict(ok=integrity==["ok"] and not fk and not bad and not missing and not extra,
                    versions=len(rows),checksum_errors=bad,missing_index=missing,extra_index=extra,
                    foreign_key_errors=len(fk),sqlite=integrity)

def backup(destination,path=None):
    dest=Path(destination).expanduser()
    if dest.exists() or dest.is_symlink():
        raise ValueError("Backup destination must not exist")
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600);os.close(fd)
    try:
        with connect(path) as src, closing(sqlite3.connect(str(dest))) as target:
            src.backup(target)
        result=check(dest)
        if not result["ok"]:
            raise ValueError("Backup verification failed")
        return result
    except Exception:
        dest.unlink(missing_ok=True)
        raise

def feedback(record_id,version,outcome,note,path=None):
    ident=identifier(record_id)
    if type(version) is not int or version<1 or outcome not in ("helpful","mixed","unhelpful","inconclusive"):
        raise ValueError("Invalid feedback")
    text(note,"feedback note",10000)
    with connect(path) as c, c:
        c.execute("BEGIN IMMEDIATE")
        if not c.execute("SELECT 1 FROM versions WHERE id=? AND version=?",(ident,version)).fetchone():
            raise ValueError("Unknown record version")
        stamp=now()
        c.execute("INSERT INTO feedback(record_id,version,outcome,note,created) VALUES(?,?,?,?,?)",
                  (ident,version,outcome,note,stamp))
        c.execute("INSERT INTO audit(event,record_id,version,created) VALUES(?,?,?,?)",
                  ("feedback:"+outcome,ident,version,stamp))
    return dict(id=ident,version=version,outcome=outcome)

def task_context(query,limit=5,path=None):
    text(query,"task query",500)
    if type(limit) is not int or not 1<=limit<=10:
        raise ValueError("Invalid context limit")
    stop={"a","an","the","to","for","of","and","in","with","my","how","do","i","make"}
    terms=[w for w in re.findall(r"\w+",query,flags=re.UNICODE) if w.lower() not in stop]
    if not terms:
        return []
    # Retrieve a wider relevant set, then use observed outcomes to adjust its order.
    # Feedback never promotes unapproved records or changes their content.
    rows=search(" ".join(terms),status="approved",limit=max(30,limit),path=path,match_any=True)
    candidates=[]
    for position,row in enumerate(rows):
        record=get(row["id"],row["version"],path=path)
        votes=[f["outcome"] for f in record["feedback"] if f["outcome"]!="inconclusive"]
        # Bound repeated feedback and shrink small samples toward neutral.
        recent=votes[-10:]
        signal=4*(recent.count("helpful")-recent.count("unhelpful"))/(len(recent)+2)
        record["retrieval"]=dict(text_rank=position+1,feedback_signal=round(signal,3),
                                 observed_outcomes=len(recent))
        candidates.append((position-signal,position,record))
    candidates.sort(key=lambda item:(item[0],item[1]))
    return [record for _,_,record in candidates[:limit]]

def overview(path=None):
    """Local library metrics and metadata gaps, not a factual verification score."""
    with connect(path) as c:
        rows=c.execute("SELECT v.*,"+STATUS+" AS status FROM versions v WHERE version=(SELECT max(x.version) FROM versions x WHERE x.id=v.id) ORDER BY v.created DESC").fetchall()
        records=[unpack(r) for r in rows]
        tags={}
        for row in records:
            for tag in set(row["tags"]):
                tags[tag]=tags.get(tag,0)+1
        activity=[dict(r) for r in c.execute(
            "SELECT a.event,a.record_id,a.version,a.created,json_extract(v.payload,'$.title') AS title FROM audit a JOIN versions v ON v.id=a.record_id AND v.version=a.version ORDER BY a.id DESC LIMIT 50")]
        gaps=[dict(id=r["id"],version=r["version"],title=r["title"],
                   missing=[name for name,absent in (("source links",not r["sources"]),
                   ("plain-language summary",not r["summary"]),("topic tags",not r["tags"])) if absent])
              for r in records if r["status"]!="rejected" and
              (not r["sources"] or not r["summary"] or not r["tags"])]
        return dict(total=len(records),statuses={s:sum(r["status"]==s for r in records)
                    for s in ("approved","unreviewed","rejected")},
                    topics=sorted(tags.items(),key=lambda x:(-x[1],x[0].lower())),
                    gaps=gaps[:100],gap_count=len(gaps),activity=activity)

def folder_preview(folder,path=None):
    from .folder_scan import scan
    result=scan(folder)
    with connect(path) as c:
        known={r["source_key"]:r["fingerprint"] for r in c.execute("SELECT source_key,fingerprint FROM external_files WHERE root=?",(result["root"],))}
    for row in result["files"]:
        row["state"]="new" if row["key"] not in known else ("unchanged" if known[row["key"]]==row["sha256"] else "changed")
    return result

def folder_import(folder,fingerprint,path=None):
    from .folder_scan import scan
    result=scan(folder,include_text=True)
    if result["fingerprint"]!=fingerprint:
        raise ValueError("Folder changed since preview. Preview it again.")
    outcomes=[]
    for row in result["files"]:
        origin=dict(row,root=result["root"])
        outcomes.append(add(Path(row["relative"]).stem[:300] or "External note",row["body"],
            tags=["external folder"],limitations="Imported from an explicitly selected local folder. Review source and claims.",
            path=path,_origin=origin))
    return dict(imported=sum(r["status"]!="unchanged" for r in outcomes),
                unchanged=sum(r["status"]=="unchanged" for r in outcomes))

def folder_roots(path=None):
    with connect(path) as c:
        return [dict(r) for r in c.execute(
            "SELECT root,max(updated) AS updated,count(*) AS files FROM external_files GROUP BY root ORDER BY updated DESC")]
