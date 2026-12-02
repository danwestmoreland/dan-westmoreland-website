#!/usr/bin/env python3
"""Build the Visitor ID Benchmark: print HTML (for the PDF) and the site page.
Every number is read from stats.json, produced by final.py from the scan.
Usage: python3 -I build_report.py <repo_dir> <out_dir>
"""
import json, sys, os, re, html

REPO, OUT = sys.argv[1], sys.argv[2]
S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats.json")))
N = S["reachable"]
tools = dict(S["tools"])
def p(x):
    return f"{x['pct']:.0f}%"
def p1(x):
    return f"{x['pct']:.1f}%"
def share(k):
    return 100 * tools[k] / N

MARK = open(os.path.join(REPO, "assets/mark.svg")).read()
MARK_L = open(os.path.join(REPO, "assets/mark-light.svg")).read()
DATE = "December 2026"
SCAN_DAY = "December 2, 2026"
SLUG = "research/visitor-id-benchmark"
PDF_NAME = "visitor-id-benchmark-2026.pdf"
URL = f"https://danwestmoreland.com/{SLUG}/"

none, anyv = S["none"], S["any"]
A, C = S["groupA"], S["groupC"]
sz = S["size"]
li = S["ctx"]["LinkedIn Insight"]
hsx = S["ctx"]["HubSpot"]
top = [(k, v) for k, v in S["tools"]][:12]
maxv = top[0][1]

def bar(label, pct, sub="", cls=""):
    return (f'<div class="bar {cls}"><div class="bar-l">{label}</div>'
            f'<div class="bar-t"><div class="bar-f" style="width:{pct:.1f}%"></div></div>'
            f'<div class="bar-v">{pct:.0f}%</div>'
            + (f'<div class="bar-s">{sub}</div>' if sub else "") + "</div>")

def toolbars():
    out = []
    for k, v in top:
        w = 100 * v / maxv
        out.append(f'<div class="bar tool"><div class="bar-l">{html.escape(k)}</div>'
                   f'<div class="bar-t"><div class="bar-f" style="width:{w:.1f}%"></div></div>'
                   f'<div class="bar-v">{100*v/N:.1f}%</div></div>')
    return "\n".join(out)

seg_bars = "\n".join([
    bar("No marketing leader on staff", A["pct"], f"n = {A['n']}"),
    bar("Broader B2B software market", C["pct"], f"n = {C['n']}"),
])
size_bars = "\n".join([
    bar("11 to 50 employees", sz["b"]["pct"], f"n = {sz['b']['n']}"),
    bar("51 to 200 employees", sz["c"]["pct"], f"n = {sz['c']['n']}"),
    bar("201 to 500 employees", sz["d"]["pct"], f"n = {sz['d']['n']}, wide margin"),
])
gap_bars = "\n".join([
    bar("Run HubSpot", S["hubspot_vid"]["pct"], f"n = {S['hubspot_vid']['n']}"),
    bar("No HubSpot detected", S["nonhubspot_vid"]["pct"], f"n = {S['nonhubspot_vid']['n']}"),
    bar("No LinkedIn ad pixel", S["nolinkedin_vid"]["pct"], f"n = {S['nolinkedin_vid']['n']}"),
])

FINDINGS = [
    (p(none), "have no visitor identification tool we could detect on their homepage.",),
    (p(S["linkedin_novid"]), f"of the companies running the LinkedIn ad pixel have no visitor identification. They pay for the click and never learn who it was."),
    (p(A) + " vs " + p(C), "Companies without a marketing leader adopt at under two thirds the rate of the broader market."),
    (f"{share('RB2B'):.0f}%", "run RB2B, more than twice the share of the next tool. The free tier did what free tiers do."),
]

STEPS = [
    ("Put a script on the site.", "Free tiers exist for person-level and company-level identification. Installing one is an afternoon, most of it waiting on whoever owns the tag manager."),
    ("Define intent as a list of URLs.", "Pricing, integrations, security, the demo page. A visit to the careers page is not a buying signal."),
    ("Define fit before you look at names.", "Industry, size band, the accounts you actually want. Otherwise the feed is mostly students, vendors and competitors."),
    ("Route in order.", "Named account owner first, then territory, then round robin. In order, or two reps message the same buyer."),
    ("Suppress repeats.", "One alert per company per week. Skip this and the channel is muted inside a month."),
]

