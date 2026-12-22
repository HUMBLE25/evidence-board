"""Render a project directory. Python 3.10+, standard library only."""
import argparse, hashlib, secrets, os
from hub import location, Hub, controls, load_log, atomic
from schedule import schedule
from access import grants
import json
import re
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
TEMPLATE = (HOME / "assets/board.html").read_text("utf-8-sig")
STATES = ("대기", "진행", "부분 확인", "차단", "검토 요청", "완료")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(root, name):
    p = root / name
    require(p.resolve().is_relative_to(root) and p.stat().st_size <= 2000000, name)
    data = json.loads(p.read_text("utf-8-sig"))
    require(isinstance(data, dict), name)
    return data


def string(d, key, default=None):
    x = d.get(key, default)
    require(isinstance(x, str) and (default is not None or x.strip()), key)
    return x.strip()


def model(folder, log=None):
    root = Path(folder).resolve()
    plan = read(root, "plan.json")
    if log is None:
        log=load_log(root)
    pins=controls(log)
    tasks = {}
    require(isinstance(plan.get("tasks"), list) and plan["tasks"], "과업 목록 필요")
    for t in plan["tasks"]:
        require(isinstance(t, dict), "과업 형식")
        key = string(t, "id")
        require(re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,39}", key) and key.lower() not in
                {i.lower() for i in tasks}, "중복 또는 잘못된 ID " + key)
        item = {k: string(t, k) for k in ("area", "group", "name", "owner", "accept")}
        deps = t.get("deps", [])
        require(isinstance(deps, list) and all(isinstance(i, str) for i in deps)
                and len(set(deps)) == len(deps), key + " 선행 목록")
        mode=string(t,"permission","text")
        require(mode in ("text","read","edit","web"), "권한 확인")
        signature=hashlib.sha256(json.dumps([plan["goal"], t,plan.get("workers")],sort_keys=True).encode()).hexdigest()
        tasks[key] = dict(item, permission=mode, source_plan=signature, id=key, deps=deps, next=string(t, "next", ""),
                          input=string(t,"input",""), due=string(t, "due", ""), kind=string(t, "kind", ""))
    schedule(list(tasks.values()),plan)
    reports = root / "reports"
    require(not reports.is_symlink() and reports.resolve().is_relative_to(root), "보고 경로")
    for f in reports.glob("*.json"):
        require(f.stem in tasks, "등록되지 않은 보고 " + f.name)
    pending = dict(tasks)
    while pending:
        ready = [i for i, t in pending.items() if all(j in tasks and j not in pending for j in t["deps"])]
        require(ready, "선행 ID 누락 또는 순환 " + ", ".join(pending))
        for key in ready:
            t = pending.pop(key)
            deps = [tasks[j] for j in t["deps"]]
            t["level"] = max((j["level"] + 1 for j in deps), default=0)
            t["waiting"] = [j["id"] for j in deps if j["status"] != "완료"]
            exists = (reports / (key + ".json")).is_file()
            r = read(root, "reports/" + key + ".json") if exists else {}
            if exists:
                require(string(r, "owner") == t["owner"], key + " 담당 확인")
                require(string(r, "id") == key and string(r, "status") in STATES, key + " 보고 확인")
                stamp = datetime.fromisoformat(string(r, "at").replace("Z", "+00:00"))
                require(stamp.tzinfo is not None, key + " 시간대 필요")
            for k in ("note", "finding", "proof", "reviewer", "at"):
                t[k] = string(r, k, "")
            t["next"] = string(r, "next", t["next"])
            t["status"] = r.get("status", "대기")
            t["issue"] = ""
            t["auto"],t["auto_note"]=t["status"],t["note"]
            proof=t["proof"]
            p=root/proof
            t["proof_ok"]=bool(proof.startswith("evidence/") and
                p.resolve().is_relative_to(root/"evidence") and p.is_file() and p.stat().st_size>0)
            h=hashlib.sha256(json.dumps([r,t["name"],t["accept"],t["input"],t["deps"]],sort_keys=True).encode())
            if t["permission"]!="text":
                h.update(t["source_plan"].encode())
            if t["proof_ok"]:
                with p.open('rb') as f:
                    for chunk in iter(lambda:f.read(65536), b''):
                        h.update(chunk)
            t["source"]=h.hexdigest()
            t["signature"]=t["source"] if exists else ""
            t["manual"]=key in pins
            t["thread"]=t["owner"]
            if t["manual"]:
                pin=pins[key]
                t["status"]=pin["status"]
                t["note"]=pin["text"] or t["note"]
                if pin["status"]=="완료":
                    if pin.get("signature")!=t["source"]:
                        t.update(status="검토 요청", issue="보고 또는 근거 변경, 다시 검토하세요")
                    else:
                        t["reviewer"]=pin["actor"]
                        t["at"]=pin["at"]
                        stamp=datetime.fromisoformat(pin["at"])
            if t["status"]=="완료":
                if not (t["proof_ok"] and t["reviewer"] and t["auto_note"]):
                    t.update(status="검토 요청",issue="근거 파일·검토자·결과 확인 필요")
                elif t["waiting"] or any(datetime.fromisoformat(j["at"].replace("Z","+00:00"))>stamp for j in deps):
                    t.update(status="검토 요청",issue="선행 결과 재검토 필요")
            if t["waiting"] and t["status"]=="대기":
                t["status"]="선행 대기"
    rows=list(tasks.values())
    sched=schedule(rows,plan)
    allowed=plan.get("workers",[])
    tids={ev["actor"]:ev["thread_id"] for ev in log if ev.get("thread_id")}
    workers=[dict(name=w,phase="대기",thread_id=tids.get(w,""),ids=[t["id"] for t in rows if t["owner"]==w])
             for w in dict.fromkeys(allowed+[t["owner"] for t in rows])]
    return dict(title=string(plan,"title"),goal=string(plan,"goal"),due=string(plan,"due",plan.get("deadline","미정")),
                tasks=rows,schedule=sched,workers=workers,history=log[-400:],allowed=allowed,enabled=False,automatic=False)


