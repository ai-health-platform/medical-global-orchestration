"""Démonstration facultative avec un modèle Ollama déjà installé sur l'hôte."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("--ghcr", action="store_true", help="Conserver les images GHCR démarrées par scripts/up.py --ghcr")
args = parser.parse_args()
ghcr = args.ghcr or "docker-compose.ghcr.yml" in os.environ.get("COMPOSE_FILE", "")
os.chdir(Path(__file__).resolve().parents[1])
base = "http://127.0.0.1:11434"
model = os.environ.get("OLLAMA_MODEL", "llama3.1:latest")
with urlopen(base+"/api/tags", timeout=5) as response:
    if model not in {m["name"] for m in json.load(response)["models"]}:
        raise SystemExit("Modèle local absent. Indiquer OLLAMA_MODEL sans télécharger de modèle.")
print("Préchargement local de", model, flush=True)
payload = {"model": model, "stream": False, "keep_alive": "15m",
           "messages": [{"role":"user","content":"Réponds simplement OK."}],
           "options": {"num_predict": 3}}
with urlopen(Request(base+"/api/chat", data=json.dumps(payload).encode(),
                     headers={"Content-Type":"application/json"}),timeout=120) as response:
    assert json.load(response)["done"]
files = ["docker-compose.yml"] + (["docker-compose.ghcr.yml"] if ghcr else []) + ["docker-compose.ollama.yml"]
command = ["docker","compose"] + [arg for name in files for arg in ("-f", name)]
subprocess.run(command+["up","-d","--no-deps","--wait","m2"],check=True)
subprocess.run(command+["exec","-T","m2","python","-c",
    "import urllib.request as u; assert u.urlopen('http://host.docker.internal:11434/api/tags',timeout=4).status==200"],check=True)
print("M2 connecté à Ollama")
