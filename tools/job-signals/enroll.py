#!/usr/bin/env python3
"""Turn fresh job signals into Smartlead-ready lead files.

Reads signals.csv (from signals.py), picks the signals not yet enrolled, finds
the buyer at each company with the Apollo API (people search is free; the
email reveal costs 1 Apollo credit per person), runs the pre-send pass, and
writes one CSV per lane into the queue directory in Smartlead's upload layout.

Nothing here talks to Smartlead: Base has no API. The Monday Claude task
uploads the queue files through Chrome and flips their status in enrolled.json.

  APOLLO_API_KEY=... python3 enroll.py             # real run
  python3 enroll.py --dry-run                      # no Apollo calls, shows the plan
  python3 enroll.py --out /some/dir                # queue dir (default: ./queue, gitignored)

enrolled.json holds only domain, signal, lane, dates and status. No names or
emails are ever written into the repo (it is public).
"""
import csv, json, os, re, sys, time, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
SIGNALS = os.path.join(HERE, "signals.csv")
CONFIG = os.path.join(HERE, "config.json")
ENROLLED = os.path.join(HERE, "enrolled.json")
APOLLO = "https://api.apollo.io/api/v1"
MAX_PER_RUN = 25
LOOKBACK_DAYS = 30

CFG = json.load(open(CONFIG, encoding="utf-8"))
KEY = os.environ.get("APOLLO_API_KEY", "")
DRY = "--dry-run" in sys.argv
OUT = os.path.join(HERE, "queue")
if "--out" in sys.argv:
    OUT = sys.argv[sys.argv.index("--out") + 1]

SMARTLEAD_COLS = ["email", "First Name", "Last Name", "Company Name", "Website", "LinkedIn Profile",
                  "job_title", "city", "state", "country", "lane",
                  "signal_type", "signal_title", "signal_url", "signal_posted", "signal_company"]


def api(method, path, body=None, params=None):
    """One Apollo call. Returns parsed JSON or None. Retries once on 429."""
    url = f"{APOLLO}/{path}"
    if params:
        url += "?" + "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "x-api-key": KEY, "Content-Type": "application/json", "Cache-Control": "no-cache", "accept": "application/json"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:300]
            if e.code == 429 and attempt == 0:
                time.sleep(20); continue
            print(f"  apollo {path} -> HTTP {e.code}: {msg}", file=sys.stderr)
            return None
        except Exception as e:
            print(f"  apollo {path} -> {e}", file=sys.stderr)
            return None


def clean_company(name):
    n = name or ""
    n = re.sub(r"\s*[\|\-–:]\s+.*$", "", n)          # taglines after | - :
    n = re.sub(r"\s*\(.*?\)", "", n)                 # parentheticals
    n = re.sub(r"[®™©]", "", n)
    n = re.sub(r",?\s+(Inc|LLC|L\.L\.C|Corp|Corporation|Ltd|Limited|Co)\.?$", "", n, flags=re.I)
    return n.strip(" ,.")


def clean_first(name):
    n = (name or "").strip()
    n = re.sub(r"^(dr|mr|mrs|ms)\.?\s+", "", n, flags=re.I)
    n = n.split()[0] if n else ""
    if len(n) < 2 or "." in n:
        return ""
    return n[0].upper() + n[1:]


def excluded(company, domain, description=""):
    text = f"{company} {description}".lower()
    if domain.lower() in CFG["exclude_domains"]:
        return "excluded domain"
    for p in CFG["exclude_company_patterns"]:
        if re.search(p, company.lower()):
            return f"excluded name ({p})"
    for p in CFG["acquired_patterns"]:
        if re.search(p, text):
            return f"parent/acquired language ({p})"
    return ""


