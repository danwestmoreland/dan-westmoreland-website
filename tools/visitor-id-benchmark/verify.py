import json,re,sys,threading
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0,"/home/claude/scan"); import scan
STRICT={
 "RB2B":r"b2bjsstore|window\.reb2b|reb2b\.(?:js|invoke|load|identify|methods|SNIPPET)|reb2b\s*=",
 "Warmly":r"opps-widget\.getwarmly\.com|getwarmly\.com/warmly|warmly\.js",
 "Vector":r"cdn\.vector\.co",
 "Clearbit":r"tag\.clearbitscripts\.com|x\.clearbitjs\.com|reveal\.clearbit\.com",
 "6sense":r"\b6sc\.co",
 "Demandbase":r"tag\.demandbase\.com|scripts\.demandbase\.com|api\.company-target\.com|tag-logger\.demandbase",
 "ZoomInfo WebSights":r"ws\.zoominfo\.com|zi-scripts\.com|ws-assets\.zoominfo\.com",
 "Leadfeeder (Dealfront)":r"lfeeder\.com|ldfdr",
 "Lead Forensics":r"secure\.leadforensics\.com|leadforensics\.com/js",
 "Albacross":r"serve\.albacross\.com",
 "Snitcher":r"snid\.snitcher\.com|cdn\.snitcher\.com|radar\.snitcher\.com",
 "Koala":r"cdn\.getkoala\.com",
 "Common Room":r"cdn\.cr-relay\.com",
 "Apollo visitor tracking":r"assets\.apollo\.io/micro/website-tracker",
 "Factors.ai":r"app\.factors\.ai|factors\.ai/assets|dyh8ken8pc\.cloudfront",
 "Leadinfo":r"cdn\.leadinfo\.net",
 "Visitor Queue":r"t\.visitorqueue\.com",
 "Unify":r"tag\.unifyintent\.com",
 "Happierleads":r"happierleads\.com/",
 "LeadLander":r"trackalyzer\.com",
 "Instantly visitors":r"r2\.leadsy\.ai",
 "Reo.dev":r"static\.reo\.dev",
 "Qualified":r"js\.qualified\.com",
}
RX={k:re.compile(v,re.I) for k,v in STRICT.items()}
def check(x):
    out={"domain":x["domain"],"vid":[],"src":{},"snip":{},"ok":False}
    html=None
    for url in ([x["final"]] if x.get("final") else [])+[f"https://{x['domain']}",f"https://www.{x['domain']}"]:
        try:
            st,_,t=scan.fetch(url)
            if st==200 and len(t)>800: html=t;break
        except Exception: pass
    if html is None: return out
    out["ok"]=True
    def look(text,src):
        for k,rx in RX.items():
            if k in out["vid"]: continue
            m=rx.search(text)
            if m:
                out["vid"].append(k);out["src"][k]=src
                out["snip"][k]=text[max(0,m.start()-50):m.end()+40].replace("\n"," ")
    look(html,"html")
    for g in list(dict.fromkeys(scan.GTM_RE.findall(html)))[:3]:
        try:
            st,_,js=scan.fetch(f"https://www.googletagmanager.com/gtm.js?id={g}",timeout=15)
            if st==200: look(js,"gtm")
        except Exception: pass
    return out
rows=[json.loads(l) for l in open('results.jsonl')]
pos=[x for x in rows if x['ok'] and x['vid']]
with open('verify.jsonl','w') as f, ThreadPoolExecutor(48) as ex:
    for fu in as_completed([ex.submit(check,x) for x in pos]):
        f.write(json.dumps(fu.result())+"\n");f.flush()
print('done',len(pos))
