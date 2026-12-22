"""Send dashboard actions from the coordinating chat without browser automation."""
import argparse
import json
import re
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError


def call(port, action=None):
    client=build_opener(ProxyHandler({}))
    url=f"http://127.0.0.1:{int(port)}"
    if not action:
        return json.load(client.open(url+"/state",timeout=10))
    page=client.open(url+"/",timeout=10).read().decode()
    match=re.search(r'const live=true, token="([0-9a-f]+)"',page)
    if not match:
        raise ValueError("Wrong server")
    req=Request(url+"/action",json.dumps(action).encode(),{
        "Content-Type":"application/json","X-Board-Token":match[1]})
    try:
        return json.load(client.open(req,timeout=15))
    except HTTPError as e:
        raise ValueError(json.load(e).get("error","Request failed")) from None


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["state","auto","pause","message","decision","override","dispatch"])
    parser.add_argument("--port",type=int,default=8765)
    for field in ("to","text","note","id","status"):
        parser.add_argument("--"+field,default="")
    args=vars(parser.parse_args())
    port=args.pop("port")
    data=call(port,None if args["action"]=="state" else args)
    if args["action"]=="state":
        print(json.dumps(data,ensure_ascii=False))
    else:
        print([(t["id"],t["status"]) for t in data["tasks"]])
