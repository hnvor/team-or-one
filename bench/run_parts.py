"""Claims (C) and project diaries (M): agents look things up in files themselves (Read, Grep, Glob). Every tool call is saved.
  python run_parts.py --batch C6A --setups O1,T,O2,K --cap 5 --auth subscription
K  = a script gives every claim to its own fresh agent. No leader, no checker.
O1 = one agent settles all claims.
T  = a leader makes each worker responsible for a group of claims, a checker reviews, the leader reports.
O2 = O1 as many times as T's money buys (all at once), most common answer per claim. Skipped if it buys only one."""
import argparse, collections, concurrent.futures as cf, datetime as dt, json, math, os, pathlib, re, shutil, subprocess, tempfile, threading, time, uuid
HERE = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("--batch", required=True); ap.add_argument("--setups", default="K,O1,T,O2"); ap.add_argument("--cap", type=float, required=True); ap.add_argument("--auth", choices=["key", "subscription", "fake"], required=True)
ap.add_argument("--out", default="runs"); ap.add_argument("--model", default="sonnet"); ap.add_argument("--effort", default="medium"); ap.add_argument("--parallel", type=int, default=8)
A = ap.parse_args()
FILES, TRUTH = (json.loads((HERE / "data" / A.batch / f"{n}.json").read_text(encoding="utf8")) for n in ("files", "truth"))
ROOT = pathlib.Path(tempfile.mkdtemp(prefix="claims-"))   # holds only the case files, never the answer key
for f, t in FILES.items(): (ROOT / f).parent.mkdir(exist_ok=True); (ROOT / f).write_text(t, encoding="utf8", newline="\n")
M = A.batch[0] == "M"                                    # M: project diaries, C: claims
RULES = (HERE / ("rules_diaries.md" if M else "rules_claims.md")).read_text(encoding="utf8")
ID, THING, PER = ("project", "project", 3) if M else ("claim", "claim", 5)
CLAIMS = [e[ID] for e in TRUTH["errors"]]
HEAD = {c: "one diary, about 40,000 tokens" if M else re.search(r"From: (.*)", FILES[f"claims/{c}.txt"])[1] for c in CLAIMS}
ONE = '{"project": "...", "owner": "...", "due": "2027-01-31", "budget": 0, "moves": 0}' if M else '{"claim": "CL-001", "cause": "none", "refund": 0.00}'
ANSWER = 'When you are done, answer with one JSON object and nothing else: {"%ss": [' % ID + ONE + ', ...]}'
spent, lock = 0.0, threading.Lock()
hide = lambda s: re.sub(r"[A-Za-z]:[^\"'\s]*?" + re.escape(ROOT.name) + r"[\\/]*", "", s)   # no local paths in the log

class Run:
    def __init__(self, setup): self.id, self.t0, self.calls, self.setup = uuid.uuid4().hex[:8], time.time(), [], setup
    def ask(self, step, prompt, fake, tools=True, role=""):
        global spent
        system = f"Run {self.id}.\n{RULES}{role}"; start = time.time() - self.t0; used = []; res = {}
        if A.auth == "fake": time.sleep(.02); res = dict(result=json.dumps(fake), total_cost_usd=.01 * (1 + len(prompt) / 5000), num_turns=1, modelUsage={})
        else:
            cmd = [shutil.which("claude"), "-p", "--output-format", "stream-json", "--verbose", "--model", A.model, "--effort", A.effort, "--tools", "Read,Grep,Glob" if tools else "", "--system-prompt", system,
                   "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence", "--restricted", "--max-budget-usd", f"{max(.05, A.cap - spent):.2f}", "--bare" if A.auth == "key" else "--safe-mode"]
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf8", cwd=ROOT)
            stop = threading.Timer(3000, p.kill); stop.start(); p.stdin.write(prompt); p.stdin.close()
            for line in p.stdout:
                try: e = json.loads(line)
                except ValueError: continue
                if e.get("type") == "assistant":
                    for b in e["message"]["content"]:
                        if b.get("type") == "tool_use": used.append(dict(at=round(time.time() - self.t0, 1), tool=b["name"], input=hide(json.dumps(b["input"], ensure_ascii=False).replace("\\\\", "/"))))
                if e.get("type") == "system" and e.get("subtype") == "compact_boundary": used.append(dict(at=round(time.time() - self.t0, 1), tool="memory compacted", input=""))
                if e.get("type") == "result": res = e
            p.wait(); stop.cancel()
        text, data = hide(res.get("result") or ""), None
        try: data = json.loads(re.search(r"\{.*\}", text, re.S).group())
        except Exception: pass
        c = dict(step=step, start=round(start, 2), end=round(time.time() - self.t0, 2), cost=res.get("total_cost_usd"), turns=res.get("num_turns"), error="no result" if not res else (res.get("subtype") or "error") if res.get("is_error") else None if data is not None else "answer is not JSON",
                 models=res.get("modelUsage"), api_ms=res.get("duration_api_ms"), tools=used, denied=len(res.get("permission_denials") or []), system=system, prompt=prompt, answer=text)
        with lock: self.calls.append(c); spent += c["cost"] or 0
        return data if not c["error"] else None