# ---------------------------------------------------------------- PDF HTML
PRINT_CSS = """
@page { size: 8.5in 11in; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Inter', system-ui, sans-serif; color: #15171A; font-size: 11.5pt; line-height: 1.55; }
.pg { width: 8.5in; height: 11in; padding: 0.85in 0.9in 0.8in; position: relative; overflow: hidden; background: #F6F5F1; page-break-after: always; }
.pg:last-child { page-break-after: auto; }
.cover { background: #1F3D36; color: #F6F5F1; padding: 1in 0.9in; }
.cover .mark { width: 0.7in; height: 0.7in; }
.cover .kicker { font-size: 9.5pt; letter-spacing: 0.16em; text-transform: uppercase; color: #BFD0C9; font-weight: 600; margin-top: 1.7in; }
.cover h1 { font-family: 'Fraunces', Georgia, serif; font-weight: 500; font-size: 43pt; line-height: 1.07; letter-spacing: -0.025em; margin-top: 0.25in; max-width: 6.5in; }
.cover h1 em { color: #F08A62; font-style: italic; }
.cover .sub { font-size: 14pt; line-height: 1.5; color: #BFD0C9; margin-top: 0.4in; max-width: 5.4in; }
.cover .foot { position: absolute; left: 0.9in; right: 0.9in; bottom: 0.9in; display: flex; justify-content: space-between; font-size: 10pt; color: #BFD0C9; border-top: 1px solid rgba(246,245,241,.25); padding-top: 0.18in; }
.eyebrow { font-size: 8.5pt; letter-spacing: 0.14em; text-transform: uppercase; color: #4A4D52; font-weight: 600; }
h2 { font-family: 'Fraunces', Georgia, serif; font-weight: 500; font-size: 27pt; line-height: 1.12; letter-spacing: -0.02em; margin: 0.12in 0 0.22in; max-width: 6.3in; }
h2 em { color: #B8431F; font-style: italic; }
h3 { font-family: 'Fraunces', Georgia, serif; font-weight: 500; font-size: 14pt; margin: 0.28in 0 0.1in; }
p { margin-bottom: 0.12in; color: #4A4D52; }
p strong { color: #15171A; font-weight: 600; }
.lede { font-size: 13pt; line-height: 1.5; color: #4A4D52; max-width: 6.2in; }
.big { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 150pt; line-height: 0.9; letter-spacing: -0.04em; color: #B8431F; margin: 0.25in 0 0.1in; }
.bigcap { font-family: 'Fraunces', Georgia, serif; font-size: 20pt; line-height: 1.25; max-width: 5.6in; color: #15171A; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0.22in; margin-top: 0.3in; }
.card { background: #FDFDFB; border: 1px solid #E2E1DB; border-radius: 10px; padding: 0.22in 0.24in; }
.card .num { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 26pt; color: #B8431F; line-height: 1; letter-spacing: -0.02em; }
.card p { font-size: 10.5pt; line-height: 1.45; margin: 0.08in 0 0; }
.bars { margin: 0.12in 0 0.1in; }
.bar { display: grid; grid-template-columns: 2.35in 1fr 0.55in; align-items: center; column-gap: 0.14in; padding: 0.075in 0; }
.bar-l { font-size: 10.5pt; font-weight: 500; color: #15171A; }
.bar-t { height: 0.2in; background: #E7EEEA; border-radius: 3px; overflow: hidden; }
.bar-f { height: 100%; background: #1F3D36; border-radius: 3px; }
.bar.tool .bar-f { background: #B8431F; }
.bar-v { font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 12.5pt; text-align: right; }
.bar-s { grid-column: 1 / -1; font-size: 8.5pt; color: #4A4D52; margin-top: 1px; }
.bar.tool { grid-template-columns: 2.1in 1fr 0.6in; padding: 0.055in 0; }
.note { font-size: 9pt; color: #4A4D52; line-height: 1.45; }
.hl { background: linear-gradient(transparent 58%, rgba(240,138,98,.45) 58%); color: #15171A; font-weight: 600; }
.steps { counter-reset: s; margin-top: 0.15in; }
.step { display: grid; grid-template-columns: 0.42in 1fr; padding: 0.12in 0; border-top: 1px solid #E2E1DB; }
.step:before { counter-increment: s; content: counter(s); font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 18pt; color: #B8431F; line-height: 1; }
.step b { display: block; color: #15171A; font-weight: 600; }
.step span { font-size: 10.5pt; color: #4A4D52; }
.band { background: #1F3D36; color: #F6F5F1; border-radius: 12px; padding: 0.3in 0.32in; margin-top: 0.3in; }
.band h3 { color: #F6F5F1; margin-top: 0; font-size: 17pt; }
.band p { color: #BFD0C9; margin: 0; }
.band a { color: #F08A62; text-decoration: none; font-weight: 600; }
.pf { position: absolute; left: 0.9in; right: 0.9in; bottom: 0.42in; display: flex; justify-content: space-between; font-size: 8pt; color: #4A4D52; letter-spacing: 0.04em; }
ul.m { margin: 0.05in 0 0.1in 0.2in; color: #4A4D52; font-size: 10.5pt; }
ul.m li { margin-bottom: 0.06in; }
table.t { width: 100%; border-collapse: collapse; font-size: 10pt; margin-top: 0.1in; }
table.t td, .tight { font-size: 10pt; line-height: 1.45; } .tight h2 { font-size: 23pt; margin-bottom: .14in; } .tight p { margin-bottom: .08in; } .tight h3 { margin-top: .14in; margin-bottom: .05in; } .tight ul.m { font-size: 9.5pt; } .tight ul.m li { margin-bottom: .03in; }
table.t th { text-align: left; padding: 0.07in 0.08in; border-bottom: 1px solid #E2E1DB; }
.tight { font-size: 10pt; line-height: 1.45; } .tight h2 { font-size: 23pt; margin-bottom: .14in; } .tight p { margin-bottom: .08in; } .tight h3 { margin-top: .14in; margin-bottom: .05in; } .tight ul.m { font-size: 9.5pt; } .tight ul.m li { margin-bottom: .03in; }
table.t th { font-size: 8.5pt; letter-spacing: 0.08em; text-transform: uppercase; color: #4A4D52; font-weight: 600; }
table.t td:last-child, table.t th:last-child { text-align: right; }
"""

