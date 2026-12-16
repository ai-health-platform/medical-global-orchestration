"""Démarrage puis qualification complète sur données fictives."""
from pathlib import Path
import subprocess, sys

root = Path(__file__).resolve().parents[1]
for script in ("scripts/up.py", "e2e/scenarios.py", "e2e/faults.py", "scripts/newman.py",
               "scripts/privacy.py", "scripts/smoke.py"):
    print(script, flush=True)
    subprocess.run([sys.executable,"-B","-X","utf8",script],cwd=root,check=True)
