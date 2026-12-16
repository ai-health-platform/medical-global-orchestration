import subprocess
from pathlib import Path
import os

os.chdir(Path(__file__).resolve().parents[1])
cid = subprocess.check_output(["docker","compose","ps","-q","m4"],text=True).strip()
subprocess.run(["docker","run","--rm","--network","container:"+cid,
                "-v",str(Path("postman").resolve())+":/etc/newman:ro","postman/newman:6-alpine",
                "run","medical.postman_collection.json","-e","local.postman_environment.json",
                "--env-var","m3=http://m3:8003","--timeout-request","40000","--bail"],check=True)