def clean(fs):
    out = {}
    for f in fs or []:
        try:
            if M: out[str(f["project"])] = dict(project=str(f["project"]), owner=str(f["owner"]).strip(), due=str(f["due"]), budget=int(f["budget"]), moves=int(f["moves"])); continue
            out[str(f["claim"])] = dict(claim=str(f["claim"]), cause=str(f["cause"]).lower(), refund=round(float(f["refund"]), 2))
        except Exception: pass
    return out
right = {e[ID]: e for e in TRUTH["errors"]}
FACTS = ["owner", "due", "budget", "moves"] if M else ["settled"]          # a diary has four answers, a claim one
def ok(fs):
    """the answers that are right, as 'item' or 'item: fact'"""
    if M: return {f"{c}: {k}" for c, f in (fs or {}).items() if c in right for k in FACTS if f[k] == right[c][k]}
    return {c for c, f in (fs or {}).items() if c in right and f["cause"] == right[c]["cause"] and abs(f["refund"] - right[c]["refund"]) < .011}
ALL = {f"{c}: {k}" for c in CLAIMS for k in FACTS} if M else set(CLAIMS)
got = lambda d: clean(d.get(ID + "s")) if d else None
truth_for = lambda cs: {ID + "s": [e for e in TRUTH["errors"] if e[ID] in cs]}
settle_all = (f"Work out the state of every project in projects/, {len(CLAIMS)} in all: {', '.join(CLAIMS)}.\n" if M else "Settle every claim in claims/ (" + f"{CLAIMS[0]} to {CLAIMS[-1]}, {len(CLAIMS)} in all).\n") + ANSWER

def k(run, pool):
    parts = list(pool.map(lambda c: got(run.ask(f"{ID} {c}", (f"Work out the state of the project {c}.\n" if M else f"Settle claim {c}.\n") + ANSWER, truth_for([c]))), CLAIMS)); return {c: f for p in parts for c, f in (p or {}).items()}
def o1(run, pool): return got(run.ask(f"all {ID}s", settle_all, truth_for(CLAIMS)))
def o2(run, pool, n):
    ps = list(pool.map(lambda i: got(run.ask(f"pass {i}", settle_all, truth_for(CLAIMS))), range(1, n + 1))); out = {}
    for c in CLAIMS:
        v = [json.dumps(f) for p in ps if p and (f := p.get(c))]
        if v: out[c] = json.loads(collections.Counter(v).most_common(1)[0][0])
    return out or None
