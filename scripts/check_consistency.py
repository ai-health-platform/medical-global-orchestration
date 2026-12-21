import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPOS = ["medical_appointment_M1","medical_knowledge_service_M2","medical-platform-M3","medical_backend_orchestrator_M4"]


def check(registry=False):
    os.chdir(ROOT)
    for i, repo in enumerate([] if registry else REPOS,1):
        source = ROOT.parent / repo / "docs/openapi.yaml"
        snapshot = ROOT / f"contracts/m{i}/openapi.yaml"
        assert source.read_text(encoding="utf-8-sig") == snapshot.read_text(encoding="utf-8-sig"), repo
    cfg = json.loads(subprocess.check_output(["docker","compose","config","--format","json"]))
    services = cfg["services"]
    if registry:
        for i, repo in enumerate(REPOS,1):
            service = services[f"m{i}"]
            assert "build" not in service
            assert service["image"].startswith("ghcr.io/ai-health-platform/"+repo.lower()+":")
    assert set(services)=={"m1","m2","m3","m4","db"}
    assert [s for s,v in services.items() if v.get("ports")]==["m3"]
    port, = services["m3"]["ports"]
    assert int(port["published"])==port["target"]==8003 and port["host_ip"]=="127.0.0.1"
    # Comptes et sessions de M3 : volume nommé dédié, jamais partagé avec la base de M1.
    m3_volumes = [(v["type"],v["source"],v["target"]) for v in services["m3"].get("volumes",[])]
    assert m3_volumes==[("volume","m3-accounts","/app/var")], m3_volumes
    assert "storage" not in services["m3"]["networks"]
    env = {s:v["environment"] for s,v in services.items()}
    for i in range(1,5):
        name = f"m{i}"
        assert name in env[name]["DJANGO_ALLOWED_HOSTS"].split(",")
        assert f":800{i}/" in str(services[name]["healthcheck"]["test"])
    assert env["m1"]["POSTGRES_HOST"]=="db" and env["db"]["POSTGRES_PASSWORD"]==env["m1"]["POSTGRES_PASSWORD"]
    assert len({env[s]["DJANGO_SECRET_KEY"] for s in env if s!="db"})==4
    tokens = set()
    for src,dst in [(3,4),(4,1),(4,2)]:
        a,b = env[f"m{src}"],env[f"m{dst}"]
        token = a[f"M{dst}_INTERNAL_TOKEN"]
        assert token and token == b["INTERNAL_TOKEN"]
        tokens.add(token)
        assert a[f"M{dst}_BASE_URL"] == f"http://m{dst}:800{dst}"
    assert len(tokens)==3
    assert all(cfg["networks"][n]["internal"] for n in ("storage","appointments","knowledge","gateway"))
    assert not set(services["m1"]["networks"]).intersection(services["m2"]["networks"])
    assert float(env["m3"]["M4_TIMEOUT_S"])==30
    assert [float(env["m4"][k+"_TIMEOUT_S"]) for k in ("M1","M2_DIAGNOSIS","M2_GENERAL")]==[5,10,20]
    print("OK hosts, links, ports, timeouts, networks")


if __name__=="__main__":
    check()
