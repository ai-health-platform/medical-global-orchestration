"""Uniquement sur la pile locale de démonstration."""
import socket, subprocess, time, uuid
from scenarios import send, compose, APPT, FLU

AUTH = """
import json, urllib.request as u, urllib.error, sys, os
port, path, mode = sys.argv[1:]
if mode == "empty":
    os.environ.update(INTERNAL_TOKEN="",DJANGO_SETTINGS_MODULE="config.settings")
    import django
    django.setup()
    from django.test import Client
    client = Client(HTTP_HOST="localhost")
    assert client.get("/health").status_code == 200
for token in [None,"wrong-token"]:
    h = {"X-Request-ID":"req-abc12345", "Content-Type":"application/json"}
    if token:
        h["X-Internal-Token"]=token
    if mode == "empty":
        res=client.post(path,b"{}",content_type="application/json",headers=h)
        assert res.status_code==401
        obj=res.json()
    else:
        try:
            u.urlopen(u.Request("http://localhost:"+port+path,b"{}",h),timeout=5)
            raise AssertionError()
        except urllib.error.HTTPError as res:
            assert res.code==401
            assert res.headers["X-Request-ID"]=="req-abc12345"
            obj=json.load(res)
    assert obj["status"]=="error" and obj["request_id"]=="req-abc12345"
    assert obj["error"]["code"]=="UNAUTHORIZED"
    assert set(obj["error"])=={"code","message","details","retryable"}
"""
PROBE = """
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sys,time
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
    def do_POST(self):
        print(self.headers["X-Request-ID"],flush=True)
        if self.headers["X-Request-ID"].startswith("slow-"):
            time.sleep(36)
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"private":"RAW_CANARY"}')
ThreadingHTTPServer(("0.0.0.0",int(sys.argv[1])),Handler).serve_forever()
"""


def health():
    return compose("exec","-T","m4","python","-c",
        "import urllib.request,json; print(json.load(urllib.request.urlopen('http://localhost:8004/health'))['status'])").strip()


def run():
    for port in (8001,8002,8003,8004):
        with socket.socket() as sock:
            sock.settimeout(1)
            assert (sock.connect_ex(("127.0.0.1",port)) == 0) == (port==8003)
    print("Ports OK")
    for service,path in (("m1","/v1/appointments/requests"),("m2","/v1/questions/general"),("m4","/v1/orchestrate")):
        for mode in ("live","empty"):
            compose("exec","-T",service,"python","-c",AUTH,"800"+service[1],path,mode)
            print(service,mode,"401 OK",flush=True)
    for target, broken, other, attempts in [("m2",FLU,APPT,2),("m1",APPT,FLU,1)]:
        cid = None
        try:
            compose("stop",target)
            assert health()=="degraded"
            send(other,kind="appointment" if target=="m2" else "answer")
            assert send(broken,code=503)["code"]=="SERVICE_UNAVAILABLE"
            print(target,"stopped, degraded, isolation OK")
            cid = compose("run","-d","--rm","--no-deps","--use-aliases","--entrypoint",
                          "python",target,"-c",PROBE,"800"+target[1]).strip()
            time.sleep(2)
            error = send(broken,code=502)
            assert error["code"]=="INVALID_SERVICE_RESPONSE" and "RAW_CANARY" not in str(error)
            rid = "slow-"+uuid.uuid4().hex[:8]
            assert send(broken,rid=rid,code=504)["code"]=="SERVICE_TIMEOUT"
            count = subprocess.check_output(["docker","logs",cid]).decode().splitlines().count(rid)
            assert count==attempts, count
            print(target,"502, 504, attempts",count,flush=True)
        finally:
            if cid:
                subprocess.run(["docker","stop","-t","1",cid],check=False)
            compose("up","-d","--no-deps","--wait",target)
        assert health()=="ok"


if __name__=="__main__":
    run()