def pf(n):
    return f'<div class="pf"><span>The Visitor ID Benchmark · {DATE}</span><span>danwestmoreland.com · {n}</span></div>'

findings_cards = "\n".join(f'<div class="card"><div class="num">{a}</div><p>{b}</p></div>' for a, b in FINDINGS)
steps_html = "\n".join(f'<div class="step"><div><b>{a}</b><span>{b}</span></div></div>' for a, b in STEPS)
ctx_rows = "\n".join(f"<tr><td>{k}</td><td>{p(S['ctx'][kk])}</td></tr>" for k, kk in [
    ("Google Analytics", "Google Analytics"), ("Google Tag Manager", "Google Tag Manager"),
    ("LinkedIn ad pixel (Insight Tag)", "LinkedIn Insight"), ("HubSpot", "HubSpot"),
    ("Intercom", "Intercom"), ("Marketo", "Marketo")])
all_tools = ", ".join(k for k, _ in S["tools"])

PRINT = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>The Visitor ID Benchmark, {DATE} - Dan Westmoreland</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,700;1,9..144,500&family=Inter:wght@400;500;600&display=swap">
<style>{PRINT_CSS}</style></head><body>

<section class="pg cover">
  <div class="mark">{MARK_L}</div>
  <div class="kicker">Original research · {DATE}</div>
  <h1>What if you could call your buyers <em>the day they visit your pricing page?</em></h1>
  <p class="sub">The Visitor ID Benchmark. {p(none)} of B2B software companies cannot see who is on their website. We read {S['scanned']:,} homepages to find out who can, and what they use to do it.</p>
  <div class="foot"><span>Dan Westmoreland</span><span>danwestmoreland.com</span></div>
</section>

<section class="pg">
  <div class="eyebrow">The headline</div>
  <div class="big">{p(none)}</div>
  <p class="bigcap">of B2B software companies have <span class="hl">no way to see who visits their site.</span></p>
  <p class="lede" style="margin-top:.3in">On {SCAN_DAY} we loaded {N:,} company homepages, and every Google Tag Manager container they reference, and looked for the scripts of {len(S['tools'])} visitor identification tools. {none['k']:,} had none. The margin of error is about {none['moe']:.0f} points either way.</p>
  <div class="grid2">{findings_cards}</div>
  {pf(2)}
