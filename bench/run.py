"""Runs setups on batches and saves every call.
  python run.py --batches 5A --setups T,O1,O2,K --cap 3 --auth subscription
  python run.py --batches 5A,5B,20A,20B,50A,50B --cap 20 --auth key      (needs ANTHROPIC_API_KEY)
  python run.py --batches 5A --cap 1 --auth fake --out runs-fake         (no model, tests the plumbing)
T always runs before O2: O2 gets the money T actually spent on the same batch."""
import argparse, collections, concurrent.futures as cf, datetime as dt, json, math, os, pathlib, re, shutil, subprocess, tempfile, time, uuid
from jobs import JOBS
from match import key, score

HERE = pathlib.Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("--batches", required=True); ap.add_argument("--setups", default="K,O1,T,O2"); ap.add_argument("--cap", type=float, required=True)
ap.add_argument("--auth", choices=["key", "subscription", "fake"], required=True); ap.add_argument("--out", default="runs")
ap.add_argument("--model", default="sonnet"); ap.add_argument("--effort", default="medium"); ap.add_argument("--parallel", type=int, default=4)
A = ap.parse_args()
if A.auth == "key" and not os.environ.get("ANTHROPIC_API_KEY"): raise SystemExit("Set ANTHROPIC_API_KEY (use a key with a spending limit).")
EMPTY = tempfile.mkdtemp(prefix="bench-")                # agents start in an empty folder with no tools
spent = 0.0


class Run:
    def __init__(self, batch, setup):
        self.id, self.t0, self.calls = uuid.uuid4().hex[:8], time.time(), []
        self.batch, self.setup = batch, setup

    def ask(self, step, role, prompt, fake):
        """One fresh process per call, so total_cost_usd is the cost of this call, not a running total."""
        system = f"Run {self.id}.\n{role}"                # unique first line: no prompt cache shared between runs
        start = time.time() - self.t0
        if A.auth == "fake":
            time.sleep(.02); res = dict(result=json.dumps(fake), total_cost_usd=.01, num_turns=1, is_error=False, modelUsage={"fake": {}})
        else:
            cmd = [shutil.which("claude"), "-p", "--output-format", "json", "--model", A.model, "--effort", A.effort, "--tools", "", "--system-prompt", system,
                   "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence", "--max-budget-usd", f"{max(.05, A.cap - spent):.2f}",
                   "--bare" if A.auth == "key" else "--safe-mode"]
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf8", cwd=EMPTY, timeout=1800)
                res = json.loads(p.stdout)
            except Exception as e: res = dict(result="", is_error=True, subtype=f"harness: {type(e).__name__}", total_cost_usd=None)
        text, data = res.get("result") or "", None
        try: data = json.loads(re.search(r"\{.*\}", text, re.S).group())
        except Exception: pass
        c = dict(step=step, start=round(start, 2), end=round(time.time() - self.t0, 2), cost=res.get("total_cost_usd"), turns=res.get("num_turns"),
                 error=res.get("subtype") or "error" if res.get("is_error") else None if data is not None else "answer is not JSON",
                 models=res.get("modelUsage"), api_ms=res.get("duration_api_ms"), system=system, prompt=prompt, answer=text)
        self.calls.append(c)
        return data if not c["error"] else None

    def cost(self): return sum(c["cost"] or 0 for c in self.calls)


def clean(fs):
    """drops malformed entries and repeats"""
    out = {}
    for f in fs or []:
        try: out[key(f)] = f
        except Exception: pass
    return list(out.values())
show = lambda docs: "\n\n".join(f'<doc id="{d["id"]}">\n{d["text"]}\n</doc>' for d in docs)
found = lambda data: clean(data.get("findings")) if data else None


def k(run, docs, pool, _):
    role, shape = J.reader, J.shape(docs)
    read = list(pool.map(lambda d: run.ask(f"read {d['id']}", role, shape + "\n\n" + show([d]), dict(kind=d["kind"], fields=d["fields"])), docs))
    run.unread = [d["id"] for d, r in zip(docs, read) if not r]
    try: return J.compare([r for r in read if r])
    except Exception as e: run.code_error = repr(e); return None

def one(run, docs, step="check everything"):
    return found(run.ask(step, RULES, J.do_all + "\n" + ANSWER + "\n\n" + show(docs), dict(findings=J.compare(docs))))

def o1(run, docs, pool, _): return one(run, docs)

def o2(run, docs, pool, team_cost):
    passes = [one(run, docs, "pass 1")]
    while run.cost():                                    # repeat passes can be cheaper (prompt cache), so re-check the money after every wave
        last = run.calls[-1]["cost"] or run.cost() / len(passes)
        more = min(A.parallel, math.floor((team_cost - run.cost()) / last + 1e-9))
        if more < 1: break
        passes += pool.map(lambda i: one(run, docs, f"pass {i}"), range(len(passes) + 1, len(passes) + more + 1))
    n = len(passes)
    votes = collections.Counter(key(f) for p in passes for f in p or [])
    run.votes = [dict(answer=list(q), votes=v, of=n) for q, v in votes.items()]
    if not any(p is not None for p in passes): return None
    return [f for f in {key(f): f for p in passes for f in p or []}.values() if votes[key(f)] > n / 2]

