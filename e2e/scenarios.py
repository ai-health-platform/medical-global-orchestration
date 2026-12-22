import datetime, hashlib, http.cookiejar, json, subprocess, time, uuid, urllib.parse, urllib.request, urllib.error, re

APPT = "Je voudrais un rendez-vous en cardiologie demain matin"
FLU = "Quels sont les symptômes de la grippe ?"
CAPITAL = "Quelle est la capitale de la France ?"
FEVER = "J'ai de la fièvre et une toux depuis 2 jours"
CHEST = "J'ai une douleur thoracique intense qui irradie dans le bras gauche"
BASE = "http://127.0.0.1:8003"
URL = BASE + "/api/v1/messages"
calls = []
private = []
# M3 exige une session : un compte fictif est créé une fois par exécution.
def browser():
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


opener = browser()
session = []
last = {}


def compose(*args):
    return subprocess.check_output(["docker","compose",*args], encoding="utf8",errors="replace")


def login(op):
    html = op.open(BASE+"/inscription",timeout=40).read().decode()
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"',html).group(1)
    password = "E2e-" + uuid.uuid4().hex
    form = dict(csrfmiddlewaretoken=token, username="e2e-"+uuid.uuid4().hex[:12],
                password1=password, password2=password)
    res = op.open(urllib.request.Request(BASE+"/inscription",urllib.parse.urlencode(form).encode()),timeout=40)
    assert res.geturl() == BASE+"/", "inscription refusée"


def unauthorized():
    rid = "req-" + uuid.uuid4().hex[:8]
    req = urllib.request.Request(URL,json.dumps({"message":FLU}).encode(),
        {"Content-Type":"application/json", "X-Request-ID":rid})
    try:
        urllib.request.urlopen(req,timeout=40)
        raise AssertionError("appel sans session accepté")
    except urllib.error.HTTPError as res:
        obj = json.loads(res.read().decode())
        assert res.code == 401 and res.headers["X-Request-ID"] == rid == obj["request_id"]
        assert obj["status"] == "error" and obj["error"]["code"] == "UNAUTHORIZED"
        assert set(obj["error"]) == {"code","message","details","retryable"}
    print(rid, 401, "UNAUTHORIZED sans session", flush=True)
    calls.append((rid, "unauthorized"))


def send(message=None, *, kind=None, code=200, rid=None, **params):
    if not session:
        login(opener)
        session.append(True)
    rid = rid or "req-" + uuid.uuid4().hex[:8]
    if message:
        params.update(message=message)
        private.append(message)
    params["request_id"] = "ignored-body-id"
    req = urllib.request.Request(URL,json.dumps(params).encode(),
        {"Content-Type":"application/json", "X-Request-ID":rid})
    start = time.monotonic()
    try:
        res = opener.open(req,timeout=40)
    except urllib.error.HTTPError as exc:
        res = exc
    raw = res.read().decode()
    elapsed = time.monotonic()-start
    result = json.loads(raw)
    last["conversation_id"] = result.get("conversation_id")
    print(rid, res.status, result.get("type",result.get("error",{}).get("code")),
          round(elapsed,3), "s", flush=True)
    assert elapsed < 40 and res.status == code and result["request_id"] == res.headers["X-Request-ID"] == rid
    assert "RAW_CANARY" not in raw
    assert not re.search(r'(?i)internal.token|authorization|https?://m[1-4]|/v1/|medical-.*-service|"service"|"route"|traceback|dummy-only',raw)
    if code == 200 and "diagnosis_state" in params:
        assert result["type"] == ("question" if result["data"]["state"]=="in_progress" else "diagnosis")
    if kind:
        assert result["type"] == kind and result["status"] == "success"
    calls.append((rid, kind))
    if code != 200:
        assert result["status"] == "error" and set(result["error"]) == {"message","details","code","retryable"}
        return result["error"]
    if kind in ("question","diagnosis") or "diagnosis_state" in params or message == FLU:
        assert result["disclaimer_required"] is True
    return result["data"]


def trace():
    time.sleep(.4)
    logs = {s:compose("logs","--no-color",s) for s in ("m1","m2","m3","m4")}
    for rid,kind in calls:
        expected = {"m3"}
        if kind not in ("clarification", "unauthorized"):
            expected.update(("m4","m1" if kind=="appointment" else "m2"))
        seen = {s for s,log in logs.items() if rid in log}
        assert seen == expected, (rid, seen, expected)
        print(rid, "logs", *sorted(seen))
    for log in logs.values():
        for phrase in private:
            assert phrase not in log and json.dumps(phrase)[1:-1] not in log
    print("Trace OK, no question or state in logs")


def call(op, method, path):
    try:
        res = op.open(urllib.request.Request(BASE+path, method=method), timeout=40)
    except urllib.error.HTTPError as exc:
        res = exc
    raw = res.read().decode()
    return res.status, raw, json.loads(raw)


