# Visitor ID Benchmark (December 2026)

Source for /research/visitor-id-benchmark/. Not published (netlify.toml 404s /tools/*).

1. `scan.py sample_A.txt sample_C.txt results.jsonl` fetches each homepage and its GTM containers (loose patterns).
2. `verify.py` re-checks every positive with script-only signatures (writes verify.jsonl). `hs.py` does the same for HubSpot.
3. `final.py` writes stats.json. Qualified is excluded from the headline.
4. `build_report.py <repo> <out>` builds the print HTML and the site page from stats.json. PDF: headless Chrome `--print-to-pdf`.

Samples and per-company results are kept out of this public repo (see the project log).