</section>

<section class="pg">
  <div class="eyebrow">Who has it</div>
  <h2>Adoption follows <em>the marketing hire,</em> not the headcount.</h2>
  <p class="lede">Half the sample was drawn from companies with no marketing leader at director level or above. Half came from the broader market of B2B subscription software companies.</p>
  <h3>Share with a visitor identification tool, by team</h3>
  <div class="bars">{seg_bars}</div>
  <h3>By company size</h3>
  <div class="bars">{size_bars}</div>
  <p style="margin-top:.2in">Size matters less than it looks. Among companies with no marketing leader, the rate is flat: <strong>{p(S['A_size']['b'])} at 11 to 50 employees and {p(S['A_size']['c'])} at 51 to 200.</strong> In the broader market it climbs from {p(S['C_size']['b'])} to {p(S['C_size']['c'])} across the same bands. <span class="hl">Somebody has to own the tag.</span> Where nobody does, growing the company does not install it.</p>
  {pf(3)}
</section>

<section class="pg">
  <div class="eyebrow">What they run</div>
  <h2>One tool is on <em>{share('RB2B'):.0f}% of sites.</em> The rest split the remainder.</h2>
  <p class="lede">Share of all {N:,} reachable homepages running each tool. A site can run more than one.</p>
  <div class="bars">{toolbars()}</div>
  <div class="grid2" style="margin-top:.2in">
    <div class="card"><div class="num">{p(S['person'])}</div><p>run at least one tool sold on identifying individual visitors (RB2B, Vector, Warmly or Instantly). Another {p(S['company_only'])} run company-level tools only.</p></div>
    <div class="card"><div class="num">{p(S['multi_of_users'])}</div><p>of companies with any tool run two or more. {p(S['three_plus'])} of the whole sample run three or more.</p></div>
  </div>
  {pf(4)}
</section>

<section class="pg">
  <div class="eyebrow">The gaps</div>
  <h2>Paying for the click, <em>blind to the visit.</em></h2>
  <p class="lede">{p(li)} of the sample runs the LinkedIn ad pixel, the clearest sign of a paid B2B program. Of those {li['k']} companies, <span class="hl">{S['linkedin_novid']['k']} ({p(S['linkedin_novid'])}) cannot identify the visitors those ads bring in.</span></p>
  <h3>Share with a visitor identification tool, by the rest of the stack</h3>
  <div class="bars">{gap_bars}</div>
  <p style="margin-top:.15in">HubSpot shops are the most likely to have it, and still only half do. Across every company running a marketing automation platform (HubSpot, Marketo or Pardot), <strong>{p(S['map_novid'])} have forms and nurture in place and no view of the {''}visitors who never fill one out.</strong></p>
  <h3>What else is on these homepages</h3>
  <table class="t"><tr><th>Detected on the homepage</th><th>Share of sample</th></tr>{ctx_rows}
  <tr><td>No analytics, marketing or identification script of any kind</td><td>{p(S['no_tracking'])}</td></tr></table>
  {pf(5)}
</section>

<section class="pg">
  <div class="eyebrow">What to do about it</div>
  <h2>The fix is <em>an afternoon of routing,</em> not a new platform.</h2>
  <p class="lede">Installing a script is the easy part. The companies that get pipeline from visitor identification are the ones that decide what happens after a name appears.</p>
  <div class="steps">{steps_html}</div>
  <div class="band">
    <h3>Want to know where your company landed?</h3>
    <p>If your domain was in the sample, I can tell you what the scan found on your site and what I would do first. The full build of the routing system, with the rules and a working mock, is Play No. 1 at <a href="https://danwestmoreland.com/plays/visitor-id-to-slack/">danwestmoreland.com/plays</a>. To talk it through: <a href="https://danwestmoreland.com/book/">danwestmoreland.com/book</a>.</p>
  </div>
  {pf(6)}
</section>

