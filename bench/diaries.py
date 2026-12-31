"""Long project diaries: bulky material, one part per project, to be read in full. Usage: python diaries.py -> data/M3A, M9A, M27A"""
import datetime as dt, json, pathlib, random
HERE = pathlib.Path(__file__).parent
PEOPLE = ["Priya", "Tomas", "Ingrid", "Marek", "Leila", "Oskar", "Bianca", "Henrik", "Yusuf", "Clara", "Dario", "Freya", "Nils", "Ruta", "Stefan", "Vera"]
JOBS = ["Harbour Library", "Mill Street Clinic", "Eastgate Depot", "Orchard School", "Tannery Lofts", "Canal Bridge", "Fernhill Station", "Quarry Theatre", "Beacon Hall", "Saltmarsh Centre", "Weaver Court", "Pinewood Lodge", "Granary Market", "Foundry Gym",
        "Lantern Hotel", "Northquay Offices", "Maple Nursery", "Riverside Studios", "Copper House", "Hilltop Museum", "Ferry Terminal", "Walnut Arcade", "Stonebridge Farm", "Linden Archive", "Meadow Pavilion", "Cobbler Yard", "Signal Tower"]
THING = ["roof panels", "window frames", "floor tiles", "door sets", "lighting rails", "stair treads", "cable trays", "wall boards", "heating pipes", "ceiling grids", "sinks", "handrails", "paint", "insulation", "signs", "shelving"]
PLACE = ["ground floor", "north wing", "basement", "upper level", "entrance", "plant room", "back stairs", "loading bay", "meeting rooms", "courtyard side"]
MOOD = ["slow but steady", "better than last week", "a bit messy", "calm", "tense at first, fine by the end", "quick", "longer than planned"]
WHY = ["the truck had a flat tyre", "the drawing showed an old version", "two people were ill", "the supplier mixed up the labels", "rain got in overnight", "the key was with the caretaker", "nobody had told the electricians", "the lift was being serviced"]
FILL = ["{p} walked the {l} with the site crew and found {n} spots where the {t} do not sit flush. Photos are in the shared folder, and the crew will come back to it once the area is clear.",
        "The {t} arrived, {n} pieces, of which {m} were scratched. {p} spoke to the supplier, who will swap them without charge as long as we keep the packaging.",
        "Long talk about the {l}. {p} thinks the {t} should go in before the painters start, {q} would rather wait. We try it {p}'s way in one room and look at the result together.",
        "The mood was {o}. {p} brought cake. We went through the open list line by line and closed {n} small items, mostly labels, missing screws and two doors that stick.",
        "Work in the {l} stopped for half a day because {w}. {p} moved the team to the {l2} so nobody stood around, and the lost hours were made up on Thursday.",
        "{q} asked who signs off the {t}. Answer: the inspector looks at a sample, we keep the paper copy, and {p} files the scan. This was unclear before and cost us some nerves.",
        "A neighbour complained about noise before eight. {p} called back, apologised, and agreed that cutting work in the {l} starts after nine from now on.",
        "Safety round with {p}. {n} remarks, none serious: a blocked exit near the {l}, a missing cover, and a ladder that belongs in the bin. All fixed the same day.",
        "We compared two samples of {t}. The matt one hides fingerprints, the glossy one is easier to clean. {q} prefers matt, the client's people were split {m} to {n}.",
        "{p} reports that the measurements for the {l} were off by {m} centimetres because {w}. The {t} still fit, but the edge strips have to be cut again.",
        "Parking came up again. The {l} side is full by seven, so deliveries of {t} now come through the back gate. {q} puts up a sign and tells the drivers.",
        "Short one today. {p} was at the {l} all morning, {q} on the phone with the {t} people. Nothing blocked, {n} things in progress, notes to follow by email."]
def money(x): return f"{x:,}"
def nice(d, r): return r.choice([f"{d.day} {d:%B %Y}", f"{d:%B} {d.day}, {d.year}", str(d)])

