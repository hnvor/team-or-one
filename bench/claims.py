"""Late-delivery claims: each claim is a small investigation across several files. Usage: python claims.py -> data/C6A, C20A, C60A (and B)
The answer key comes from the generator; solve() works it out again from the written files alone, and both must agree."""
import datetime as dt, json, pathlib, random, re

HERE = pathlib.Path(__file__).parent
A = ["Alder", "Bluegate", "Corvin", "Dunmore", "Eastfold", "Farrow", "Gilt", "Harbor", "Inkwell", "Juniper", "Kestrel", "Lowland", "Maple", "Northgate", "Opal", "Pinecrest", "Quarry", "Redfern", "Silverton", "Tamsin"]
B = ["Foods", "Dental", "Print", "Homes", "Bikes", "Vets", "Hotels", "Bakery"]
REGIONS = ["Coast", "Hills", "Lakes", "Plains", "Border"]
day = lambda s: dt.date.fromisoformat(s)
plus = lambda d, n: d + dt.timedelta(days=n)
FILL = ["Invoices are payable within 30 days of receipt. Late payment carries statutory interest, and disputed sums may be withheld until the dispute is settled in writing.",
        "Goods remain the property of the supplier until paid in full. The customer stores them separately and insures them against fire, water and theft at its own expense.",
        "Packaging is returnable where marked. Pallets not returned within 60 days are charged at the price in the current list, which the supplier may update once a year.",
        "Complaints about visible damage are made on the delivery note. Hidden damage is reported within seven days, with photographs, to the service desk.",
        "Either party may end this agreement with three months' notice to the end of a quarter. Open orders are completed under the terms in force when they were placed.",
        "Each party keeps the other's prices, volumes and customer names confidential during the agreement and for two years after it ends.",
        "Changes to this agreement are valid only in writing. If one clause proves invalid, the others stay in force and the parties replace it with the closest valid one.",
        "The customer names one contact for orders and one for receiving. Receiving hours are 08:00 to 16:00 on working days unless agreed otherwise for a single delivery."]
TALK = ["Asked about the new catalogue. Sent the PDF and the price list for the winter range, they will come back with a selection by email.",
        "Complained that the hold music is too loud. Passed on to the phone provider. Otherwise satisfied with the last three deliveries.",
        "Wanted a copy of an old invoice for the auditor. Found it in the archive and mailed it the same afternoon, contact confirmed receipt.",
        "Discussed whether pallets can be collected on Fridays. The depot says yes if announced the day before. Contact will tell the warehouse team.",
        "Contact is on holiday for two weeks, a colleague takes over. Noted the direct number in the address book and informed accounting.",
        "Asked for samples of the recycled packaging. Two boxes go out with the next regular order, free of charge, no need for a separate note.",
        "General chat about volumes next year. They expect slightly more in spring, nothing firm. Follow up in January with a proposal.",
        "Question about the VAT number on the last invoice. It was correct, they had an old one on file. Closed."]


def settle(f):
    """facts -> (cause, refund)"""
    end = f["delivered"]; late = 0; d = plus(f["due"], 1)
    while d <= end:
        if not any(a <= d <= b for a, b in f["closures"]) and not (f["absent"] and d > f["absent"]): late += 1
        d = plus(d, 1)
    if late <= f["grace"]: return "none", 0
    refund = min(late * f["rate"] * f["value"] / 100, f["cap"] * f["value"] / 100)
    return ("warehouse" if f["left"] > f["ship_by"] else "carrier"), round(refund, 2)


