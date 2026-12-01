---
name: larkspur-account-research
description: How to research one target account for Larkspur before anyone writes to it. Load this before any account research. Version 3, 2026-11-24.
---

# Larkspur account research

You are researching one company to decide whether Larkspur should write to them, and if so, what the first line of the email should say. Larkspur is customer onboarding software for B2B software companies whose implementation team is drowning in spreadsheets and shared Google Docs.

Work in this order. Stop as soon as a disqualifier is true.

## 1. Disqualifiers (check these first, stop on the first hit)

- SELF_SERVE_ONLY: the product is bought and set up without talking to anyone, and there is no implementation, onboarding or professional services team. Evidence: a careers page with no implementation or onboarding roles, a pricing page that is only self-serve, a help center that says "set up in minutes."
- HAS_ONBOARDING_PLATFORM: they already run a dedicated customer onboarding platform. Evidence: a job post that names one, a case study on a vendor's site, a G2 review written by someone at the company.

If either is true, output `disqualified: true` with the code, the one-line reason and the URL, and do nothing else. Do not write a first line for a disqualified account.

## 2. Required fields (find every one, each with a URL)

1. ONBOARDING_TEAM: does an implementation or onboarding team exist, and roughly how big. Careers pages and job posts are the best source.
2. CURRENT_TOOLING: what they run onboarding in today. Spreadsheets, project tools, a CS platform, a home-grown portal. Job posts and reviews say this.
3. RECENT_CHANGE: one thing that changed in the last 90 days. A new CS or onboarding leader, a funding round, a move upmarket, a product launch that makes implementations longer.
4. STATED_PAIN: a sentence in their own words about onboarding, time to value, implementation length or handoffs. Reviews, blog posts, podcast appearances, job posts that describe the problem.
5. OWNER: the person who owns onboarding. VP Customer Success, Head of Onboarding, Director of Implementation. Name and title.

A field with no URL is not found. Write `not found` rather than guessing. Never infer a tool from a competitor's customer list.

## 3. Output

Return exactly this shape, one line per field, in this order:

```
disqualified: false
ONBOARDING_TEAM: <fact> [<url>]
CURRENT_TOOLING: <fact> [<url>]
RECENT_CHANGE: <fact> [<url>]
STATED_PAIN: <quote> [<url>]
OWNER: <name>, <title> [<url>]
first_line: <one sentence, see rule 4>
```

## 4. The first line

Quote STATED_PAIN or RECENT_CHANGE, whichever has the better URL. One sentence, addressed to OWNER by first name. No adjectives about the company. No "I noticed." Do not mention Larkspur in the first line.

## 5. Budget

Stop after 12 page reads. If a required field is still missing, write `not found` and move on. Never spend more than the per-account cap set on the agent.