<section class="pg tight">
  <div class="eyebrow">Method and limits</div>
  <h2>How this was measured, and <em>what it misses.</em></h2>
  <p><strong>The population.</strong> 4,997 privately held B2B software companies headquartered in the US or Canada with 11 to 500 employees and roughly $1M to $75M in revenue, built from LinkedIn company data in Clay. Agencies, consultancies and staffing firms were excluded.</p>
  <p><strong>The sample.</strong> {S['scanned']:,} companies drawn at random: 800 from the 2,548 with no marketing leader at director level or above and four or fewer marketers, and 800 from the remaining 2,449. {S['unreachable']} homepages blocked the request or did not load and were dropped, leaving {N:,}.</p>
  <p><strong>The scan.</strong> On {SCAN_DAY} each homepage was fetched once, with no JavaScript executed. Any Google Tag Manager container referenced in the page was fetched too, which matters: {p(S['via_gtm_only'])} of the companies with a tool load it only through the tag manager. A tool counted only when its script host or loader code appeared.</p>
  <p><strong>Tools checked.</strong> <span class="note">{all_tools}.</span></p>
  <p><strong>What this misses.</strong></p>
  <ul class="m">
    <li>Tools loaded by JavaScript bundles, Segment, or a consent banner that waits for a click. The true adoption rate is somewhat higher than reported.</li>
    <li>Tools installed only on inner pages such as pricing.</li>
    <li>Server-side identification, including HubSpot's built-in company enrichment, which leaves no script to find.</li>
    <li>Whether anyone looks at the data. A script on the page is not a process.</li>
  </ul>
  <p><strong>Reading the numbers.</strong> Margins of error at 95% confidence are about {anyv['moe']:.0f} points for the whole sample and 3 to 5 points for the larger segments. The 201 to 500 band has only {sz['d']['n']} companies and should be read as directional.</p>
  <h3>About the author</h3>
  <p>Dan Westmoreland is a fractional marketing leader and GTM engineer for B2B software companies, based in Atlanta. He has run demand generation as a VP and Head of at software companies for ten years and builds the inbound, outbound and AI SDR systems himself. dan@danwestmoreland.com</p>
  {pf(7)}