def build(n, seed):
    rng = random.Random(seed); files = {}; truth = []
    names = [f"{a} {b}" for a in A for b in B]; rng.shuffle(names)
    notices = []
    for r in REGIONS:
        for k in range(5):
            a = plus(dt.date(2026, 9, 1), k * 18 + rng.randrange(12)); notices.append((r, a, plus(a, rng.randint(0, 3)), rng.choice(["storm", "road closure", "strike at the regional depot", "flooding"])))
    rng.shuffle(notices)
    files["notices.txt"] = "Official closures. Both dates are included.\n\n" + "\n".join(f"{r}: no deliveries from {a} to {b} ({w})." for r, a, b, w in notices)
    orders, scans, used = [], [], set()
    def number(p):
        while (x := f"{p}-{rng.randrange(10000, 99999)}") in used: pass
        used.add(x); return x
    def order(cid):
        placed = plus(dt.date(2026, 9, 1), rng.randrange(75)); ship = plus(placed, rng.randint(3, 6)); due = plus(ship, rng.randint(3, 6))
        o = dict(no=number("OR"), placed=placed, cid=cid, region=rng.choice(REGIONS), value=rng.randrange(10, 90) * 200, ship_by=ship, promised=due, sh=number("SH")); orders.append(o); return o
    def track(o, left, delivered, absent=None):
        ev = [(left, "left warehouse"), (plus(left, 1), f"sorted at hub {rng.choice('ABCD')}")]
        d = plus(left, 2)
        while d < delivered: 
            if rng.random() < .5 and d != absent: ev.append((d, rng.choice(["in transit", "held at depot, no reason given", "loaded on vehicle", "attempt failed, vehicle broke down"])))
            d = plus(d, 1)
        if absent: ev.append((absent, "attempt failed, nobody at the address"))
        ev.append((delivered, "delivered"))
        for d, t in ev: scans.append((d, f"{rng.randint(6, 18):02d}:{rng.randrange(60):02d}", o["sh"], t))
    for i in range(140):                                 # other customers' traffic
        o = order(f"C{900 + rng.randrange(60)}"); l = plus(o["ship_by"], rng.randint(-2, 1)); track(o, l, plus(l, rng.randint(2, 6)))
    for i in range(1, n + 1):
        cid, name = f"C{100 + i}", names[i - 1]; mine = [order(cid) for _ in range(4)]
        while len({o["placed"] for o in mine}) < 4:       # a claim may name its order by date only, so dates must differ
            for o in mine: orders.remove(o)
            mine = [order(cid) for _ in range(4)]
        o = mine[1]
        for x in mine:
            if x is not o: track(x, x["ship_by"], plus(x["promised"], rng.randint(-1, 1)))
        rate, grace, cap = rng.choice([.5, 1, 1.5, 2]), rng.randint(0, 3), rng.choice([5, 8, 10, 12]); terms = dict(rate=rate, grace=grace, cap=cap); add = ""
        if rng.random() < .5:
            start = plus(o["placed"], rng.choice([-20, -6, 0, 5, 15])); what = rng.choice(["rate", "grace", "cap"]); new = {"rate": rate + 1, "grace": grace + 2, "cap": cap + 3}[what]
            add = f"\n\nADDENDUM\nFor orders placed on or after {start}: " + {"rate": f"the daily rate is {new}% of the order value", "grace": f"the grace period is {new} days", "cap": f"the cap is {new}% of the order value"}[what] + ". All other terms stay as they are."
            if o["placed"] >= start: terms[what] = new
        cl = rng.sample(FILL, 8); cl.insert(rng.randrange(2, 7), f"Late delivery. If a delivery is late, the customer receives {rate}% of the order value for each late day. There is a grace period of {grace} days. The total is capped at {cap}% of the order value.")
        files[f"customers/{cid}.txt"] = f"SUPPLY AGREEMENT\nCustomer: {name} (fictional), customer id {cid}\n\n" + "\n\n".join(f"{k}. {t}" for k, t in enumerate(cl, 1)) + add
        due = o["promised"]; log = [(plus(dt.date(2026, 8, 20), rng.randrange(100)), t) for t in rng.sample(TALK, 8)]
        for x in rng.sample([x for x in mine if x is not o], 2): log.append((plus(x["placed"], 1), f"Order {x['no']}: asked for delivery on {plus(x['promised'], 4)} instead. Agreed, planning informed."))
        r = rng.random(); first = plus(o["placed"], 1)
        if r < .45: due = plus(due, rng.randint(1, 4)); log.append((first, f"Order {o['no']}: customer wants it later, new delivery date {due}. Agreed and confirmed."))
        if r < .15: due = plus(due, rng.randint(-1, 2)); log.append((plus(first, 1), f"Order {o['no']} again: date moved once more, now {due}. Agreed with planning."))
        if .35 < r < .7: log.append((plus(first, 2), f"Order {o['no']}: asked whether {plus(due, 5)} would also be possible. " + rng.choice(["Declined, no vehicle that day.", "Will ask planning. No answer yet."])))
        files[f"calls/{cid}.txt"] = f"Call notes, {name} ({cid})\n\n" + "\n\n".join(f"{d}  {t}" for d, t in sorted(log, key=lambda x: x[0]))
        left = plus(o["ship_by"], rng.choice([-1, 0, 0, 1, 2, 3])); delivered = max(plus(due, rng.randint(1, 9)), plus(left, 3)); absent = None
        if rng.random() < .25: absent = plus(delivered, -rng.randint(1, min(3, (delivered - left).days - 1)))
        track(o, left, delivered, absent)
        facts = dict(due=due, delivered=delivered, absent=absent, left=left, ship_by=o["ship_by"], value=o["value"], closures=[(a, b) for g, a, b, _ in notices if g == o["region"]], **terms)
        cause, refund = settle(facts); c = f"CL-{i:03d}"; truth.append(dict(claim=c, cause=cause, refund=refund))
        ref = f"our order {o['no']}" if rng.random() < .75 else f"the order we placed on {o['placed']}"
        files[f"claims/{c}.txt"] = f"Claim {c}\nFrom: {name}, customer id {cid}\n\nDear team,\n{ref[0].upper() + ref[1:]} came far too late, by our count {(delivered - o['promised']).days + rng.randint(0, 3)} days. We expect the full compensation under our contract, which should be about EUR {round(o['value'] * .15)}. Please confirm.\n\nKind regards,\nPurchasing, {name}"
    orders.sort(key=lambda o: (o["placed"], o["no"]))
    for m in (9, 10, 11): files[f"orders/2026-{m:02d}.csv"] = "order,order_date,customer,region,value_eur,ship_by,promised,shipment\n" + "\n".join(f"{o['no']},{o['placed']},{o['cid']},{o['region']},{o['value']},{o['ship_by']},{o['promised']},{o['sh']}" for o in orders if o["placed"].month == m)
    weeks = {}
    for d, h, s, t in sorted(scans): weeks.setdefault(d.isocalendar()[1], []).append(f"{d} {h} {s} {t}")
    for w, l in weeks.items(): files[f"tracking/week-{w}.log"] = "\n".join(l)
    return files, truth


