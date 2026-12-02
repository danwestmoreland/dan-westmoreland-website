import json,re,sys
sys.path.insert(0,"/home/claude/scan"); import scan
from concurrent.futures import ThreadPoolExecutor
rx=re.compile(r"js\.hs-scripts\.com|js\.hs-analytics\.net|js\.hsforms\.net|js\.hs-banner\.com|js\.hscollectedforms\.net|hs-script-loader|js\.hubspot\.com|hsforms\.com|_hsq|hbspt\.",re.I)
rows=[x for x in map(json.loads,open('results.jsonl')) if x['ok'] and 'HubSpot' in x['ctx']]
def chk(x):
    try:
        st,_,t=scan.fetch(x['final'] or 'https://'+x['domain'])
        if st!=200: return x['domain'],None
        if rx.search(t): return x['domain'],True
        for g in list(dict.fromkeys(scan.GTM_RE.findall(t)))[:3]:
            try:
                s2,_,js=scan.fetch(f"https://www.googletagmanager.com/gtm.js?id={g}",timeout=15)
                if s2==200 and rx.search(js): return x['domain'],True
            except Exception: pass
        return x['domain'],False
    except Exception: return x['domain'],None
with ThreadPoolExecutor(48) as ex: res=dict(ex.map(chk,rows))
json.dump(res,open('hs.json','w'))
import collections; print(collections.Counter(res.values()))