def render(data, live=False, token=""):
    encoded=json.dumps(data,ensure_ascii=False).replace("<","\\u003c")
    return TEMPLATE.replace("__TOKEN__",json.dumps(token)).replace("__LIVE__",json.dumps(live)).replace("__PLAN__",encoded)


def project_lock(root):
    path = location(root, ".board/server.lock")
    path.parent.mkdir(exist_ok=True)
    stream = path.open("a+b")
    try:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stream.close()
        raise SystemExit("프로젝트 잠금 실패. 실행 중인 서버와 권한을 확인하세요.")
    return stream


def serve(hub, port, auto=False):
    token=secrets.token_hex(32)
    host=f"127.0.0.1:{port}"
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data, html=False):
            body=(data if html else json.dumps(data)).encode()
            self.send_response(status)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'")
            self.send_header("Content-Type",("text/html" if html else "application/json")+"; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def valid(self):
            return (self.headers.get("Host")==host and
                    self.headers.get("Origin","http://"+host)=="http://"+host and
                    self.headers.get("Sec-Fetch-Site","none") in ("none","same-origin"))

        def do_GET(self):
            if not self.valid() or self.path not in ("/","/state"):
                return self.reply(404,{})
            try:
                data=hub.snapshot()
                if self.path=="/":
                    return self.reply(200,render(data,True,token),True)
                self.reply(200,data)
            except (ValueError,KeyError,TypeError,OSError):
                self.reply(503,{"error":"계획·보고 형식을 확인하세요"})

        def do_POST(self):
            if not self.valid() or self.path!="/action" or self.headers.get("X-Board-Token")!=token:
                return self.reply(403,{"error":"화면을 다시 열어 주세요"})
            try:
                n=int(self.headers.get("Content-Length","0"))
                require(0<n<=65536,"본문 크기 초과")
                obj=json.loads(self.rfile.read(n))
                require(isinstance(obj,dict),"객체 필요")
                self.reply(200,hub.action(obj))
            except (ValueError,OSError,KeyError,TypeError,RuntimeError) as exc:
                self.reply(400,{"error":str(exc) if type(exc) is ValueError else "동작 실패. 기록을 확인하세요."})

        def log_message(self,*args):
            pass

    with HTTPServer(("127.0.0.1",port),Handler) as server:
        print("http://"+host+"/",flush=True)
        if auto:
            hub.action({"action":"auto"})
        server.timeout=1
        try:
            while True:
                server.handle_request()
                if hub.automatic:
                    try:
                        hub.allocate()
                    except (ValueError,TypeError,OSError,KeyError):
                        hub.automatic=False
                        hub.add("pause",text="입력 확인 필요")
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("project",type=Path)
    ap.add_argument("--serve",type=int,metavar="PORT")
    ap.add_argument("--grants",type=Path)
    ap.add_argument("--agents",action="store_true")
    ap.add_argument("--auto",action="store_true")
    args=ap.parse_args()
    if args.agents and not args.serve or args.auto and not args.agents:
        ap.error("--auto requires --agents, --agents requires --serve")
    root=args.project.resolve()
    data=model(root)
    out=root/"board.html"
    if out.is_symlink() or (out.exists() and not out.read_bytes()[:160].lower().startswith(b"<!doctype html><!-- evidence-board -->")):
        raise SystemExit("다른 문서인 board.html을 보존했습니다.")
    atomic(root,"board.html",render(data))
    if args.serve:
        factory=None
        if args.agents:
            from threads import Threads
            factory=Threads
        lock=project_lock(root)
        hub=Hub(root,model,factory,grants(args.grants,root,data))
        try:
            serve(hub,args.serve,args.auto)
        finally:
            hub.close()
            lock.close()
    else:
        print(out)