</section>
</body></html>"""

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "report-print.html"), "w").write(PRINT)

# ---------------------------------------------------------------- site page
src = open(os.path.join(REPO, "plays/visitor-id-to-slack/index.html")).read()
header = re.search(r'  <header class="site-header">.*?</header>', src, re.S).group(0)
footer = src[src.index('  <footer class="site-footer">'):]
person_ld = re.search(r'<script type="application/ld\+json">\s*\{\s*"@context": "https://schema.org",\s*"@type": "Person".*?</script>', src, re.S).group(0)

TITLE = f"The Visitor ID Benchmark: {p(none)} of B2B SaaS Sites Can't Identify Visitors"
DESC = (f"Original research: we scanned {S['scanned']:,} B2B software company homepages for website visitor identification tools. "
        f"{p(none)} had none. Adoption by team, size and stack, tool market share, and the free PDF.")
faq = [
    ("What share of B2B SaaS companies use website visitor identification?",
     f"In a December 2026 scan of {N:,} B2B software company homepages, {p(anyv)} had a detectable visitor identification tool and {p(none)} had none. Among companies with no marketing leader the rate was {p(A)}; in the broader market it was {p(C)}."),
    ("Which website visitor identification tool is most common?",
     f"RB2B, found on {share('RB2B'):.1f}% of homepages in the sample. Leadfeeder (Dealfront) was next at {share('Leadfeeder (Dealfront)'):.1f}%, then 6sense at {share('6sense'):.1f}% and ZoomInfo WebSights at {share('ZoomInfo WebSights'):.1f}%."),
    ("How was visitor identification detected?",
     "Each homepage was fetched once without running JavaScript, along with every Google Tag Manager container it referenced. A tool counted only when its script host or loader code appeared. Tools loaded another way are missed, so real adoption is somewhat higher."),
]
ld = {
    "@context": "https://schema.org", "@graph": [
        {"@type": "Report", "@id": URL + "#report", "headline": "The Visitor ID Benchmark, December 2026",
         "name": "The Visitor ID Benchmark", "description": DESC, "datePublished": "2026-12-02",
         "author": {"@id": "https://danwestmoreland.com/#dan"}, "publisher": {"@id": "https://danwestmoreland.com/#dan"},
         "url": URL, "encoding": {"@type": "MediaObject", "contentUrl": URL + PDF_NAME, "encodingFormat": "application/pdf"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://danwestmoreland.com/"},
            {"@type": "ListItem", "position": 2, "name": "The Visitor ID Benchmark", "item": URL}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ]}

PAGE_CSS = """
.vb-big { font-family: var(--serif); font-weight: 700; font-size: clamp(96px, 20vw, 190px); line-height: .9; letter-spacing: -0.04em; color: var(--accent); }
.vb-hl { background: linear-gradient(transparent 60%, rgba(240,138,98,.42) 60%); background-size: 0% 100%; background-repeat: no-repeat; transition: background-size 1.1s cubic-bezier(.2,.7,.2,1) .25s; color: var(--ink); font-weight: 600; }
.rv.in .vb-hl, .vb-hl.in, html:not(.js) .vb-hl { background-size: 100% 100%; }
.vb-bars { margin: 8px 0 8px; max-width: 760px; }
.vb-bar { display: grid; grid-template-columns: minmax(130px, 240px) 1fr 56px; align-items: center; column-gap: 14px; padding: 9px 0; }
.vb-bar .l { font-size: 15px; font-weight: 500; }
.vb-bar .t { height: 20px; background: var(--trust-soft); border-radius: 4px; overflow: hidden; }
.vb-bar .f { height: 100%; background: var(--trust); border-radius: 4px; }
.vb-bar.tool .f { background: var(--accent); }
.vb-bar .v { font-family: var(--serif); font-weight: 700; font-size: 18px; text-align: right; }
.vb-bar .s { grid-column: 1 / -1; font-size: 13px; color: var(--ink-soft); }
.vb-h3 { font-family: var(--serif); font-weight: 500; font-size: 22px; margin: 36px 0 10px; }
.vb-p { max-width: 64ch; color: var(--ink-soft); margin-bottom: 16px; }
.vb-p strong { color: var(--ink); }
.vb-dl { display: flex; flex-wrap: wrap; gap: 14px 22px; align-items: center; margin-top: 36px; }
.vb-meta { font-size: 14px; color: var(--ink-soft); }
.vb-list { max-width: 64ch; color: var(--ink-soft); padding-left: 20px; }
.vb-list li { margin-bottom: 8px; }
.vb-faq h3 { font-family: var(--serif); font-weight: 500; font-size: 20px; margin: 26px 0 8px; }
@media (max-width: 560px) { .vb-bar { grid-template-columns: 1fr 52px; } .vb-bar .l { grid-column: 1 / -1; } }
"""
def wbar(label, pct, sub="", cls="", val=None):
    return (f'<div class="vb-bar {cls}"><div class="l">{label}</div><div class="t"><div class="f" style="width:{pct:.1f}%"></div></div>'
            f'<div class="v">{val or f"{pct:.0f}%"}</div>' + (f'<div class="s">{sub}</div>' if sub else "") + "</div>")
w_seg = wbar("No marketing leader on staff", A["pct"], f"n = {A['n']}") + wbar("Broader B2B software market", C["pct"], f"n = {C['n']}")
w_size = (wbar("11 to 50 employees", sz["b"]["pct"], f"n = {sz['b']['n']}") + wbar("51 to 200 employees", sz["c"]["pct"], f"n = {sz['c']['n']}")
          + wbar("201 to 500 employees", sz["d"]["pct"], f"n = {sz['d']['n']}, wide margin"))
w_tools = "".join(wbar(html.escape(k), 100 * v / maxv, cls="tool", val=f"{100*v/N:.1f}%") for k, v in top)
w_gap = (wbar("Run HubSpot", S["hubspot_vid"]["pct"], f"n = {S['hubspot_vid']['n']}") + wbar("No HubSpot detected", S["nonhubspot_vid"]["pct"], f"n = {S['nonhubspot_vid']['n']}")
         + wbar("No LinkedIn ad pixel", S["nolinkedin_vid"]["pct"], f"n = {S['nolinkedin_vid']['n']}"))
DL = f"/{SLUG}/{PDF_NAME}"

PAGE = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{TITLE}</title>
  <meta name="description" content="{DESC}" />
  <meta property="og:title" content="{TITLE}" />
  <meta property="og:description" content="We scanned {S['scanned']:,} B2B software homepages for visitor identification tools. {p(none)} had none. Free PDF." />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{URL}" />
  <meta property="og:image" content="https://danwestmoreland.com/og-image.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="https://danwestmoreland.com/og-image.png" />
  <link rel="canonical" href="{URL}" />
  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png" />
  <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,700;9..144,900&family=Inter:wght@400;500;600&display=swap" />
  <link rel="stylesheet" href="/assets/site.css" />
  <style>{PAGE_CSS}</style>
  {person_ld}
  <script type="application/ld+json">
{json.dumps(ld, indent=2)}
  </script>
</head>
<body>
{header}

  <main>
    <section class="page-hero" style="padding-bottom:48px">
      <p class="eyebrow">The Visitor ID Benchmark · {DATE}</p>
      <h1>What if you could call your buyers <em>the day they visit your pricing page?</em></h1>
      <p class="lede"><strong>{p(none)} of B2B software companies cannot. They have no way to see who is on their site.</strong> I read {S['scanned']:,} homepages to find out who can, and what they use to do it.</p>
      <div class="vb-dl">
        <a class="btn" href="{DL}" download>Download the report (PDF) →</a>
        <span class="vb-meta">7 pages · free · no form</span>
      </div>
    </section>

    <section>
      <p class="eyebrow">The headline</p>
      <div class="vb-big">{p(none)}</div>
      <h2 class="section-title" style="margin-top:18px;max-width:22ch">of B2B software companies have <span class="vb-hl">no way to see who visits their site.</span></h2>
      <p class="vb-p">On {SCAN_DAY} I loaded {N:,} company homepages, and every Google Tag Manager container they reference, and looked for the scripts of {len(S['tools'])} visitor identification tools. {none['k']:,} had none. The margin of error is about {none['moe']:.0f} points either way.</p>
      <div class="stat-row" style="margin-top:36px">
        <div class="stat"><span class="stat-num">{p(S['linkedin_novid'])}</span><span class="stat-label">of companies running the LinkedIn ad pixel cannot identify the visitors it brings</span></div>
        <div class="stat"><span class="stat-num">{p(A)} vs {p(C)}</span><span class="stat-label">adoption without a marketing leader, against the broader market</span></div>
        <div class="stat"><span class="stat-num">{share('RB2B'):.0f}%</span><span class="stat-label">run RB2B, more than twice the share of the next tool</span></div>
      </div>
    </section>

    <section>
      <p class="eyebrow">Who has it</p>
      <h2 class="section-title">Adoption follows <em>the marketing hire,</em> not the headcount.</h2>
      <p class="vb-p">Half the sample was drawn from companies with no marketing leader at director level or above. Half came from the broader market of B2B subscription software companies.</p>
      <h3 class="vb-h3">Share with a visitor identification tool, by team</h3>
      <div class="vb-bars">{w_seg}</div>
      <h3 class="vb-h3">By company size</h3>
      <div class="vb-bars">{w_size}</div>
      <p class="vb-p" style="margin-top:20px">Size matters less than it looks. Among companies with no marketing leader the rate is flat: <strong>{p(S['A_size']['b'])} at 11 to 50 employees and {p(S['A_size']['c'])} at 51 to 200.</strong> In the broader market it climbs from {p(S['C_size']['b'])} to {p(S['C_size']['c'])} across the same bands. <span class="vb-hl">Somebody has to own the tag.</span> Where nobody does, growing the company does not install it.</p>
    </section>

    <section>
      <p class="eyebrow">What they run</p>
      <h2 class="section-title">One tool is on <em>{share('RB2B'):.0f}% of sites.</em> The rest split the remainder.</h2>
      <p class="vb-p">Share of all {N:,} reachable homepages running each tool. A site can run more than one.</p>
      <div class="vb-bars">{w_tools}</div>
      <p class="vb-p" style="margin-top:20px"><strong>{p(S['person'])}</strong> run at least one tool sold on identifying individual visitors (RB2B, Vector, Warmly or Instantly). Another {p(S['company_only'])} run company-level tools only. Of the companies with any tool, <span class="vb-hl">{p(S['multi_of_users'])} run two or more.</span></p>
    </section>

    <section>
      <p class="eyebrow">The gaps</p>
      <h2 class="section-title">Paying for the click, <em>blind to the visit.</em></h2>
      <p class="vb-p">{p(li)} of the sample runs the LinkedIn ad pixel, the clearest sign of a paid B2B program. Of those {li['k']} companies, <span class="vb-hl">{S['linkedin_novid']['k']} ({p(S['linkedin_novid'])}) cannot identify the visitors those ads bring in.</span></p>
      <h3 class="vb-h3">Share with a visitor identification tool, by the rest of the stack</h3>
      <div class="vb-bars">{w_gap}</div>
      <p class="vb-p" style="margin-top:20px">HubSpot shops are the most likely to have it, and still only half do. Across every company running a marketing automation platform (HubSpot, Marketo or Pardot), <strong>{p(S['map_novid'])} have forms and nurture in place and no view of the visitors who never fill one out.</strong> And {p(S['no_tracking'])} of homepages carry no analytics, marketing or identification script of any kind.</p>
    </section>

    <section>
      <p class="eyebrow">What to do about it</p>
      <h2 class="section-title">The fix is <em>an afternoon of routing,</em> not a new platform.</h2>
      <p class="vb-p">Installing a script is the easy part. The companies that get pipeline from visitor identification decide what happens after a name appears: which pages count as intent, which companies are a fit, who gets the alert, and how often. The full build, with the routing rules and a working mock, is <a href="/plays/visitor-id-to-slack/">Play No. 1: Visitor ID to Slack</a>.</p>
      <div class="vb-dl" style="margin-top:20px">
        <a class="btn" href="{DL}" download>Download the report (PDF) →</a>
        <a class="btn-ghost" href="/plays/visitor-id-to-slack/">Read the play</a>
      </div>
    </section>

    <section>
      <p class="eyebrow">Method and limits</p>
      <h2 class="section-title">How this was measured, and <em>what it misses.</em></h2>
      <p class="vb-p"><strong>The population.</strong> 4,997 privately held B2B software companies headquartered in the US or Canada with 11 to 500 employees and roughly $1M to $75M in revenue, built from LinkedIn company data in Clay. Agencies, consultancies and staffing firms were excluded.</p>
      <p class="vb-p"><strong>The sample.</strong> {S['scanned']:,} companies drawn at random: 800 from the 2,548 with no marketing leader at director level or above and four or fewer marketers, and 800 from the remaining 2,449. {S['unreachable']} homepages blocked the request or did not load and were dropped, leaving {N:,}.</p>
      <p class="vb-p"><strong>The scan.</strong> Each homepage was fetched once on {SCAN_DAY}, with no JavaScript executed. Any Google Tag Manager container referenced in the page was fetched too, which matters: <span class="vb-hl">{p(S['via_gtm_only'])} of the companies with a tool load it only through the tag manager.</span> A tool counted only when its script host or loader code appeared.</p>
      <p class="vb-p"><strong>Tools checked.</strong> {all_tools}.</p>
      <p class="vb-p"><strong>What this misses.</strong></p>
      <ul class="vb-list">
        <li>Tools loaded by JavaScript bundles, Segment, or a consent banner that waits for a click. The true adoption rate is somewhat higher than reported.</li>
        <li>Tools installed only on inner pages such as pricing.</li>
        <li>Server-side identification, including HubSpot's built-in company enrichment, which leaves no script to find.</li>
        <li>Whether anyone looks at the data. A script on the page is not a process.</li>
      </ul>
      <p class="vb-p" style="margin-top:16px">Margins of error at 95% confidence are about {anyv['moe']:.0f} points for the whole sample and 3 to 5 points for the larger segments. The 201 to 500 band has only {sz['d']['n']} companies and should be read as directional.</p>
      <div class="vb-faq">
        {''.join(f'<h3>{q}</h3><p class="vb-p">{a}</p>' for q, a in faq)}
      </div>
    </section>

    <section class="band">
      <div class="band-inner">
        <h2>Want to know <em>where your company landed?</em></h2>
        <p style="max-width:56ch;margin-top:20px;color:var(--on-trust-muted)">If your domain was in the sample I can tell you what the scan found on your site and what I would do first.</p>
        <a class="btn" href="/book/">Book a call →</a>
      </div>
    </section>

  </main>

{footer}"""
pd = os.path.join(OUT, "page")
os.makedirs(pd, exist_ok=True)
open(os.path.join(pd, "index.html"), "w").write(PAGE)
print("built", len(PRINT), len(PAGE))
