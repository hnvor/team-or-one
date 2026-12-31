"""Two more jobs: a stock ledger where every step depends on earlier ones, and a customer list where any record can match any other.
Usage: python tasks.py   -> data/S50A, S200A, P100A, P400A (and B). The answer key comes from the generator, compare_* recomputes it from the documents."""
import json, pathlib, random, unicodedata

HERE = pathlib.Path(__file__).parent
PLACES = ["North", "South", "Dock", "Shop"]
ITEMS = ["desk lamp", "oak shelf", "wall hook", "door mat", "steel tray", "glass jar", "candle", "tea towel", "wicker basket", "clay pot", "picture frame", "bar stool",
         "coat rack", "bread bin", "soap dish", "table runner", "wine rack", "mirror", "bath mat", "book end", "cork board", "fruit bowl", "key box", "plant stand"]


# ---------- stock ----------
def replay(opening, events):
    """events in message order, corrections already applied. Returns stock, or None if something would go below zero."""
    s = {(o["item"], o["place"]): o["qty"] for o in opening}
    for e in events:
        k = (e["item"], e.get("place")); have = s.get(k, 0); t = e["type"]
        n = have // 2 if e.get("qty") == "half" else have if e.get("qty") == "all" else e.get("qty")
        if t == "in": s[k] = have + n
        elif t == "out": s[k] = have - n
        elif t == "move": s[k] = have - n; to = (e["item"], e["to"]); s[to] = s.get(to, 0) + n
        elif t == "count": s[k] = n
        elif t == "build":
            parts = [((p["item"], e["place"]), p["each"]) for p in e["parts"]]
            if n == "max": n = min(s.get(p, 0) // each for p, each in parts)
            for p, each in parts: s[p] = s.get(p, 0) - n * each
            s[k] = s.get(k, 0) + n
        if min(s.values()) < 0: return None
    return s

def compare_stock(docs):
    opening = [l for d in docs if d["kind"] == "opening" for l in d["fields"]["lines"]]
    log = {d["fields"]["number"]: d["fields"] for d in sorted((d for d in docs if d["kind"] == "message"), key=lambda d: d["fields"]["number"])}
    live = {n: dict(e) for n, e in log.items()}
    for n, e in log.items():
        if e["type"] == "cancel": live.pop(e["ref"], None); live.pop(n, None)
        if e["type"] == "correct": live.pop(n, None); e["ref"] in live and live[e["ref"]].update(qty=e["qty"])
    for n in live:                                       # "max" kits are stored as qty "max"
        if live[n]["type"] == "build" and live[n].get("qty") in (None, "all"): live[n]["qty"] = "max"
    s = replay(opening, [live[n] for n in sorted(live)])
    return [dict(item=i, place=p, qty=q) for (i, p), q in sorted((s or {}).items()) if q]

def stock(size, idx):
    rng = random.Random(7000 + size * 10 + idx); items = ITEMS[:max(6, size // 10)]
    opening = [dict(item=i, place=p, qty=rng.randint(20, 90)) for i in items for p in rng.sample(PLACES, 2)]
    msgs, true = [], []                                  # msgs: as printed; true: what really happened, by message number
    q = lambda n: f"{n} pcs"
    def text(e):
        i, p, n = e["item"], e.get("place"), e.get("qty"); t = e["type"]
        some = "half of the" if n == "half" else "all the" if n == "all" else str(n)
        if t == "in": return rng.choice([f"{n} {i} came in at {p}.", f"Delivery at {p}: {n} x {i}, all fine."])
        if t == "out": return rng.choice([f"Sold {some} {i} from {p}.", f"Customer picked up {some} {i} at {p}."] if n != "half" else [f"Sent out {some} {i} in {p}."])
        if t == "move": return rng.choice([f"Took {some} {i} from {p} over to {e['to']}.", f"{p} to {e['to']}: moved {some} {i}."])
        if t == "count": return f"Counted the {i} shelf in {p}: {n} pieces. Use this number."
        parts = " and ".join(f"{x['each']} {x['item']}" for x in e["parts"])
        return f"Built {'as many ' + i + ' sets as the parts allowed' if n == 'max' else str(n) + ' ' + i + ' sets'} in {p}, {parts} each. Finished sets go on the {i} shelf."
    while len(msgs) < size:
        num = len(msgs) + 1; now = replay(opening, true); e = None; r = rng.random()
        full = [k for k, v in now.items() if v >= 6]
        fixable = [m for m in msgs[-25:] if m["type"] in ("in", "out", "move") and isinstance(m.get("qty"), int) and not m.get("touched")]
        if r < .12 and fixable and num > 6:
            m = rng.choice(fixable); m["touched"] = True; old = next(x for x in true if x["number"] == m["number"])
            if rng.random() < .35: trial = [x for x in true if x is not old]; e = dict(number=num, type="cancel", ref=m["number"]); t = f"Please ignore message {m['number']}, it never happened."
            else:
                new = max(1, m["qty"] + rng.choice([-4, -3, -2, 2, 3, 5])); trial = [dict(x, qty=new) if x is old else x for x in true]
                e = dict(number=num, type="correct", ref=m["number"], qty=new); t = f"Correction to message {m['number']}: the number should have been {new}."
            if replay(opening, trial) is None: continue
            true = trial; msgs.append(dict(e, text=t)); continue
        if not full: r = .2
        if r < .32: e = dict(type="in", item=rng.choice(items), place=rng.choice(PLACES), qty=rng.randint(5, 40))
        elif r < .52: i, p = rng.choice(full); e = dict(type="out", item=i, place=p, qty=rng.choice(["half", rng.randint(2, now[i, p]), rng.randint(2, now[i, p])]))
        elif r < .74: i, p = rng.choice(full); e = dict(type="move", item=i, place=p, to=rng.choice([x for x in PLACES if x != p]), qty=rng.choice(["half", "all", rng.randint(2, now[i, p]), rng.randint(2, now[i, p])]))
        elif r < .80: e = dict(type="count", item=rng.choice(items), place=rng.choice(PLACES), qty=rng.randint(3, 40))
        else:
            c = [(p, a, b) for p in PLACES for a in items for b in items if a < b and now.get((a, p), 0) >= 6 and now.get((b, p), 0) >= 6]
            if not c: continue
            p, a, b = rng.choice(c); made = rng.choice([i for i in items if i not in (a, b)]); each = (rng.randint(1, 3), rng.randint(1, 2))
            top = min(now[a, p] // each[0], now[b, p] // each[1])
            e = dict(type="build", item=made, place=p, parts=[dict(item=a, each=each[0]), dict(item=b, each=each[1])], qty=rng.choice(["max", rng.randint(1, top)]))
        e = dict(number=num, **e)
        if replay(opening, true + [e]) is None: continue
        true.append(e); msgs.append(dict(e, text=text(e)))
    docs = [dict(kind="opening", fields=dict(lines=opening), text="Opening count\n" + "\n".join(f"{p}: " + ", ".join(f"{o['qty']} {o['item']}" for o in opening if o["place"] == p) for p in PLACES))]
    docs += [dict(kind="message", fields={k: v for k, v in m.items() if k not in ("text", "touched")}, text=f"Message {m['number']}: {m['text']}") for m in msgs]
    final = [dict(item=i, place=p, qty=n) for (i, p), n in sorted(replay(opening, true).items()) if n]
    return docs, final


# ---------- people ----------
FIRST = {"Robert": "Bob", "William": "Bill", "Elizabeth": "Liz", "Katherine": "Kate", "Michael": "Mike", "Margaret": "Maggie", "Alexander": "Alex", "Jennifer": "Jen", "Thomas": "Tom", "Andrew": "Andy",
         "Joanna": "Asia", "Nicholas": "Nick", "Susan": "Sue", "Daniel": "Dan", "Christopher": "Chris", "Rebecca": "Becky", "Samuel": "Sam", "Victoria": "Vicky", "Gregory": "Greg", "Patricia": "Pat"}
LAST = ["Müller", "Kovács", "Novák", "Andersen", "Popescu", "Lindqvist", "Ferreira", "O'Brien", "Schneider", "Dubois", "Nowak", "Horváth", "Fischer", "Petrov", "Moreau", "Jansen", "Rossi", "Keller", "Santos", "Byrne",
        "Vasile", "Ionescu", "Marchetti", "Brandt", "Hughes", "Larsen", "Weber", "Costa", "Dvořák", "Simmons", "Carver", "Whitlock"]
FIRMS = ["Alder Foods", "Bluegate Travel", "Corvin Dental", "Dunmore Print", "Eastfold Homes", "Farrow Legal", "Gilt Bakery", "Harbor Physio", "Inkwell Books", "Juniper Spa", "Kestrel Bikes", "Lowland Farm", "Maple Vets", "Northgate Gym", "Opal Opticians", "Pinecrest Hotel"]
plain = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().replace("'", "")

def near(a, b):
    """equal, or one letter changed, added, dropped or swapped with its neighbour"""
    if a == b: return True
    if abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 4: return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]
    a, b = sorted((a, b), key=len)
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))

def link(groups_of):
    return [dict(a=x, b=y) for g in groups_of for i, x in enumerate(sorted(g)) for y in sorted(g)[i + 1:]]

def compare_people(docs):
    R = [d["fields"] for d in docs]; boss = {r["id"]: r["id"] for r in R}
    full = {plain(v): plain(k) for k, v in FIRST.items()}
    def root(x):
        while boss[x] != x: x = boss[x]
        return x
    def first(r): f = plain(r.get("first") or "").strip("."); return full.get(f, f)
    def firm(r):
        w = [x for x in plain(r.get("company") or "").replace(".", "").split() if x not in ("ltd", "gmbh", "inc", "llc", "srl", "co")]; return " ".join(w)
    digits = lambda r: "".join(c for c in str(r.get("phone") or "") if c.isdigit())[-9:]
    P = [(r["id"], first(r), plain(r.get("last") or ""), digits(r), (r.get("email") or "").lower().strip(), firm(r)) for r in R]
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            names = near(a[2], b[2]) and (near(a[1], b[1]) or (min(len(a[1]), len(b[1])) == 1 and a[1][:1] == b[1][:1]))
            if names and any(x and x == y for x, y in zip(a[3:], b[3:])): boss[root(b[0])] = root(a[0])
    g = {}
    for r in R: g.setdefault(root(r["id"]), []).append(r["id"])
    return link(g.values())

def people(size, idx):
    rng = random.Random(9000 + size * 10 + idx); ids = [f"R{i:03d}" for i in range(1, size + 1)]; rng.shuffle(ids)
    recs, groups, seen = [], [], set()
    phone = lambda: f"7{rng.randrange(10, 99)}{rng.randrange(100, 999)}{rng.randrange(100, 999)}"
    def show_phone(p):
        a, b, c = p[:3], p[3:6], p[6:]
        return rng.choice([f"0{a} {b} {c}", f"+40 {a} {b} {c}", f"0{a}-{b}-{c}", f"(+40){p}", f"0040 {a}{b}{c}"])
    def typo(s): i = rng.randrange(1, len(s) - 1); return s[:i] + s[i + 1:] if rng.random() < .5 else s[:i] + s[i + 1] + s[i] + s[i + 2:]
    def put(p, use, style):
        f, l = p["first"], p["last"]
        if style == "nick": f = FIRST[f]
        if style == "initial": f = f[0] + "."
        if style == "typo": l = typo(l) if len(l) > 6 else l
        if style == "plain": l = "".join(c for c in unicodedata.normalize("NFD", l) if not unicodedata.combining(c))
        name = f"{l}, {f}" if style == "swap" or rng.random() < .15 else f"{f} {l}"
        firm = p["firm"] + rng.choice(["", " Ltd", " GmbH", " Inc."]) if "firm" in use else ""
        r = dict(id=ids.pop(), first=f, last=l, phone=p["phone"] if "phone" in use else "", email=p["email"] if "email" in use else "", company=firm)
        bits = [name, show_phone(r["phone"]) if r["phone"] else "", rng.choice([str.lower, str])(r["email"]), firm, p["city"]]
        head, rest = bits[0], [b for b in bits[1:] if b]; rng.shuffle(rest)
        recs.append(dict(kind="record", fields=r, text=f"{r['id']} | {head} | " + " | ".join(rest))); return r["id"]
    def person(first=None, last=None, **same):
        while True:
            f, l = first or rng.choice(list(FIRST)), last or rng.choice(LAST)
            firm = same.get("firm") or rng.choice(FIRMS)
            if (f[0], plain(l), firm) not in seen: break
            first = None if not last else first; firm = None
        seen.add((f[0], plain(l), firm)); n = rng.randrange(10, 99)
        return dict(first=f, last=l, firm=firm, phone=same.get("phone") or phone(), email=f"{plain(f)[:rng.randint(1, 5)]}.{plain(l)}{n}@{rng.choice(['mailbox', 'postino', 'webmail'])}.example", city=rng.choice(["Arad", "Cluj", "Brno", "Graz", "Pécs", "Lyon"]))
    ALL = ("phone", "email", "firm"); styles = ["nick", "initial", "typo", "plain", "swap", "same"]
    while len(ids) >= 3:
        r = rng.random(); p = person()
        if r < .16:                                      # a chain: 1-2 share the phone, 2-3 share the email, 1-3 share nothing
            groups.append([put(p, ("phone",), "same"), put(p, ("phone", "email"), rng.choice(["nick", "plain", "same"])), put(p, ("email", "firm"), rng.choice(["nick", "swap", "same"]))])
        elif r < .42:
            groups.append([put(p, rng.choice([ALL, ("phone", "firm"), ("email", "firm")]), "same"), put(p, rng.choice([("firm",), ("firm", "email"), ("firm", "phone")]), rng.choice(styles))])
        elif r < .54: put(p, ALL, "same"); put(person(first=p["first"], last=p["last"]), ALL, "same")          # namesakes
        elif r < .64:                                    # relatives or colleagues on one phone
            put(p, ("phone", "email"), "same"); other = rng.choice([f for f in FIRST if f[0] != p["first"][0] and plain(FIRST[f])[0] != p["first"][0].lower()]); put(person(first=other, last=p["last"], phone=p["phone"]), ("phone", "firm"), "same")
        else: put(p, rng.choice([ALL, ("phone", "firm"), ("email",), ("phone", "email")]), rng.choice(["same", "nick", "swap"]))
    while ids: put(person(), ALL, "same")
    recs.sort(key=lambda d: d["fields"]["id"])
    return recs, link(groups)


COMPARE = dict(S=compare_stock, P=compare_people)
if __name__ == "__main__":
    for tag, make, sizes in (("S", stock, (50, 200, 600)), ("P", people, (100, 400))):
        for size in sizes:
            for idx in (1, 2):
                for bump in range(0, 5000, 1000):        # skip a seed whose list has an accidental extra match under the rules
                    docs, final = make(size, idx + bump); docs = [dict(id=d["fields"]["id"] if tag == "P" else f"D{i:03d}", **d) for i, d in enumerate(docs)]
                    norm = lambda fs: sorted(json.dumps(f, sort_keys=True) for f in fs)
                    if norm(COMPARE[tag](docs)) == norm(final): break
                else: raise SystemExit(f"{tag}{size}: key and code disagree " + str(set(norm(COMPARE[tag](docs))) ^ set(norm(final))))
                b = f"{tag}{size}{'AB'[idx - 1]}"; out = HERE / "data" / b; out.mkdir(parents=True, exist_ok=True)
                for name, x in (("docs", docs), ("truth", dict(batch=b, size=size, errors=final, traps=[]))): (out / f"{name}.json").write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
                print(b, "seed", idx + bump, len(docs), "documents,", len(final), "answers,", sum(len(d["text"]) for d in docs), "characters")