def conversations():
    # Historique du compte : enregistrement, lecture sans jeton de diagnostic, propriété, suppression.
    send(FLU,kind="answer")
    cid = last["conversation_id"]
    assert cid
    send(CAPITAL,kind="answer",conversation_id=cid)
    assert last["conversation_id"] == cid
    status, _, obj = call(opener,"GET","/api/v1/conversations")
    assert status == 200 and obj["data"]["conversations"][0]["id"] == cid
    status, _, obj = call(opener,"GET","/api/v1/conversations/"+cid)
    messages = obj["data"]["messages"]
    assert status == 200 and [m["role"] for m in messages] == ["user","assistant"]*2
    assert messages[0]["content"]["text"] == FLU and messages[3]["type"] == "answer"
    d = send(FEVER,kind="question")
    did = last["conversation_id"]
    assert did and did != cid
    status, raw, obj = call(opener,"GET","/api/v1/conversations/"+did)
    assert status == 200 and obj["data"]["messages"][1]["type"] == "question"
    assert d["diagnosis_state"] not in raw and "diagnosis_state" not in raw
    other = browser()
    login(other)
    for method in ("GET","DELETE"):
        status, _, obj = call(other,method,"/api/v1/conversations/"+cid)
        assert status == 404 and obj["error"]["code"] == "NOT_FOUND", (method, status)
    status, _, obj = call(other,"GET","/api/v1/conversations")
    assert status == 200 and obj["data"]["conversations"] == []
    for item in (cid, did):
        assert call(opener,"DELETE","/api/v1/conversations/"+item)[0] == 200
        assert call(opener,"GET","/api/v1/conversations/"+item)[0] == 404
    print("Historique OK : enregistrement, lecture, propriété, suppression")


booked = {}


def availability():
    # Créneaux libres du formulaire de rendez-vous : M3 -> M4 -> M1, lecture seule, sans donnée patient.
    day = booked.get("start", "")[:10] or (datetime.date.today()+datetime.timedelta(days=2)).isoformat()
    status, raw, obj = call(opener,"GET","/api/v1/availability?date="+day+"&specialty=Cardiologie")
    assert status == 200 and obj["status"] == "success", (status, raw[:200])
    slots = obj["data"]["slots"]
    assert all(set(s) == {"date","start","end","doctor","specialty"} and s["date"] == day
               and s["specialty"] == "Cardiologie" for s in slots), slots[:2]
    assert "patient" not in raw.lower() and "contact" not in raw
    if booked:
        taken = (booked["start"][11:16], booked["doctor"])
        assert taken not in [(s["start"][11:16], s["doctor"]) for s in slots], "créneau réservé encore proposé"
    status, _, obj = call(opener,"GET","/api/v1/availability?date=demain")
    assert status == 400 and obj["error"]["code"] == "INVALID_REQUEST"
    assert call(browser(),"GET","/api/v1/availability?date="+day)[0] == 401
    print("Créneaux libres OK :", len(slots), "le", day, "sans le créneau réservé", flush=True)


def run():
    unauthorized()
    d = send(APPT,kind="appointment")
    assert d["outcome"]=="needs_information" and "contact" in d["missing_fields"]
    # Un créneau libre du planning fictif, lu via M3 -> M4 -> M1, sans réinitialiser la base :
    # les exécutions successives remplissent les journées, on prend donc le premier jour qui a encore de la place.
    free = None
    for ahead in range(1, 31):
        day = (datetime.date.today()+datetime.timedelta(days=ahead)).isoformat()
        status, raw, obj = call(opener,"GET","/api/v1/availability?date="+day)
        assert status == 200, (status, raw[:200])
        if obj["data"]["slots"]:
            free = obj["data"]["slots"][0]
            break
    assert free, "aucun créneau libre dans les 30 prochains jours du planning fictif"
    slot = free["start"][11:16]
    params = dict(contact="test@example.invalid",patient_name="Patient fictif Test",doctor=free["doctor"],
                  specialty=free["specialty"],preferred_date=free["date"],preferred_time=slot)
    rid = "req-"+uuid.uuid4().hex[:8]  # unique par exécution : l'étape 6 doit voir un nouveau rendez-vous
    d = send(APPT,kind="appointment",rid=rid,parameters=params)
    assert d["outcome"]=="confirmed", (d["outcome"], free)
    booked.update(d["appointment"])
    replay = send(APPT,kind="appointment",rid=rid,parameters=params)
    assert replay["appointment"]["id"] == d["appointment"]["id"]
    assert send(APPT,kind="appointment",parameters=params)["outcome"]=="slot_unavailable"
    print("1/1b OK",slot)
    d = send(FLU,kind="answer")
    assert d["answer"] and d["sources"]==[] and not d["fallback"]
    assert send(CAPITAL,kind="answer")["fallback"]
    print("2/3 OK")
    d = send(FEVER,kind="question")
    for i in range(12):
        state = d["diagnosis_state"]
        private.append(state)
        answer = {"question_id":d["next_question"]["question_id"],"value":("oui","non","ne_sait_pas")[i%3]}
        if not i:
            err = send(code=400, diagnosis_state=("a" if state[0]!="a" else "b")+state[1:],answer=answer)
            assert err["code"]=="INVALID_REQUEST" and err["details"]["reason"]=="INVALID_STATE"
        d = send(diagnosis_state=state,answer=answer)
        if d["state"]!="in_progress":
            break
    scores = [h["probability"] for h in d["hypotheses"]]
    assert i>=2 and d["state"]=="final" and len(scores)<=5 and scores==sorted(scores,reverse=True)
    print("4 OK",i+1,"steps",len(scores),"hypotheses")
    assert send(CHEST,kind="diagnosis")["state"]=="emergency"
    send("Bonjour",kind="clarification")
    print("5/6 OK")
    for prefix in ("Que faire ? ", "Je voudrais une consultation, "):
        assert send(prefix+CHEST,kind="diagnosis")["state"]=="emergency"
    for text in ("J'ai de la fievre","Je tousse depuis 3 jours"):
        assert send(text,kind="question")["state"]=="in_progress"
    for phrase in ("Je voudrais annuler mon rendez-vous", "Je ne veux pas de rendez-vous",
                   "Je voudrais déplacer ma consultation"):
        send(phrase+" en cardiologie demain à 13h30 au nom de Test Gamma, contact gamma@example.invalid.",
             kind="clarification")
    print("Priorité, variantes et refus OK")
    conversations()
    availability()
    trace()


if __name__ == "__main__":
    run()