def diary(name, rng):
    own, *rest = rng.sample(PEOPLE, 6); due = dt.date(2027, rng.randint(1, 9), rng.randint(1, 28)); bud = rng.randrange(60, 300) * 1000; moves = 0
    D = lambda d: nice(d, rng)
    first = [f"Kick-off for {name}. {own} takes this one on and is the person to call. The client expects the keys on {D(due)}. The board has cleared {money(bud)} euro for it."]
    weeks = {}
    real = ["due"] * rng.randint(2, 5) + ["bud"] * rng.randint(3, 6) + ["own"] * rng.randint(1, 3); fake = ["fdue"] * 3 + ["fbud"] * 3 + ["fown"] * 2 + ["other"] * 3
    ev = real + fake; rng.shuffle(ev); slots = sorted(rng.sample(range(1, 52), len(ev)))
    for w, e in zip(slots, ev):
        o = rng.choice([p for p in PEOPLE if p != own])
        if e == "due":
            due = due + dt.timedelta(days=rng.choice([-9, -5, 6, 11, 17, 24, 32])); moves += 1
            t = rng.choice([f"The client rang: they will take the building over on {D(due)}, not on the day we had. Fine with us, everybody has written it down.", f"After some back and forth we shook hands on {D(due)} for giving the place over.", f"Movers are booked for {D(due)} now, since that is when we finish and hand the keys across. The old day is off the table.",
                            f"Signed the change sheet with the client. We are done and out on {D(due)}.", f"{own} got the client to accept {D(due)} as the final day. Confirmed in writing this morning."])
        elif e == "bud":
            x = rng.choice([3, 4, 6, 7, 9, 12, 15]) * 1000; up = rng.random() < .65; bud += x if up else -x
            t = rng.choice([f"Good news from upstairs: another {money(x)} euro on top for us, signed.", f"The extra ventilation is paid for, the board put in {money(x)} euro more.", f"Finance said yes to the {money(x)} euro we were short of, so the pot grows by that much."] if up else
                           [f"We had to give {money(x)} euro back to the common pot. It hurts, but it is decided.", f"The board trimmed us by {money(x)} euro with immediate effect.", f"Since the canopy is dropped for good, {money(x)} euro were taken off what we may spend."])
        elif e == "own":
            old, own = own, o
            t = rng.choice([f"{old} moves to another site for good. From Monday {own} answers for everything here.", f"Handover talk between {old} and {own}. The folder, the phone and the headaches now belong to {own}.", f"{own} has taken the reins from {old}, who says goodbye with a box of doughnuts."])
        elif e == "fdue": z = due + dt.timedelta(days=rng.choice([-14, 10, 21])); t = rng.choice([f"The client wondered if {D(z)} would work for the keys. We said no, and they accepted that.", f"{o} floated {D(z)} as a more relaxed end date. Nobody took it up.", f"There is a rumour that we finish on {D(z)}. Not true, nothing has been agreed."])
        elif e == "fbud": x = rng.choice([5, 8, 10, 14]) * 1000; t = rng.choice([f"{own} asked for {money(x)} euro more for the facade. The board turned it down.", f"We may need another {money(x)} euro for the lift. To be raised some other time.", f"A quote for {money(x)} euro came in for new blinds. Too dear, dropped."])
        elif e == "fown": t = rng.choice([f"{own} is away for two weeks, {o} keeps an eye on things until then.", f"{o} chaired today because {own} was stuck in traffic."])
        else: j = rng.choice([j for j in JOBS if j != name]); t = rng.choice([f"Heard from {j}: {o} now runs it, and they got {money(rng.randrange(5, 20) * 1000)} euro extra. Lucky them.", f"{j} will be handed over on {D(due + dt.timedelta(days=rng.randint(-40, 40)))}, so their crane is free for us after that."])
        weeks[w] = t
    out = [f"PROJECT DIARY: {name} (fictional)"]
    for w in range(52):
        paras = []
        for _ in range(rng.randint(12, 16)):
            p, q = rng.sample(PEOPLE, 2); l, l2 = rng.sample(PLACE, 2); paras.append(rng.choice(FILL).format(p=p, q=q, l=l, l2=l2, t=rng.choice(THING), n=rng.randint(3, 40), m=rng.randint(2, 9), o=rng.choice(MOOD), w=rng.choice(WHY)))
        if w in weeks: i = rng.randrange(len(paras)); paras[i] += " " + weeks[w]
        out.append(f"Week {w + 1}, {dt.date(2026, 1, 5) + dt.timedelta(weeks=w)}\n\n" + "\n\n".join((first if w == 0 else []) + paras))
    return "\n\n".join(out), dict(project=name, owner=own, due=str(due), budget=bud, moves=moves)

if __name__ == "__main__":
    for n in (3, 9, 27):
        rng = random.Random(50000 + n); names = rng.sample(JOBS, n); files, truth = {}, []
        for x in names: t, k = diary(x, rng); files[f"projects/{x.lower().replace(' ', '-')}.txt"] = t; truth.append(k)
        out = HERE / "data" / f"M{n}A"; out.mkdir(parents=True, exist_ok=True)
        for name, x in (("files", files), ("truth", dict(batch=f"M{n}A", size=n, errors=truth, traps=[]))): (out / f"{name}.json").write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
        print(f"M{n}A", len(files), "diaries,", sum(map(len, files.values())), "characters")
