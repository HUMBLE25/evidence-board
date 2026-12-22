"""Operator-supplied capabilities. Never take file paths from the model."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile


class Access:
    def __init__(self, mode, paths=()):
        if mode not in ("text", "read", "edit", "web"):
            raise ValueError("Unknown permission")
        self.mode = mode
        self.paths = {}
        self.seen = {}
        if not isinstance(paths, (list, tuple)) or bool(paths) != (mode in ("read","edit")):
            raise ValueError("File grant mismatch")
        for i, raw in enumerate(paths):
            path = Path(raw)
            if not path.is_absolute() or str(path).startswith(("//", "\\\\")):
                raise ValueError("Local absolute path required")
            self.check(path)
            self.paths[str(i+1)+"-"+path.name] = path

    @staticmethod
    def check(path):
        if (not path.is_file() or path.resolve(strict=True)!=path or path.stat().st_nlink!=1
                or path.stat().st_size>128000 or ":" in path.name):
            raise ValueError("Use small regular files")

    def instructions(self):
        if self.mode=="web":
            return "Use live web search only. Cite opened public sources with URLs. Never submit private data."
        if self.paths:
            return ("Use only board_read"+(" and board_write" if self.mode=="edit" else "")+
                    " for these file IDs: "+json.dumps(list(self.paths),ensure_ascii=False)+
                    ". Read before writing. No shell or network. Report all changes and unrun tests.")
        return "Respond only in text. Do not use tools, access files or contact external services."

    def specs(self):
        if not self.paths:
            return []
        specs=[]
        for name, desc in [("board_read","Read a granted UTF-8 file by ID"),
                           ("board_write","Replace an already read file with full UTF-8 content")]:
            if name=="board_write" and self.mode!="edit":
                continue
            props={"file":{"type":"string","enum":list(self.paths)}}
            if name=="board_write":
                props["content"]={"type":"string"}
            specs.append(dict(type="function", name=name, description=desc,
                              inputSchema=dict(type="object",properties=props,required=list(props),
                                               additionalProperties=False)))
        return specs

    def execute(self, name, args):
        key=args["file"]
        path=self.paths[key]
        self.check(path)
        raw=path.read_bytes()
        if b"\x00" in raw:
            raise ValueError("Binary")
        if name=="board_read":
            self.seen[key]=raw
            return raw.decode("utf-8-sig")
        if name!="board_write" or self.mode!="edit" or self.seen.get(key)!=raw:
            raise PermissionError
        data=args["content"].encode("utf8")
        if not data.strip() or len(data)>128000 or b"\x00" in data:
            raise ValueError("Invalid content")
        if raw.startswith(b"\xef\xbb\xbf"):
            data=b"\xef\xbb\xbf"+data
        if b"\r\n" in raw:
            data=data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
        if len(data)>128000:
            raise ValueError("Too large")
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            tmp.write(data)
        try:
            self.check(path)
            if path.read_bytes()!=raw:
                raise PermissionError
            shutil.copymode(path,tmp.name)
            os.replace(tmp.name,path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
        self.seen[key]=data
        return "Saved SHA256 "+hashlib.sha256(data).hexdigest()


def grants(path, root, data):
    if not path:
        return {}
    plan={t["id"]:t for t in data["tasks"]}
    result={}
    writers=set()
    for key, cfg in json.loads(path.read_text("utf-8-sig")).items():
        task=plan[key]
        access=Access(cfg["mode"], cfg.get("files",[]))
        if cfg["owner"]!=task["owner"] or task["permission"]!=access.mode or access.mode=="text":
            raise ValueError("Grant must match the planned task and owner")
        for file in access.paths.values():
            if file.is_relative_to(root) or file==path.resolve() or (access.mode=="edit" and file in writers):
                raise ValueError("Separate work files from board data and conflicting writers")
            if access.mode=="edit":
                writers.add(file)
        result[key]=(task["source_plan"],cfg)
    return result
