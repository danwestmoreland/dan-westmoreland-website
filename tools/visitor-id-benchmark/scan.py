#!/usr/bin/env python3
"""Scan company homepages for website visitor identification tools.

Usage: python3 -I scan.py sample_A.txt sample_C.txt results.jsonl
Reads "domain,sizecode" tokens, fetches each homepage (and any Google Tag
Manager containers referenced on it) and records which vendor scripts appear.
"""
import sys, re, json, os, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
           "Accept-Language": "en-US,en;q=0.9"}

# Visitor identification / de-anonymisation vendors. Patterns are script hosts
# or loader signatures, matched case-insensitively against raw HTML and GTM JS.
VISITOR_ID = {
    "RB2B": [r"b2bjsstore", r"reb2b", r"rb2b\.com"],
    "Warmly": [r"getwarmly\.com", r"warmly\.ai"],
    "Vector": [r"cdn\.vector\.co", r"vector\.co/pixel"],
    "Clearbit": [r"clearbitscripts\.com", r"clearbitjs\.com", r"reveal\.clearbit\.com"],
    "6sense": [r"j\.6sc\.co", r"6sense\.com", r"6sc\.co"],
    "Demandbase": [r"tag\.demandbase\.com", r"demandbase\.com"],
    "ZoomInfo WebSights": [r"ws\.zoominfo\.com", r"zi-scripts\.com", r"ws-assets\.zoominfo\.com", r"zoominfo\.com/pixel"],
    "Leadfeeder (Dealfront)": [r"lfeeder\.com", r"leadfeeder", r"dealfront"],
    "Lead Forensics": [r"leadforensics", r"lead-forensics"],
    "Albacross": [r"albacross\.com"],
    "Snitcher": [r"snitcher\.com"],
    "Koala": [r"getkoala\.com"],
    "Common Room": [r"cr-relay\.com"],
    "Apollo visitor tracking": [r"assets\.apollo\.io/micro/website-tracker", r"apollo\.io/[^\"' ]*tracker"],
    "Factors.ai": [r"factors\.ai"],
    "Leadinfo": [r"leadinfo\.net"],
    "Visitor Queue": [r"visitorqueue\.com"],
    "Unify": [r"unifyintent\.com"],
    "KickFire": [r"kickfire\.com"],
    "Happierleads": [r"happierleads\.com"],
    "LeadLander": [r"leadlander\.com", r"trackalyzer\.com"],
    "Customers.ai": [r"customers\.ai"],
    "Qualified": [r"js\.qualified\.com"],
    "HockeyStack": [r"hockeystack\.com"],
    "Instantly visitors": [r"r2\.leadsy\.ai", r"leadsy\.ai"],
    "Reo.dev": [r"reo\.dev"],
    "Lusha/others": [r"visitor-intel", r"visitoriq"],
}
CONTEXT = {
    "HubSpot": [r"js\.hs-scripts\.com", r"js\.hs-analytics\.net", r"js\.hsforms\.net", r"hs-banner\.com", r"hubspot\.com"],
    "Google Tag Manager": [r"googletagmanager\.com/gtm\.js", r"GTM-[A-Z0-9]{4,}"],
    "Google Analytics": [r"gtag/js\?id=", r"google-analytics\.com"],
    "LinkedIn Insight": [r"snap\.licdn\.com", r"_linkedin_partner_id"],
    "Marketo": [r"munchkin", r"mktoresp"],
    "Salesforce/Pardot": [r"pardot\.com", r"pi\.pardot"],
    "Intercom": [r"widget\.intercom\.io", r"intercomSettings"],
    "Drift": [r"js\.driftt\.com"],
    "Segment": [r"cdn\.segment\.com"],
}
VID_RE = {k: re.compile("|".join(v), re.I) for k, v in VISITOR_ID.items()}
CTX_RE = {k: re.compile("|".join(v), re.I) for k, v in CONTEXT.items()}
GTM_RE = re.compile(r"GTM-[A-Z0-9]{4,10}")

sess_local = threading.local()

def sess():
    s = getattr(sess_local, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update(HEADERS)
        sess_local.s = s
    return s

def fetch(url, timeout=18):
    r = sess().get(url, timeout=timeout, allow_redirects=True)
    return r.status_code, r.url, r.text[:3_000_000]

def scan(domain, size, group):
    out = {"domain": domain, "size": size, "group": group, "ok": False,
           "status": None, "final": None, "bytes": 0, "vid": [], "vid_src": {},
           "ctx": [], "gtm": [], "err": None}
    html = None
    for url in (f"https://{domain}", f"https://www.{domain}", f"http://{domain}"):
        try:
            st, final, text = fetch(url)
            out["status"], out["final"], out["bytes"] = st, final, len(text)
            if st == 200 and len(text) > 800:
                html = text
                break
        except Exception as e:  # noqa
            out["err"] = type(e).__name__
    if html is None:
        return out
    out["ok"] = True
    out["err"] = None
    for name, rx in VID_RE.items():
        if rx.search(html):
            out["vid"].append(name)
            out["vid_src"][name] = "html"
    for name, rx in CTX_RE.items():
        if rx.search(html):
            out["ctx"].append(name)
    gtms = list(dict.fromkeys(GTM_RE.findall(html)))[:3]
    out["gtm"] = gtms
    for g in gtms:
        try:
            st, _, js = fetch(f"https://www.googletagmanager.com/gtm.js?id={g}", timeout=15)
            if st != 200:
                continue
            for name, rx in VID_RE.items():
                if name not in out["vid"] and rx.search(js):
                    out["vid"].append(name)
                    out["vid_src"][name] = "gtm"
            for name, rx in CTX_RE.items():
                if name not in out["ctx"] and name != "Google Tag Manager" and rx.search(js):
                    out["ctx"].append(name)
        except Exception:
            pass
    return out

def load(path, group):
    rows = []
    for tok in open(path).read().split():
        d, _, s = tok.partition(",")
        rows.append((d.strip().lower(), s.strip() or "e", group))
    return rows

def main():
    a, c, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    rows = load(a, "A") + load(c, "C")
    done = set()
    if os.path.exists(outp):
        for line in open(outp):
            try:
                done.add(json.loads(line)["domain"])
            except Exception:
                pass
    todo = [r for r in rows if r[0] not in done]
    print(f"{len(rows)} rows, {len(todo)} to scan", flush=True)
    lock = threading.Lock()
    t0 = time.time()
    with open(outp, "a") as f, ThreadPoolExecutor(max_workers=48) as ex:
        futs = [ex.submit(scan, *r) for r in todo]
        for i, fu in enumerate(as_completed(futs), 1):
            res = fu.result()
            with lock:
                f.write(json.dumps(res) + "\n")
                f.flush()
            if i % 200 == 0:
                print(f"{i}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
    print("done", time.time() - t0)

if __name__ == "__main__":
    main()