def solve(files):
    """reads only the text files, as an agent would"""
    out = []; rows = [dict(zip(files["orders/2026-09.csv"].split("\n")[0].split(","), l.split(","))) for f in files if f.startswith("orders/") for l in files[f].split("\n")[1:]]
    track = [l for f in files if f.startswith("tracking/") for l in files[f].split("\n")]
    shut = re.findall(r"(\w+): no deliveries from (\S+) to (\S+) ", files["notices.txt"])
    for f in sorted(x for x in files if x.startswith("claims/")):
        t = files[f]; cid = re.search(r"customer id (C\d+)", t)[1]; m = re.search(r"OR-\d+", t); p = re.search(r"placed on (\S+)", t)
        o = next(r for r in rows if r["customer"] == cid and (r["order"] == m[0] if m else r["order_date"] == p[1]))
        c = files[f"customers/{cid}.txt"]; rate, grace, cap = map(float, re.search(r"receives ([\d.]+)%.*?period of (\d+) days.*?capped at (\d+)%", c).groups())
        if (a := re.search(r"on or after (\S+): the (daily rate|grace period|cap) is ([\d.]+)", c)) and o["order_date"] >= a[1]:
            v = float(a[3]); rate, grace, cap = (v, grace, cap) if a[2] == "daily rate" else (rate, v, cap) if a[2] == "grace period" else (rate, grace, v)
        due = o["promised"]
        for note in files[f"calls/{cid}.txt"].split("\n\n"):
            if o["order"] in note and (a := re.search(r"(?:new delivery date|now) (\d{4}-\d\d-\d\d)\. Agreed", note)): due = a[1]
        mine = [l.split(" ", 3) for l in track if o["shipment"] in l]; at = lambda s: next((day(l[0]) for l in mine if l[3] == s), None)
        cause, refund = settle(dict(due=day(due), delivered=at("delivered"), absent=at("attempt failed, nobody at the address"), left=at("left warehouse"), ship_by=day(o["ship_by"]), value=float(o["value_eur"]), rate=rate, grace=grace, cap=cap, closures=[(day(a), day(b)) for r, a, b in shut if r == o["region"]]))
        out.append(dict(claim=re.search(r"CL-\d+", t)[0], cause=cause, refund=refund))
    return out


if __name__ == "__main__":
    for n in (6, 20, 60):
        for i in (1, 2):
            files, truth = build(n, 40000 + n * 10 + i); b = f"C{n}{'AB'[i - 1]}"; assert solve(files) == truth, (b, [x for x in zip(solve(files), truth) if x[0] != x[1]][:3])
            out = HERE / "data" / b; out.mkdir(parents=True, exist_ok=True)
            for name, x in (("files", files), ("truth", dict(batch=b, size=n, errors=truth, traps=[]))): (out / f"{name}.json").write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
            print(b, len(files), "files,", sum(map(len, files.values())), "characters, causes", {c: sum(t["cause"] == c for t in truth) for c in ("carrier", "warehouse", "none")})
