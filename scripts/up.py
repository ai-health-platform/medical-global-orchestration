import os, secrets, subprocess, sys
from check_consistency import ROOT, REPOS, check

import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--ghcr", action="store_true", help="Pull M1-M4 from GitHub Container Registry")
args = parser.parse_args()
os.chdir(ROOT)
env = ROOT / ".env"
if not env.exists():
    with env.open("x", encoding="utf8") as f:
        for line in (ROOT / ".env.example").read_text().splitlines():
            if line.startswith(("TOKEN_", "DJANGO_SECRET_", "DIAGNOSIS_STATE_SECRET=", "POSTGRES_PASSWORD=")):
                line = line.split("=")[0]+"="+secrets.token_hex(32)
            print(line,file=f)
if args.ghcr:
    os.environ["COMPOSE_FILE"] = os.pathsep.join(["docker-compose.yml","docker-compose.ghcr.yml"])
    check(registry=True)
    subprocess.run(["docker","compose","pull","m1","m2","m3","m4"], check=True)
    subprocess.run(["docker","compose","up","-d","--no-build","--wait","--wait-timeout","240"], check=True)
    subprocess.run([sys.executable,"scripts/smoke.py"],check=True)
    sys.exit(0)

values = dict(line.split("=",1) for line in env.read_text().splitlines() if "=" in line and not line.startswith("#"))
for i,repo in enumerate(REPOS,1):
    key = f"M{i}_REF"
    ref = os.getenv(key,values.get(key,"main"))
    target = ROOT.parent / repo
    if not target.exists():
        subprocess.run(["git","clone","--branch",ref,"--single-branch",
                        "https://github.com/ai-health-platform/"+repo+".git",str(target)], check=True)
    actual = subprocess.check_output(["git","-C",str(target),"branch","--show-current"],text=True).strip()
    if actual!=ref:
        raise SystemExit(f"{repo}: branche attendue {ref}, branche locale {actual}. Aucun changement automatique.")
check()
subprocess.run(["docker","compose","up","-d","--build","--wait","--wait-timeout","240"],check=True)
subprocess.run([sys.executable,"scripts/smoke.py"],check=True)
