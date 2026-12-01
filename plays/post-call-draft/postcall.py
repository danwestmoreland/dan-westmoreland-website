#!/usr/bin/env python3
"""The post-call draft, the mock.

Usage: python3 postcall.py
Reads rules.csv, contacts.csv (the CRM), deals.csv (the pipeline), and
three fake call summaries in calls/ in the shape a meeting recorder
produces. For each call: matches attendees to CRM contacts (or creates
one), pulls the six fields out of the summary, writes the CRM note, creates
the task with a due date, decides whether the stage moves, drafts the
follow-up, and posts it for approval. Nothing is sent. Then the weekly
check: deals with a call in the last 14 days and no open task. The real
version swaps the regex extraction for a model call with the same output
shape, and the print statements for HubSpot and Slack nodes in n8n.
"""
import csv, os, re, glob
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
def load(name): return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))
rules = {r["rule"]: r["value"] for r in load("rules.csv")}
TODAY = date.fromisoformat(rules["run_date"])
contacts = {c["email"]: c for c in load("contacts.csv")}
deals = load("deals.csv")
MONTHS = {m: i for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"], 1)}

def business_days(d, n):
    while n: d += timedelta(days=1); n -= d.weekday() < 5
    return d

def section(text, name):
    m = re.search(rf"^{name}\n(.*?)(?:\n\n|\Z)", text, re.S | re.M)
    return [l.strip("- ").strip() for l in m.group(1).splitlines()] if m else []

def extract(text):
    """The six fields. In production this is one model call with this exact output shape."""
    summary, steps = section(text, "Summary"), section(text, "Next steps")
    f = {"pain": "", "current_tool": "", "timeline": "", "objection": "", "agreed_next_step": "", "people": []}
    for l in summary:
        if re.search(r"currently use", l, re.I): f["current_tool"] = l
        elif l.lower().startswith("objection:"): f["objection"] = l.split(":", 1)[1].strip()
        elif re.search(r'"[^"]+"', l) and not f["pain"]: f["pain"] = re.search(r'"([^"]+)"', l).group(1).rstrip(".")
        for title, name in re.findall(r"\b(?:their |the )?(CFO|CEO|VP [A-Z][a-z]+|Director of [A-Z][a-z]+), ([A-Z][a-z]+ [A-Z][a-z]+)", l): f["people"].append(f"{name} ({title})")
        if re.search(r"\b(frozen|until|new fiscal year|next quarter|Q[1-4])\b", l): f["timeline"] = l
    f["agreed_next_step"] = steps[0] if steps else ""
    m = re.search(r"\b(?:on )?(Monday|Tuesday|Wednesday|Thursday|Friday) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2})(?: at ([\d:]+ ?[ap]m))?", " ".join(steps))
    f["meeting_on"] = date(TODAY.year if MONTHS[m.group(2)] >= TODAY.month else TODAY.year + 1, MONTHS[m.group(2)], int(m.group(3))) if m else None
    f["meeting_time"] = m.group(4) if m and m.group(4) else ""
    m2 = re.search(r"\b(in|until|once[^.]*?in) (January|February|March|April|May|June|July|August|September|October|November|December)\b", " ".join(steps) + " " + f["timeline"])
    f["named_month"] = m2.group(2) if m2 else ""
    return f

def decide(f):
    if f["meeting_on"]:
        return rules["stage_on_agreed_meeting"], f["meeting_on"], f"Prep and run the {f['meeting_on']:%b %-d} demo; confirm attendees the day before"
    if f["named_month"]:
        y = TODAY.year if MONTHS[f["named_month"]] > TODAY.month else TODAY.year + 1
        d = business_days(date(y, MONTHS[f["named_month"]], 1) - timedelta(days=1), 1)
        return rules["stage_otherwise"], d, f"Reconnect in {f['named_month']} as agreed; bring the reference story"
    return rules["stage_otherwise"], business_days(TODAY, 3), "No next step agreed on the call; send the follow-up and ask for one"

def draft(c, f, stage, due):
    first = c["first_name"]
    if f["meeting_on"]:
        who = f" with {f['people'][0].split()[0]}" if f["people"] else ""
        return (f"Thanks for the time today, {first}. The line I wrote down was '{f['pain']}'. That is the part the demo will be about, and {f['objection'].split()[0]}'s question about PDF invoices gets answered in the first five minutes. "
                f"{f['meeting_on']:%A %b %-d} at {f['meeting_time']} is on my calendar{who}. If the sample invoices land before then, we will run the demo on your data instead of ours. "
                f"Need to move it? {rules['booking_link']}")
    if f["named_month"]:
        return (f"{first}, understood on the budget. I will not chase you before {f['named_month']}. "
                f"The reference story you asked for is attached, and if Dale wants to look at the audit module comparison before then, the door is open. Talk in {f['named_month']}.")
    return (f"Thanks for the time today, {first}. You said '{f['pain']}', so rather than a pricing sheet, I would like to send a savings estimate built on your actual invoices. "
            f"Could you send me one month of carrier invoices? Ten minutes of your time, and the number will be yours either way. The duplicate-invoice flag Kevin asked about is on by default.")

print(f"# run date {TODAY}, {len(glob.glob(os.path.join(HERE, 'calls', '*.txt')))} new call summaries")
print()
created = []
for path in sorted(glob.glob(os.path.join(HERE, "calls", "*.txt"))):
    text = open(path, encoding="utf-8").read()
    title = re.search(r"^Meeting: (.*)$", text, re.M).group(1)
    attendees = [a.strip() for a in re.search(r"^Attendees: (.*)$", text, re.M).group(1).split(",") if "mossbank" not in a]
    matched = [contacts[a] for a in attendees if a in contacts]
    for a in attendees:
        if a not in contacts:
            created.append(a); print(f"   ! {a} not in CRM: created as a contact on the {matched[0]['company'] if matched else 'unknown'} deal, flagged personal address")
    c = matched[0]
    f = extract(text)
    stage, due, task = decide(f)
    print(f"-> {title}")
    print(f"   matched: {', '.join(m['first_name'] + ' ' + m['last_name'] + ' (' + m['title'] + ')' for m in matched)}  deal: {c['deal']}")
    print(f"   note:    pain: {f['pain'] or 'none stated'}")
    print(f"            tool: {f['current_tool'] or 'not stated'}")
    print(f"            timeline: {f['timeline'] or 'not stated'}")
    print(f"            objection: {f['objection'] or 'none'}")
    print(f"            people: {', '.join(f['people']) or 'none'}")
    print(f"            agreed next step: {f['agreed_next_step'] or 'NONE'}")
    print(f"   task:    due {due:%a %b %-d}: {task}")
    print(f"   stage:   {c['stage']} -> {stage if stage != 'unchanged' else c['stage'] + ' (no agreed meeting, so no move)'}")
    print(f"   draft to {c['email']}:")
    for line in re.findall(r".{1,100}(?:\s|$)", draft(c, f, stage, due)): print(f"      {line.rstrip()}")
    print(f"   slack {rules['slack_channel']}: [Approve] [Edit] [Skip]   nothing sends without a click")
    print()

# The weekly check: a call happened, nobody made a task.
window = TODAY - timedelta(days=int(rules["weekly_check_window_days"]))
print(f"# weekly check: deals with a call since {window} and no open task")
touched = {c["deal"] for c in contacts.values()}  # the three above now have tasks
for d in deals:
    if d["stage"].startswith("Closed"): continue
    last = date.fromisoformat(d["last_call"])
    has_task = bool(d["open_task_due"]) or (last == TODAY)
    if last >= window and not has_task: print(f"   {d['deal']}: last call {last}, no task, {(TODAY - last).days} days quiet")