def pick_buyer(domain, lane_cfg):
    """People search (free). Returns the first person whose title matches the lane's title order."""
    body = {"q_organization_domains_list": [domain], "person_titles": lane_cfg["titles"],
            "person_seniorities": lane_cfg["seniorities"], "page": 1, "per_page": 25}
    if CFG.get("us_ca_only"):
        body["person_locations"] = ["United States", "Canada"]
    d = api("POST", "mixed_people/api_search", body)
    people = (d or {}).get("people") or []
    if not people:
        return None, "no buyer found"
    want = [t.lower() for t in lane_cfg["titles"]]

    def rank(p):
        t = (p.get("title") or "").lower()
        for i, w in enumerate(want):
            if w in t:
                return i
        return len(want)
    people.sort(key=rank)
    best = people[0]
    if rank(best) == len(want):
        return None, f"no title match (best was '{best.get('title')}')"
    return best, ""


def reveal(person):
    """People enrichment: 1 credit when an email comes back."""
    d = api("POST", "people/match", {"id": person["id"], "reveal_personal_emails": False, "reveal_phone_number": False})
    return (d or {}).get("person") or {}


def org_size(domain):
    d = api("GET", "organizations/enrich", params={"domain": domain})
    o = (d or {}).get("organization") or {}
    return o.get("estimated_num_employees"), o.get("short_description") or ""