def team(run, docs, pool, _):
    n = J.workers(docs); ids = {d["id"]: d for d in docs}
    groups = collections.defaultdict(list)
    for d in docs: groups[J.group(d)].append(d["id"])
    fake = [sum(list(groups.values())[i::n], []) for i in range(n)]
    plan = run.ask("leader: split the work", f"{RULES}\nYou lead a team of {n} workers and one checker. You split the work; you do not check documents yourself.",
                   f"Split these documents between {n} workers. Each worker sees only the documents you give them, so keep everything a worker needs together. A document may go to several workers.\n" +
                   J.split + "\n\n" + "\n".join(map(J.head, docs)), dict(workers=fake))
    if not plan: return None
    share = [[ids[i] for i in w if i in ids] for w in plan["workers"][:n]]
    notes = plan.get("notes") or []
    run.unassigned = sorted(set(ids) - {d["id"] for w in share for d in w})
    got = list(pool.map(lambda x: found(run.ask(f"worker {x[0]}", RULES, J.do_share + (f"\nThe leader's note to you: {notes[x[0] - 1]}" if x[0] <= len(notes) else "") + "\n" + ANSWER + "\n\n" + show(x[1]),
                                                dict(findings=J.compare(x[1])))), enumerate(share, 1)))
    listed = [dict(id=f"F{j}", worker=w, **{q: f[q] for q in f if q != "id"}) for j, (w, f) in enumerate([(w, f) for w, g in enumerate(got, 1) for f in g or []], 1)]
    silent = [f"worker {w}: no usable answer" for w, g in enumerate(got, 1) if g is None]
    chk = run.ask("checker", RULES, "You are the checker in a team. Workers each saw only part of the documents and reported the findings below. Verify every finding against the documents and look for what the workers missed.\n"
                  'Answer with one JSON object and nothing else: {"confirmed": ["F1"], "rejected": [{"id": "F2", "reason": "..."}], "added": [' + FINDING + "]}\n\nFindings:\n" + "\n".join(map(json.dumps, listed)) +
                  "\n" + "\n".join(silent) + "\n\n" + show(docs), dict(confirmed=[f["id"] for f in listed], rejected=[], added=[]))
    final = found(run.ask("leader: final list", f"{RULES}\nYou lead a team of {n} workers and one checker.", "Your workers and your checker have finished. Write the final list of " + J.things + " for the owner.\n" + ANSWER +
                          "\n\nWorkers' findings:\n" + "\n".join(map(json.dumps, listed)) + "\n" + "\n".join(silent) + "\n\nChecker's report:\n" + (json.dumps(chk) if chk else "checker: no usable answer"),
                          dict(findings=listed)))
    added = clean((chk or {}).get("added"))
    run.relay = dict(workers=n, shares=[[d["id"] for d in w] for w in share], listed=listed, silent=silent, rejected=(chk or {}).get("rejected", []), added=added)
    return final

SETUPS = dict(K=k, O1=o1, O2=o2, T=team)
out = HERE / A.out; out.mkdir(exist_ok=True)
for batch in A.batches.split(","):
    J = JOBS[batch[0] if batch[0] in JOBS else "5"]
    RULES = (HERE / J.rules).read_text(encoding="utf8"); FINDING = J.finding
    ANSWER = "Answer with one JSON object and nothing else: " + '{"findings": [' + FINDING + ", ...]}"
    docs, truth = (json.loads((HERE / "data" / batch / f"{n}.json").read_text(encoding="utf8")) for n in ("docs", "truth"))
    team_cost = None
    for s in sorted(A.setups.split(","), key=["K", "O1", "T", "O2"].index):
        if spent >= A.cap: print(f"STOP: spent ${spent:.3f}, cap ${A.cap}"); raise SystemExit(1)
        if s == "O2" and team_cost is None: raise SystemExit("O2 needs T in the same command: its budget is what T spent.")
        run = Run(batch, s)
        with cf.ThreadPoolExecutor(A.parallel) as pool:
            try: final = SETUPS[s](run, docs, pool, team_cost)
            except Exception as e: final, run.code_error = None, repr(e)
        secs = round(time.time() - run.t0, 2); spent += run.cost()
        if s == "T": team_cost = run.cost()
        rec = dict(run=run.id, batch=batch, size=truth["size"], setup=s, auth=A.auth, model=A.model, effort=A.effort, parallel=A.parallel,
                   started=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), seconds=secs, cost=round(run.cost(), 6), failed=final is None,
                   score=score(final or [], truth), findings=final or [], calls=sorted(run.calls, key=lambda c: c["start"]))
        for x in ("relay", "votes", "unread", "unassigned", "code_error"):
            if hasattr(run, x): rec[x] = getattr(run, x)
        if s == "T" and hasattr(run, "relay"):
            true = {key(e) for e in truth["errors"]}; upstream = {key(f) for f in run.relay["listed"] + run.relay["added"]}
            rec["lost_between_agents"] = [list(q) for q in (true & upstream) - {key(f) for f in final or []}]
        (out / f"{batch}-{s}-{run.id}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
        print(batch, s, "FAILED" if rec["failed"] else "", rec["score"], f"${rec['cost']:.4f} {secs}s {len(run.calls)} calls", [c["error"] for c in run.calls if c["error"]], rec.get("lost_between_agents", ""), flush=True)
