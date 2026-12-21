"""Démarrage puis qualification complète sur données fictives."""
from pathlib import Path
import os, subprocess, sys

root = Path(__file__).resolve().parents[1]
ghcr = "--ghcr" in sys.argv[1:]
if ghcr:
    # Les scripts suivants appellent docker compose sans -f : ils héritent de cette sélection.
    os.environ["COMPOSE_FILE"] = os.pathsep.join(["docker-compose.yml","docker-compose.ghcr.yml"])
for script in ("scripts/up.py", "e2e/scenarios.py", "e2e/faults.py", "scripts/newman.py",
               "scripts/privacy.py", "scripts/smoke.py"):
    print(script, flush=True)
    extra = ["--ghcr"] if ghcr and script == "scripts/up.py" else []
    subprocess.run([sys.executable,"-B","-X","utf8",script,*extra],cwd=root,check=True)
