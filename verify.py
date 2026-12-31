"""Rebuilds every document and answer key, scores the 70 recorded runs again and prints the results table.
No model, no key, no dependencies.   python verify.py"""
import collections, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT / "bench"))
from match import score

NAMES = dict(H="invoices", S="stock messages", P="customer records", C="claims", M="diaries")
NAMES["5"] = "invoices, easy"
FACTS = ("owner", "due", "budget", "moves")


def right(found, truth):
    """claims: cause and refund must both match. diaries: four answers each."""
    n = 0
    for e in truth["errors"]:
        f = next((f for f in found if f.get("claim", f.get("project")) == e.get("claim", e.get("project"))), None)
        if f and "claim" in e: n += f["cause"] == e["cause"] and abs(f["refund"] - e["refund"]) < .011
        elif f: n += sum(f[k] == e[k] for k in FACTS)
    return n


jobs = [subprocess.Popen([sys.executable, str(ROOT / "bench" / f"{g}.py")], stdout=subprocess.DEVNULL)
        for g in ("generate", "generate_hard", "tasks", "claims", "diaries")]
if any([j.wait() for j in jobs]): sys.exit("A generator failed.")

runs = [json.loads(p.read_text(encoding="utf8")) for p in sorted((ROOT / "runs").glob("*.json"))]
bad, table = [], collections.defaultdict(lambda: collections.defaultdict(list))
for r in runs:
    truth = json.loads((ROOT / "bench" / "data" / r["batch"] / "truth.json").read_text(encoding="utf8"))
    if r["batch"][0] in "CM": same = right(r["findings"], truth) == r["score"]["found"]
    else: same = score(r["findings"], truth) == r["score"]
    if not same: bad.append(f"{r['run']}: score differs")
    if abs(sum(c["cost"] or 0 for c in r["calls"]) - r["cost"]) > 1e-5: bad.append(f"{r['run']}: cost differs")
    s = r["score"]; note = " (first prompt)" if r.get("first_prompt") else " (stopped by the spending cap)" if r.get("stopped") else ""
    table[r["batch"]][r["setup"]].append(f"{s['found']}/{s['planted']}" + (f" +{s['false_alarms']} false" if s["false_alarms"] else "") + f", ${r['cost']:.2f}, {r['seconds']:.0f} s{note}")

print("| Batch | Code in charge | One agent | One agent, repeated | Team |\n|---|---|---|---|---|")
for b in sorted(table, key=lambda b: ("5HSPCM".index(b[0]), int(b.strip("HSPCMAB")), b)):
    print(f"| {b}: {b.strip('HSPCMAB')} {NAMES[b[0]]} | " + " | ".join("<br>".join(table[b][s]) or "not run" for s in ("K", "O1", "O2", "T")) + " |")
print(f"\n{len(runs)} runs, ${sum(r['cost'] for r in runs):.2f} at list prices.", "All scores and costs match." if not bad else "\n".join(bad))
sys.exit(bool(bad))
