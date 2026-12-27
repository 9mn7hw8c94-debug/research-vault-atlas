"""Read-only, bounded preview of a folder explicitly selected by the user."""
import hashlib
import json
import os
from pathlib import Path

EXTENSIONS={".md",".markdown",".txt"}
BLOCKED=("password","credential","secret","private_key","id_rsa","access_token")

def scan(folder,include_text=False):
    raw=Path(folder).expanduser()
    if raw.is_symlink() or str(raw).startswith(("//","\\\\")):
        raise ValueError("Select a local folder, not a symlink or network share")
    root=raw.resolve()
    if not root.is_dir() or root==Path(root.anchor) or root==Path.home().resolve():
        raise ValueError("Select a specific existing research folder")
    rows=[];skipped=0;visited=0
    for directory,dirs,files in os.walk(root,followlinks=False):
        here=Path(directory);depth=len(here.relative_to(root).parts)
        dirs[:]=sorted(d for d in dirs if not d.startswith(".") and not (here/d).is_symlink() and depth<5)
        for name in sorted(files):
            visited+=1
            if visited>5000:raise ValueError("Folder is too large. Select a smaller folder.")
            file=here/name
            if name.startswith(".") or file.suffix.lower() not in EXTENSIONS or any(x in name.lower() for x in BLOCKED):
                continue
            if file.is_symlink() or not file.is_file():continue
            try:
                if not file.resolve().is_relative_to(root):continue
                fd=os.open(file,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
                with os.fdopen(fd,"rb") as f:data=f.read(100001)
                if len(data)>100000 or b"\0" in data:skipped+=1;continue
                content=data.decode("utf-8-sig")
                if not content.strip():skipped+=1;continue
            except (OSError,UnicodeError):
                skipped+=1;continue
            rel=file.relative_to(root).as_posix()
            row=dict(relative=rel,size=len(data),sha256=hashlib.sha256(data).hexdigest(),
                     key=hashlib.sha256(str(root/rel).encode()).hexdigest())
            if include_text:row["body"]=content
            rows.append(row)
            if len(rows)>200:raise ValueError("More than 200 text files. Select a smaller folder.")
    rows.sort(key=lambda x:x["relative"])
    fingerprint=hashlib.sha256(json.dumps([str(root),[(r["relative"],r["sha256"]) for r in rows]],
        ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    return dict(root=str(root),fingerprint=fingerprint,files=rows,skipped=skipped)
