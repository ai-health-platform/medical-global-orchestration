import os, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0,str(root/"e2e"))
from scenarios import compose, send, FLU

for service in ("db","m1","m2","m4","m3"):
    cid = compose("ps","-q",service).strip()
    status = subprocess.check_output(["docker","inspect","--format","{{.State.Health.Status}}",cid],text=True).strip()
    assert status=="healthy",service
    print(service,status)
assert send(FLU,kind="answer")["sources"]==[]
