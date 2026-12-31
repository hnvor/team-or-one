"""Plain code: compares already-extracted documents, and scores any list of findings against the answer key."""

def compare(docs):
    """docs: [{kind, fields}] -> findings. No model involved."""
    orders = {d["fields"]["number"]: d["fields"] for d in docs if d["kind"] == "order"}
    got, out, seen = {}, [], {}
    for r in (d["fields"] for d in docs if d["kind"] == "receipt"):
        for l in r["lines"]: got.setdefault((r["order"], l["sku"]), []).append(l)
    new = {(d["fields"]["order"], d["fields"]["sku"]): d["fields"]["price"] for d in docs if d["kind"] == "amendment"}
    so_far = {}                                          # pieces already billed per order and SKU, by invoice date
    pcs = lambda l, pack: l["qty"] * (pack if l["unit"] == "box" else 1)
    for v in sorted((d["fields"] for d in docs if d["kind"] == "invoice"), key=lambda v: v["date"]):
        add = lambda line, t, amount: out.append(dict(invoice=v["number"], line=line, type=t, amount=round(amount, 2)))
        net = sum(l["qty"] * l["price"] for l in v["lines"])
        o = orders.get(v["order"])
        if not o: add(0, "no_order", net); continue
        same = (v["order"], tuple(sorted((l["sku"], l["qty"], l["unit"], l["price"]) for l in v["lines"])))
        if same in seen: add(0, "duplicate", net); continue
        seen[same] = 1
        if v["vat"] != o["vat"]: add(0, "tax", net * (v["vat"] - o["vat"]) / 100)
        for l in v["lines"]:
            ol = next((x for x in o["lines"] if x["sku"] == l["sku"]), None)
            if not ol: add(l["line"], "wrong_item", l["qty"] * l["price"]); continue
            agreed = new.get((v["order"], ol["sku"]), ol["price"]) * (100 - o["discount"]) / 100
            piece = agreed / (ol["pack"] if ol["unit"] == "box" else 1)
            right = piece * (ol["pack"] if l["unit"] == "box" else 1)
            near = lambda a, b: abs(a - b) <= b * .01 + .0051
            per = ol["pack"] if l["unit"] == "box" else 1
            before, ordered = so_far.get((v["order"], l["sku"]), 0), pcs(ol, ol["pack"])
            billed = so_far[v["order"], l["sku"]] = before + pcs(l, ol["pack"])
            received = sum(pcs(x, ol["pack"]) for x in got.get((v["order"], l["sku"]), []))
            if l["unit"] != ol["unit"] and near(l["price"], agreed): add(l["line"], "unit", l["qty"] * (l["price"] - right))
            elif not near(l["price"], right): add(l["line"], "price", l["qty"] * (l["price"] - right))
            elif billed > ordered: add(l["line"], "quantity", (billed - max(ordered, before)) / per * l["price"])
            elif billed > received: add(l["line"], "partial_delivery", (billed - max(received, before)) / per * l["price"])
    return out

def key(f):
    """What must agree for an answer to count: invoice+line+type, or item+place+quantity, or the pair of records."""
    if "invoice" in f: return (str(f["invoice"]), int(f["line"]), f["type"])
    if "item" in f: return (str(f["item"]).lower().strip(), str(f["place"]).title(), int(f["qty"]))
    return tuple(sorted((str(f["a"]), str(f["b"]))))

def score(found, truth):
    want, have = {key(e): e for e in truth["errors"]}, {key(f) for f in found}
    tp = len(want.keys() & have)
    p, r = tp / len(have) if have else 0.0, tp / len(want)
    return dict(planted=len(want), found=tp, false_alarms=len(have) - tp, precision=round(p, 4), recall=round(r, 4),
                f1=round(2 * p * r / (p + r), 4) if tp else 0.0, missed_eur=round(sum(e.get("amount", 0) for k, e in want.items() if k not in have), 2))
