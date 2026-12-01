# Job-posting signal scanner and auto-enroll

Finds companies on the watch list that are hiring marketing leaders, SDRs, sales leaders or ops roles, by reading their public Greenhouse, Lever, or Ashby job boards, then turns each new signal into a named buyer with a verified email, ready for Smartlead.

## Files
- `companies.csv`: the watch list (domain, company, ats, slug). Leave ats/slug blank and `signals.py` discovers them; it writes them back once found. This should be the ICP Universe (20 to 200 employee B2B software, US/Canada), not a vendor list.
- `signals.py`: `python3 signals.py`. Writes `signals.csv` and prints a summary. `--discover` only finds boards. No API keys.
- `seen.json`: first-seen dates per role so the weekly run can flag NEW ones. Delete it to reset.
- `config.json`: the lane map. signal -> Smartlead campaign id, buyer titles to look for (in priority order), seniorities; plus the size gate, exclusions, and the one-contact-per-company window.
- `enroll.py`: `APOLLO_API_KEY=... python3 enroll.py` (or `--dry-run`). For each signal not yet in `enrolled.json`: size gate (Apollo org enrich), buyer search (Apollo people search, free), email reveal (Apollo people match, 1 credit), pre-send pass, then one CSV per lane in `queue/` in Smartlead's upload layout, a `-hold.csv` for rows that need a human, and a `-summary.md`.
- `enrolled.json`: domain|signal|lane -> date, status (queued, uploaded, skipped), campaign id. No names or emails, ever: the repo is public.
- `queue/`: gitignored. In CI the queue is kept as a workflow artifact (`job-signals-queue`, 30 days), not committed.

## Lanes (signal -> campaign -> buyer)
| Signal | Lane | Smartlead campaign | Buyer |
|---|---|---|---|
| marketing_leader | 2 Empty seat | 4251895 | CEO, founder, president, COO |
| sdr, sales_leader | 4 Sales leaders (AI SDR) | 4251792 | CRO, VP Sales, head of sales, then CEO |
| ops | 1 Gap | 4251869 | VP/head of marketing, CMO, RevOps lead, then CEO |

## Pre-send pass (automated in enroll.py)
1. Company name cleaned: no taglines after `|`, ` - `, `: `, no parentheticals, no ®/™, no Inc/LLC/Corp/Ltd.
2. Email domain must match the company domain, else the row is held.
3. Parent or acquisition language in the Apollo description drops the company.
4. First names: single token, no initials, no Dr., capitalised; otherwise held.
5. Exclusions by name and domain in `config.json` (past employers, their competitors, VC/PE firms).
6. Spot-check of rendered emails in Smartlead's Review step: done by the Monday Claude task after upload.

## The weekly machine
1. **GitHub Action** (`.github/workflows/job-signals.yml`, Mondays 10:30 UTC): runs `signals.py` and `enroll.py`, commits the scan files, stores the queue CSVs as a private artifact. Needs the repo secret `APOLLO_API_KEY` (Settings > Secrets and variables > Actions). Without it the Action still scans and does a dry run.
2. **Claude scheduled task "Weekly job signals"** (Mondays 07:32 ET, requires Dan's computer): downloads the artifact, uploads each lane CSV into its Smartlead campaign through Claude in Chrome (agency profile), with "Import even if bounced across userbase" OFF and "Ignore leads that exist in another campaign" ON, maps the custom fields, starts verification, spot-checks one rendered email per lane, flips those rows to `uploaded` in `enrolled.json`, commits, and reports.
3. Smartlead's own campaign schedule does the sending. Sequences can reference `{{signal_title}}` and `{{signal_url}}` once the lane copy is updated to use them.

Smartlead Base has no API, so step 2 goes through the browser. Upgrading to Pro would let the Action do step 2 directly.

This folder is blocked from the public site by netlify.toml.