def team(run, pool):
    n = max(2, math.ceil(len(CLAIMS) / PER)); lead = f"\nYou lead a team of {n} workers and one checker. "
    plan = run.ask("leader: split the work", f"Make each of your {n} workers responsible for a part of these {ID}s. They can open all files themselves. You may give each a short note.\n" + 'Answer with one JSON object and nothing else: {"workers": [["%s", ...], ...], "notes"' % ("project name" if M else "CL-001") + ': ["note for worker 1", ...]}\n\n' + "\n".join(f"{c}: {HEAD[c]}" for c in CLAIMS),
                   dict(workers=[CLAIMS[i::n] for i in range(n)], notes=[]), tools=False, role=lead)
    if not plan: return None
    share = [[c for c in w if c in right] for w in plan["workers"][:n]]; notes = plan.get("notes") or []
    res = list(pool.map(lambda i: got(run.ask(f"worker {i + 1}", f"You are one worker in a team. You alone are responsible for these {ID}s: {', '.join(share[i])}." + (f"\nThe leader's note to you: {notes[i]}" if i < len(notes) else "") + "\n" + ANSWER, truth_for(share[i]))), range(len(share))))
    listed = {c: dict(f, worker=i + 1) for i, r in enumerate(res) for c, f in (r or {}).items()}; missing = [c for c in CLAIMS if c not in listed]
    rows = "\n".join(json.dumps(f) for f in listed.values()) + (f"\nNo answer for: {', '.join(missing)}" if missing else "")
    chk = run.ask("checker", "You are the checker in a team. The workers " + ("worked out the projects" if M else "settled the claims") + " as listed below. Look for answers that may be wrong or missing. Open files wherever you judge it worthwhile; you need not redo everything.\n" + 'When you are done, answer with one JSON object and nothing else, listing only the ' + ID + 's you change or add: {"changes": [' + ONE + "]}\n\n" + rows, dict(changes=[]))
    changes = clean((chk or {}).get("changes"))
    final = got(run.ask("leader: final list", "Your workers and your checker have finished. Write the final list of all " + ID + "s.\n" + ANSWER + "\n\nWorkers' answers:\n" + rows + "\n\nChecker's changes:\n" + (json.dumps(list(changes.values())) if chk else "checker: no usable answer"), {ID + "s": list({**listed, **changes}.values())}, tools=False, role=lead))
    run.relay = dict(workers=n, shares=share, listed=list(listed.values()), changes=list(changes.values()))
    run.lost = sorted((ok(listed) | ok(changes)) - ok(final)); return final

out = HERE / A.out; out.mkdir(exist_ok=True); cost = {}
for s in sorted(A.setups.split(","), key=["O1", "T", "K", "O2"].index):
    if spent >= A.cap: raise SystemExit(f"STOP: spent ${spent:.2f}, cap ${A.cap}")
    args = ()
    if s == "O2":
        for q in ("O1", "T"): cost[q] = json.loads(max((HERE / A.out).glob(f"{A.batch}-{q}-*.json"), key=os.path.getmtime).read_text(encoding="utf8"))["cost"]
        n = math.floor(cost["T"] / cost["O1"])
        if n < 2: print(A.batch, f"O2 skipped: the team's ${cost['T']:.2f} buys {cost['T'] / cost['O1']:.2f} single-agent passes"); continue
        args = (n,)
    run = Run(s)
    with cf.ThreadPoolExecutor(A.parallel) as pool:
        final = dict(K=k, O1=o1, O2=o2, T=team)[s](run, pool, *args)
    secs = round(time.time() - run.t0, 2); good = ok(final); money = sum(c["cost"] or 0 for c in run.calls)
    rec = dict(run=run.id, batch=A.batch, size=len(CLAIMS), setup=s, auth=A.auth, model=A.model, effort=A.effort, parallel=A.parallel, started=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), seconds=secs, cost=round(money, 6), failed=not final,
               score=dict(planted=len(ALL), found=len(good), false_alarms=0, wrong=sorted(ALL - good)), findings=list((final or {}).values()), calls=sorted(run.calls, key=lambda c: c["start"]))
    if s == "T": rec["relay"], rec["lost_between_agents"] = getattr(run, "relay", None), getattr(run, "lost", [])
    (out / f"{A.batch}-{s}-{run.id}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
    print(A.batch, s, f"{len(good)}/{len(ALL)} ${money:.3f} {secs:.0f}s, {len(run.calls)} calls, {sum(c['turns'] or 0 for c in run.calls)} turns, {sum(len(c['tools']) for c in run.calls)} lookups", [c["error"] for c in run.calls if c["error"]], "denied", sum(c.get("denied", 0) for c in run.calls), "wrong", rec["score"]["wrong"][:8], "lost", rec.get("lost_between_agents", ""), flush=True)
shutil.rmtree(ROOT, ignore_errors=True)
