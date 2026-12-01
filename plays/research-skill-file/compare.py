#!/usr/bin/env python3
"""The research skill file, the mock.

Usage: python3 compare.py
Reads SKILL.md (the research SOP: disqualifiers, required fields, output
shape), accounts.csv (20 fake target accounts with the truth about each),
and two recorded runs over the same 20 accounts: run_old_prompt.csv (the
"research this account" prompt that used to live inside each workflow) and
run_skill_v3.csv (an agent that loaded SKILL.md). Scores both runs against
the skill file itself, so when the skill changes the scoring changes with
it. Prints the side-by-side, the disqualifier misses, and one account's
first line under each run. The real version is an n8n agent with the skill
attached and a budget cap; this is so you can read it.
"""
import csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
def load(name): return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))
skill = open(os.path.join(HERE, "SKILL.md"), encoding="utf-8").read()

# Read the rules out of the skill file. The script has no list of its own.
version = re.search(r"Version (\d+)", skill).group(1)
disq = re.findall(r"^- ([A-Z_]+):", skill.split("## 1.")[1].split("## 2.")[0], re.M)
fields = re.findall(r"^\d+\. ([A-Z_]+):", skill.split("## 2.")[1].split("## 3.")[0], re.M)
page_cap = int(re.search(r"Stop after (\d+) page reads", skill).group(1))
URL = re.compile(r"\[https?://\S+\]$")
BANNED = re.compile(r"\bI noticed\b|fast-growing|innovative|exciting|impressive", re.I)

accounts = {a["domain"]: a for a in load("accounts.csv")}
def should_disqualify(a):
    if a["self_serve_only"] == "yes": return "SELF_SERVE_ONLY"
    if a["onboarding_platform"] != "none": return "HAS_ONBOARDING_PLATFORM"
    return ""

def score(run):
    s = {"accounts": 0, "fields_found": 0, "fields_sourced": 0, "fields_possible": 0, "disq_caught": 0, "disq_missed": 0,
         "false_disq": 0, "first_lines": 0, "first_lines_clean": 0, "tokens": 0, "wrote_to_disqualified": []}
    for r in run:
        a = accounts[r["domain"]]; truth = should_disqualify(a); s["accounts"] += 1; s["tokens"] += int(r["tokens"])
        if truth:
            if r["disqualified"] == "true" and r["code"] == truth: s["disq_caught"] += 1
            else: s["disq_missed"] += 1; s["wrote_to_disqualified"].append(a["company"])
            continue
        if r["disqualified"] == "true": s["false_disq"] += 1; continue
        s["fields_possible"] += len(fields)
        for f in fields:
            v = r[f].strip()
            if v and v != "not found":
                s["fields_found"] += 1
                if URL.search(v): s["fields_sourced"] += 1
        if r["first_line"]:
            s["first_lines"] += 1
            if not BANNED.search(r["first_line"]): s["first_lines_clean"] += 1
    return s

runs = [("old prompt", load("run_old_prompt.csv")), (f"skill v{version}", load("run_skill_v3.csv"))]
print(f"# scoring against SKILL.md v{version}: {len(fields)} required fields ({', '.join(fields)}), {len(disq)} disqualifiers ({', '.join(disq)}), {page_cap}-page cap")
print(f"# {len(accounts)} accounts, {sum(1 for a in accounts.values() if should_disqualify(a))} of which should be disqualified")
print()
print(f"{'run':<12}{'fields found':>13}{'with a URL':>12}{'disq caught':>13}{'disq missed':>13}{'clean first lines':>19}{'tokens/acct':>13}")
for name, run in runs:
    s = score(run)
    print(f"{name:<12}{s['fields_found']:>5}/{s['fields_possible']:<7}{s['fields_sourced']:>5}/{s['fields_found']:<6}{s['disq_caught']:>13}{s['disq_missed']:>13}{s['first_lines_clean']:>8}/{s['first_lines']:<10}{s['tokens'] // s['accounts']:>13,}")
print()
for name, run in runs:
    s = score(run)
    if s["wrote_to_disqualified"]:
        print(f"# {name} wrote a first line to accounts the skill says to skip: {', '.join(s['wrote_to_disqualified'])}")
print()

# One account, both runs.
dom = "parcelwise.example"
a = accounts[dom]
print(f"-> {a['company']}  ({a['employees']} people, {a['segment']})  owner: {a['owner']}, {a['title']}")
for name, run in runs:
    r = next(x for x in run if x["domain"] == dom)
    print(f"   [{name}]")
    for f in fields:
        v = r[f].strip() or "(blank)"
        print(f"      {f:<16} {v}")
    print(f"      first line:      \"{r['first_line']}\"")
    print(f"      tokens:          {int(r['tokens']):,}")
print()
# And a disqualified one.
dom = "quillgate.example"; a = accounts[dom]
print(f"-> {a['company']}  (runs {a['onboarding_platform']} already)")
for name, run in runs:
    r = next(x for x in run if x["domain"] == dom)
    out = f"disqualified, {r['code']}: {r['reason']}" if r["disqualified"] == "true" else f"NOT disqualified; wrote: \"{r['first_line']}\""
    print(f"   [{name}] {out}  ({int(r['tokens']):,} tokens)")
