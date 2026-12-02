import json,collections,math
r={x['domain']:x for x in map(json.loads,open('results.jsonl'))}
v={x['domain']:x for x in map(json.loads,open('verify.jsonl'))}
hs=json.load(open('hs.json'))
ok=[]
for d,x in r.items():
    if not x['ok']: continue
    vid=[k for k in v.get(d,{}).get('vid',[]) ]
    x['tools']=[k for k in vid if k!='Qualified']
    x['src']=v.get(d,{}).get('src',{})
    if hs.get(d) is False: x['ctx']=[c for c in x['ctx'] if c!='HubSpot']
    ok.append(x)
N=len(ok)
PERSON={'RB2B','Vector','Warmly','Instantly visitors'}
def rt(s,f):
    n=len(s);k=sum(1 for x in s if f(x));p=k/n if n else 0
    return {"k":k,"n":n,"pct":round(100*p,1),"moe":round(100*1.96*math.sqrt(p*(1-p)/n),1) if n else None}
has=lambda x: bool(x['tools'])
out={"scanned":len(r),"reachable":N,"unreachable":len(r)-N,
 "any":rt(ok,has),"none":rt(ok,lambda x: not x['tools']),
 "groupA":rt([x for x in ok if x['group']=='A'],has),"groupC":rt([x for x in ok if x['group']=='C'],has),
 "size":{s:rt([x for x in ok if x['size']==s],has) for s in 'abcd'},
 "person":rt(ok,lambda x: bool(PERSON&set(x['tools']))),
 "company_only":rt(ok,lambda x: x['tools'] and not PERSON&set(x['tools'])),
 "multi":rt(ok,lambda x: len(x['tools'])>1),
 "multi_of_users":rt([x for x in ok if x['tools']],lambda x: len(x['tools'])>1),
 "three_plus":rt(ok,lambda x: len(x['tools'])>=3),
 "tools":collections.Counter(k for x in ok for k in x['tools']).most_common(),
 "via_gtm_only":rt([x for x in ok if x['tools']],lambda x: all(s=='gtm' for k,s in x['src'].items() if k!='Qualified')),
 "ctx":{k:rt(ok,lambda x,k=k: k in x['ctx']) for k in ['Google Analytics','Google Tag Manager','LinkedIn Insight','HubSpot','Marketo','Salesforce/Pardot','Intercom','Segment']},
 "hubspot_vid":rt([x for x in ok if 'HubSpot' in x['ctx']],has),"nonhubspot_vid":rt([x for x in ok if 'HubSpot' not in x['ctx']],has),
 "linkedin_novid":rt([x for x in ok if 'LinkedIn Insight' in x['ctx']],lambda x: not x['tools']),
 "nolinkedin_vid":rt([x for x in ok if 'LinkedIn Insight' not in x['ctx']],has),
 "map_novid":rt([x for x in ok if {'HubSpot','Marketo','Salesforce/Pardot'}&set(x['ctx'])],lambda x: not x['tools']),
 "no_tracking":rt(ok,lambda x: not x['ctx'] and not x['tools']),
 "qualified_only":sum(1 for d,x in r.items() if x['ok'] and not x['tools'] and 'Qualified' in v.get(d,{}).get('vid',[])),
 "A_size":{s:rt([x for x in ok if x['size']==s and x['group']=='A'],has) for s in 'bc'},
 "C_size":{s:rt([x for x in ok if x['size']==s and x['group']=='C'],has) for s in 'bcd'},
}
json.dump(out,open('stats.json','w'),indent=1)
print(json.dumps(out))
