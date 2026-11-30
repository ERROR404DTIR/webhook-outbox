#!/usr/bin/env python3
"""A small local outbox for delivering JSON webhook events."""
from __future__ import annotations
import argparse, hashlib, hmac, json, os, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from datetime import datetime, timezone

def valid_url(url: str) -> bool:
    parsed=urllib.parse.urlsplit(url)
    return parsed.scheme in ("http","https") and bool(parsed.netloc)

def load_queue(path: Path) -> list[dict]:
    if not path.exists(): return []
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,list) or any(not isinstance(x,dict) for x in data): raise ValueError("Queue file must contain a JSON array of event objects.")
    return data

def save_queue(path: Path, queue: list[dict]) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(queue,indent=2),encoding="utf-8")
    temp.replace(path)

def enqueue(path: Path, url: str, payload: dict) -> str:
    if not valid_url(url): raise ValueError("Webhook URL must be absolute HTTP or HTTPS.")
    queue=load_queue(path); event_id=f"evt-{int(time.time()*1000)}-{len(queue)+1}"
    queue.append({"id":event_id,"url":url,"payload":payload,"attempts":0,"created_at":datetime.now(timezone.utc).isoformat()})
    save_queue(path,queue); return event_id

def deliver(event: dict, timeout: float=10, secret: str|None=None) -> tuple[bool,str]:
    body=json.dumps(event["payload"],separators=(",",":"),ensure_ascii=False).encode()
    headers={"Content-Type":"application/json","User-Agent":"WebhookOutbox/1.0","X-Event-ID":event["id"]}
    if secret:
        headers["X-Webhook-Signature"]="sha256="+hmac.new(secret.encode(),body,hashlib.sha256).hexdigest()
    request=urllib.request.Request(event["url"],data=body,headers=headers,method="POST")
    try:
        with urllib.request.urlopen(request,timeout=timeout) as response:
            return 200<=response.status<300,f"HTTP {response.status}"
    except urllib.error.HTTPError as exc: return False,f"HTTP {exc.code}"
    except (urllib.error.URLError,TimeoutError,OSError) as exc: return False,str(exc)

def flush(path: Path, attempts: int=3, timeout: float=10, secret: str|None=None) -> dict:
    if attempts<1 or timeout<=0: raise ValueError("Attempts and timeout must be positive.")
    queue=load_queue(path); pending=[]; delivered=0; failed=0
    for event in queue:
        success=False; message=""
        for _ in range(attempts):
            event["attempts"]=int(event.get("attempts",0))+1
            success,message=deliver(event,timeout,secret)
            if success: break
        if success: delivered+=1
        else:
            failed+=1; event["last_error"]=message; pending.append(event)
    save_queue(path,pending)
    return {"delivered":delivered,"pending":failed,"remaining":len(pending)}

def main() -> int:
    p=argparse.ArgumentParser(description="Queue and deliver JSON webhook events.")
    sub=p.add_subparsers(dest="command",required=True)
    add=sub.add_parser("enqueue"); add.add_argument("url"); add.add_argument("payload",help="JSON object"); add.add_argument("--queue",type=Path,default=Path("outbox.json"))
    send=sub.add_parser("flush"); send.add_argument("--queue",type=Path,default=Path("outbox.json")); send.add_argument("--attempts",type=int,default=3); send.add_argument("--timeout",type=float,default=10)
    a=p.parse_args()
    try:
        if a.command=="enqueue":
            payload=json.loads(a.payload)
            if not isinstance(payload,dict): raise ValueError("Payload must be a JSON object.")
            print("Queued",enqueue(a.queue,a.url,payload))
        else:
            report=flush(a.queue,a.attempts,a.timeout,os.environ.get("WEBHOOK_HMAC_SECRET"))
            print(json.dumps(report,indent=2))
            return 1 if report["pending"] else 0
    except (ValueError,OSError,json.JSONDecodeError) as exc: p.error(str(exc))
    return 0
if __name__=="__main__": raise SystemExit(main())