def main():
    if not DRY and not KEY:
        sys.exit("APOLLO_API_KEY is not set (use --dry-run to see the plan without calling Apollo)")
    os.makedirs(OUT, exist_ok=True)
    rows = list(csv.DictReader(open(SIGNALS, encoding="utf-8")))
    enrolled = json.load(open(ENROLLED)) if os.path.exists(ENROLLED) else {}
    today = datetime.now(timezone.utc).date()
    cutoff = (today - timedelta(days=LOOKBACK_DAYS)).isoformat()
    recent_by_domain = {}
    for k, v in enrolled.items():
        if v.get("date", "") >= (today - timedelta(days=CFG["one_per_company_days"])).isoformat():
            recent_by_domain[k.split("|")[0]] = v["date"]

    # candidates: signals with a lane map, not enrolled, first seen recently
    cands = []
    for r in rows:
        lc = CFG["lanes"].get(r["signal"])
        if not lc:
            continue
        key = f"{r['domain']}|{r['signal']}|{lc['lane']}"
        if key in enrolled or r["first_seen"] < cutoff or any(c[0] == key for c in cands):
            continue
        cands.append((key, r, lc))
    # lane 2 first (retainer), then newest postings
    cands.sort(key=lambda c: c[1]["posted"], reverse=True)   # newest postings first
    cands.sort(key=lambda c: c[2]["lane"] != "2")             # stable: lane 2 ahead of the rest
    cands = cands[:MAX_PER_RUN]

    queued, held, skipped = {}, [], []
    seen_domain_this_run = set()
    for key, r, lc in cands:
        dom, company = r["domain"], clean_company(r["company"])
        tag = f"{company} / {r['signal']} -> lane {lc['lane']}"
        if dom in seen_domain_this_run or dom in recent_by_domain:
            skipped.append((tag, "one contact per company per month")); continue
        why = excluded(company, dom)
        if why:
            skipped.append((tag, why)); enrolled[key] = {"date": today.isoformat(), "lane": lc["lane"], "status": "skipped", "why": why, "company": company, "title": r["title"]}; continue
        if DRY:
            print(f"DRY  {tag}: would search {lc['titles'][:3]}... at {dom}, reveal email, queue to campaign {lc['smartlead_campaign_id']}")
            continue
        emp, desc = (None, "")
        if CFG["size_gate"]["enabled"]:
            emp, desc = org_size(dom)
            g = CFG["size_gate"]
            if emp is not None and not (g["min_employees"] <= emp <= g["max_employees"]):
                why = f"size gate ({emp} employees)"
                skipped.append((tag, why)); enrolled[key] = {"date": today.isoformat(), "lane": lc["lane"], "status": "skipped", "why": why, "company": company, "title": r["title"]}; continue
            why = excluded(company, dom, desc)
            if why:
                skipped.append((tag, why)); enrolled[key] = {"date": today.isoformat(), "lane": lc["lane"], "status": "skipped", "why": why, "company": company, "title": r["title"]}; continue
        person, why = pick_buyer(dom, lc)
        if not person:
            held.append({"company": company, "domain": dom, "lane": lc["lane"], "signal": r["signal"], "signal_title": r["title"], "reason": why}); continue
        p = reveal(person)
        email = (p.get("email") or "").strip().lower()
        status = p.get("email_status") or ""
        first = clean_first(p.get("first_name") or person.get("first_name"))
        last = (p.get("last_name") or person.get("last_name") or "").strip()
        problems = []
        if not email or status in ("unavailable", "invalid"):
            problems.append(f"no email ({status or 'none'})")
        elif status not in ("verified", "likely to engage", "extrapolated", "guessed", ""):
            problems.append(f"email status {status}")
        if email and email.split("@")[-1] not in (dom, "www." + dom) and not email.endswith("." + dom):
            problems.append(f"email domain {email.split('@')[-1]} != {dom}")
        if not first:
            problems.append("bad first name")
        if problems:
            held.append({"company": company, "domain": dom, "lane": lc["lane"], "signal": r["signal"], "signal_title": r["title"],
                         "reason": "; ".join(problems), "name": f"{first or person.get('first_name','')} {last}".strip(),
                         "title": person.get("title", ""), "email": email, "linkedin": person.get("linkedin_url", "")})
            continue
        lead = {"email": email, "First Name": first, "Last Name": last, "Company Name": company,
                "Website": f"https://{dom}", "LinkedIn Profile": person.get("linkedin_url", ""),
                "job_title": person.get("title", ""), "city": person.get("city", ""), "state": person.get("state", ""),
                "country": person.get("country", ""), "lane": lc["lane"], "signal_type": r["signal"],
                "signal_title": r["title"], "signal_url": r["url"], "signal_posted": r["posted"], "signal_company": company}
        queued.setdefault(lc["lane"], []).append(lead)
        seen_domain_this_run.add(dom)
        enrolled[key] = {"date": today.isoformat(), "lane": lc["lane"], "status": "queued", "company": company,
                         "title": r["title"], "campaign_id": lc["smartlead_campaign_id"]}
        print(f"QUEUE lane {lc['lane']}: {first} {last} ({person.get('title','')}) at {company} <- {r['title']}")

    if DRY:
        for tag, why in skipped: print(f"SKIP {tag}: {why}")
        print(f"# dry run: {len(cands)} candidates, {len(skipped)} skipped")
        return

    stamp = today.isoformat()
    files = []
    for lane, leads in sorted(queued.items()):
        path = os.path.join(OUT, f"{stamp}-lane{lane}.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=SMARTLEAD_COLS); w.writeheader(); w.writerows(leads)
        files.append((path, lane, len(leads)))
    if held:
        path = os.path.join(OUT, f"{stamp}-hold.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["company", "domain", "lane", "signal", "signal_title", "reason", "name", "title", "email", "linkedin"])
            w.writeheader(); w.writerows(held)
    json.dump(enrolled, open(ENROLLED, "w"), indent=1, sort_keys=True)

    # summary for the Monday task
    lines = [f"# Enroll queue {stamp}", ""]
    for path, lane, n in files:
        cid = next(v["smartlead_campaign_id"] for v in CFG["lanes"].values() if v["lane"] == lane)
        lines.append(f"- lane {lane}: {n} lead(s) in {os.path.basename(path)} -> Smartlead campaign {cid}")
    lines.append(f"- held for review: {len(held)}" + (f" (see {stamp}-hold.csv)" if held else ""))
    lines.append(f"- skipped: {len(skipped)}")
    for tag, why in skipped: lines.append(f"  - {tag}: {why}")
    for h in held: lines.append(f"  - HOLD {h['company']} (lane {h['lane']}): {h['reason']}")
    open(os.path.join(OUT, f"{stamp}-summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
