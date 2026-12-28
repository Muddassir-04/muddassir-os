"""Optional read-only MCP stdio adapter. No network, arbitrary SQL, paths or notes."""
import privacy
import json
import sqlite3
import sys
from pathlib import Path

VERSION = "2025-06-18"
TOOL = {"name":"topic_counts","description":"Counts by topic only. No raw notes or provider identifiers.",
        "inputSchema":{"type":"object","properties":{},"additionalProperties":False}}


def handle(db,req,session):
    def error(code):
        return {"jsonrpc":"2.0","id":req.get("id") if isinstance(req,dict) else None,
                "error":{"code":code,"message":"Request unavailable"}}
    if not isinstance(req,dict) or req.get("jsonrpc")!="2.0" or not isinstance(req.get("method"),str):
        return error(-32600)
    method = req["method"]
    if "id" not in req:
        if method=="notifications/initialized" and session.get("init"):
            session["ready"]=True
        return
    if method=="initialize":
        session.clear()
        session["init"]=True
        result={"protocolVersion":VERSION,"capabilities":{"tools":{}},
                "serverInfo":{"name":"muddassir-local","version":"1.0"}}
    elif method=="ping":
        result={}
    elif not session.get("ready"):
        return error(-32002)
    elif method=="tools/list":
        result={"tools":[TOOL]}
    elif method=="tools/call":
        params=req.get("params")
        if not isinstance(params,dict) or params.get("name")!="topic_counts" or params.get("arguments",{})!={}:
            return error(-32602)
        from memory import TOPICS
        counts={k:n for k,n in db.execute("SELECT topic,count(*) FROM interests GROUP BY topic") if k in TOPICS}
        result={"content":[{"type":"text","text":json.dumps(counts)}]}
    else:
        return error(-32601)
    return {"jsonrpc":"2.0","id":req["id"],"result":result}


if __name__=="__main__":
    if sys.argv[1:]!=["--allow-local-counts"]:
        raise SystemExit("Disabled. Review offline client and opt in explicitly.")
    uri=privacy.database().as_uri()+"?mode=ro"
    db=sqlite3.connect(uri,uri=True)
    session={}
    for line in sys.stdin:
        try:
            response=handle(db,json.loads(line),session)
        except (ValueError,sqlite3.Error,RecursionError):
            response={"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":"Invalid request or unavailable data"}}
        if response is not None:
            print(json.dumps(response),flush=True)
