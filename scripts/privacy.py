"""Contrôle heuristique des sources, contenus applicatifs livrés et journaux."""
import hashlib, os, re, subprocess as sp, json, tarfile
from check_consistency import REPOS, ROOT

os.chdir(ROOT)
patterns = {
    "jwt":rb"eyJ[A-Za-z0-9_-]{18,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}",
    "key":rb"(?<![\w])(?:gh[pousr]_[A-Za-z0-9]{32,}|github_pat_[\w]{50,}|sk-[\w-]{30,}|gsk_[\w]{35,}|AKIA[A-Z0-9]{16})",
    "pem":rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "dsn":rb"(?:postgres(?:ql)?|https?)://[^:/ \n]+:[\w-]{12,}@",
    "medical-id":rb"(?i)(?:patient_ssn|numero_securite_sociale|cin_patient)[\"' :]*[A-Z0-9]{6,}",
    "email":rb"(?i)\b[\w.+-]{3,}@(?:gmail|hotmail|yahoo|outlook)\.[a-z]{2,}",
    "phone":rb"(?<!\d)\+212[567]\d{8}\b",
}
rules = [(k,re.compile(v)) for k,v in patterns.items()]
issues = []


def scan(name, data):
    for label,rule in rules:
        for match in rule.finditer(data):
            if (label=="phone" and name in {"medical_appointment_M1/"+f for f in
                    ("README.md","tests/base.py","tests/test_import.py","tests/test_nlp.py")}
                    and hashlib.sha256(match.group()).hexdigest()=="fa9a56480ffa85d7cbd4b11e57279ccc5fcb2779f69fb66f6d49478f77b3a838"):
                print("Known M1 fixture",name)
                continue
            issues.append((name,label))


ghcr = "docker-compose.ghcr.yml" in os.environ.get("COMPOSE_FILE","")
for repo in [ROOT]+[ROOT.parent/r for r in REPOS]:
    if ghcr and not repo.exists():
        # Mode GHCR : les sources ne sont pas sur le poste, seules les images publiées sont contrôlées plus bas.
        print(repo.name,"absent en mode GHCR, sources non contrôlées")
        continue
    files = sp.check_output(["git","ls-files","-z","--cached","--others","--exclude-standard"],cwd=repo).decode().split("\0")
    for file in filter(None,files):
        path = repo/file
        if not path.is_file():
            continue
        if path.name==".env" or path.suffix in (".xls",".xlsx",".sqlite3"):
            issues.append((file,"sensitive-file"))
        scan(repo.name+"/"+file,path.read_bytes())
    print(repo.name,"files",len(files)-1)

logs = sp.check_output(["docker","compose","logs","--no-color"],stderr=sp.STDOUT)
scan("logs",logs)
cfg = json.loads(sp.check_output(["docker","compose","config","--format","json"]))
for service in ["m1","m2","m3","m4","db"]:
    cid = sp.check_output(["docker","compose","ps","-q",service],text=True).strip()
    image = sp.check_output(["docker","inspect","-f","{{.Image}}",cid],text=True).strip()
    meta = sp.check_output(["docker","image","inspect",image])+sp.check_output(["docker","history","--no-trunc",image])
    scan(service+"/metadata",meta)
    for key,val in cfg["services"][service]["environment"].items():
        if any(k in key for k in ("SECRET","TOKEN","PASSWORD")) and val:
            if val.encode() in logs or val.encode() in meta:
                issues.append((service,"configured value"))
    if service=="db":
        continue
    # Lire le système de fichiers d'un conteneur vierge, sans volume ni variables d'exécution.
    tmp = sp.check_output(["docker","create",image],text=True).strip()
    try:
        count=0
        with sp.Popen(["docker","cp",tmp+":/app","-"],stdout=sp.PIPE) as cp:
            with tarfile.open(fileobj=cp.stdout,mode="r|*") as tar:
                for item in tar:
                    if item.isfile():
                        if item.name.endswith(("/.env",".xlsx",".sqlite3")):
                            issues.append((item.name,"sensitive-file"))
                        scan(service+"/"+item.name,tar.extractfile(item).read())
                        count+=1
            cp.stdout.read()
        assert cp.returncode==0 and count>0
        print(service,"image files",count)
    finally:
        sp.check_call(["docker","rm","-v",tmp],stdout=sp.DEVNULL)
assert not re.search(rb'"diagnosis_state"\s*:\s*"[^"]+"',logs)
print("Candidates", len(issues))
for item in issues:
    print(*item)
if issues:
    raise SystemExit(1)
