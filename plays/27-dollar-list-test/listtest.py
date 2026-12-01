#!/usr/bin/env python3
"""The $27 list test, the mock.

Usage: python3 listtest.py            (reads the recorded probe results)
       python3 listtest.py --live     (does real MX lookups; needs dnspython and real domains)

Reads rules.csv (the ICP filter, what each source costs, what the verifier
costs), two exports of the same ICP from two contact databases, and
probe_results.csv (what the MX lookup, the catch-all probe and the verifier
"returned" for each address; the mock domains are .example, so there is
nothing real to look up). Filters both lists to the ICP, normalises and
dedupes, runs the free checks, sends only the survivors to the paid verifier,
and prints one scorecard per source plus the two files you actually send
from. The real version is one n8n workflow and this script; the point is
that bounce rate becomes a number you read before the first send.
"""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
def load(name): return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))
rules = {r["rule"]: r["value"] for r in load("rules.csv")}
TITLES = re.compile(rules["icp_titles"], re.I)
EMP = (int(rules["icp_employees_min"]), int(rules["icp_employees_max"]))
COUNTRIES = set(rules["icp_countries"].split("|"))
VERIFIER = float(rules["verifier_cost_per_email"])
SOURCES = [(rules["source_a_name"], rules["source_a_file"], float(rules["source_a_cost_per_month"])),
           (rules["source_b_name"], rules["source_b_file"], float(rules["source_b_cost_per_month"])) ]
LIVE = "--live" in sys.argv
EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")

def normalise(e):
    e = e.strip().lower()
    local, _, dom = e.partition("@")
    local = local.split("+")[0]            # strip plus tags
    return f"{local}@{dom}"

def in_icp(r):
    return bool(TITLES.search(r["title"])) and EMP[0] <= int(r["employees"]) <= EMP[1] and r["country"] in COUNTRIES

# 1. Load, filter to the ICP, normalise. Keep where each address came from.
rows = {}      # email -> record
origin = {}    # email -> set of source names
dropped_icp = {name: 0 for name, _, _ in SOURCES}
found = {name: 0 for name, _, _ in SOURCES}
for name, fname, _ in SOURCES:
    for r in load(fname):
        found[name] += 1
        if not in_icp(r): dropped_icp[name] += 1; continue
        e = normalise(r["email"])
        rows.setdefault(e, {**r, "email": e}); origin.setdefault(e, set()).add(name)

# 2. The free checks: syntax, MX, catch-all. Then the paid verifier on what is left.
if LIVE:
    import dns.resolver
    def probe(e):
        dom = e.split("@")[1]
        try: dns.resolver.resolve(dom, "MX"); mx = "yes"
        except Exception: return {"mx": "no", "catch_all": "no", "verifier": "no_mx"}
        return {"mx": mx, "catch_all": "unknown", "verifier": "unverified"}   # wire your verifier here
else:
    fixture = {r["email"]: r for r in load(rules["probe_fixture"])}
    def probe(e): return fixture.get(e, {"mx": "no", "catch_all": "no", "verifier": "no_mx"})

verdict, verifier_calls = {}, 0
for e in rows:
    if not EMAIL_RE.match(e): verdict[e] = "bad_syntax"; continue
    p = probe(e)
    if p["mx"] == "no": verdict[e] = "no_mx"; continue
    verifier_calls += 1                                   # only MX-passing rows cost money
    verdict[e] = p["verifier"]                            # valid | invalid | catch_all

# 3. Score each source on the same rows.
def stats(name):
    mine = [e for e in rows if name in origin[e]]
    uniq = [e for e in mine if origin[e] == {name}]
    v = lambda s: sum(1 for e in mine if verdict[e] == s)
    valid, catch, dead = v("valid"), v("catch_all"), v("invalid") + v("no_mx") + v("bad_syntax")
    return {"found": found[name], "off_icp": dropped_icp[name], "in_icp": len(mine), "unique": len(uniq),
            "valid": valid, "catch_all": catch, "dead": dead, "valid_rate": valid / len(mine) if mine else 0,
            "dead_rate": dead / len(mine) if mine else 0}

shared = [e for e in rows if len(origin[e]) == 2]
print(f"# {len(rows)} unique addresses in the ICP after dedupe; {len(shared)} appear in both sources")
print(f"# verifier ran on {verifier_calls} rows at ${VERIFIER:.3f} = ${verifier_calls * VERIFIER:.2f}")
print()
print(f"{'source':<12}{'exported':>9}{'off-ICP':>8}{'in ICP':>7}{'unique':>7}{'valid':>6}{'catch-all':>10}{'dead':>5}{'valid %':>8}{'dead %':>7}{'$/valid':>8}")
for name, _, cost in SOURCES:
    s = stats(name)
    spent = cost + VERIFIER * sum(1 for e in rows if name in origin[e] and verdict[e] not in {"no_mx", "bad_syntax"})
    per_valid = spent / max(s["valid"], 1)
    print(f"{name:<12}{s['found']:>9}{s['off_icp']:>8}{s['in_icp']:>7}{s['unique']:>7}{s['valid']:>6}{s['catch_all']:>10}{s['dead']:>5}{s['valid_rate']:>8.0%}{s['dead_rate']:>7.0%}{per_valid:>8.2f}")
print()

# 4. Same person, different address. This is where the two databases actually disagree.
by_person = {}
for e, r in rows.items(): by_person.setdefault((r["first_name"], r["last_name"], r["domain"]), []).append(e)
conflicts = {k: v for k, v in by_person.items() if len(v) > 1}
print(f"# {len(conflicts)} {'person' if len(conflicts) == 1 else 'people'} where the two sources gave different addresses for the same name:")
for (fn, ln, dom), es in list(conflicts.items())[:4]:
    print(f"   {fn} {ln} @ {dom}")
    for e in es: print(f"      {e:<48} {'/'.join(sorted(origin[e])):<18} -> {verdict[e]}")
if len(conflicts) > 4: print(f"   ... {len(conflicts) - 4} more")
print()

# 5. The two files you send from. Nothing dead goes anywhere.
cols = ["email", "first_name", "last_name", "title", "company", "domain", "employees", "industry", "source", "verdict"]
def write(name, keep):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); n = 0
        for e in sorted(rows):
            if verdict[e] in keep:
                w.writerow({**rows[e], "source": "+".join(sorted(origin[e])), "verdict": verdict[e]}); n += 1
    return n
n_send = write("send_list.csv", {"valid"})
n_hold = write("held_catch_all.csv", {"catch_all"} if rules["hold_catch_all"] == "yes" else set())
dead = sum(1 for e in rows if verdict[e] in {"invalid", "no_mx", "bad_syntax"})
print(f"# send_list.csv: {n_send} verified addresses, tagged with the source that had them")
print(f"# held_catch_all.csv: {n_hold} catch-all domains, held for the low-volume sequence")
print(f"# {dead} dead addresses never reach the sequencer ({dead / len(rows):.0%} of the deduped list)")
