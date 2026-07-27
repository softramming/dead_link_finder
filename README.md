# Dead Link Finder

A CLI tool that crawls a website, finds every broken link, and generates a polished HTML report you can browse and export — built as part of the Softramming "I Built a Tool" series.

## What It Does

Give it a starting URL, and it will:

1. Crawl the site, following internal links to build a map of pages
2. Collect every `<a href>` link found across those pages (skipping `mailto:`, `tel:`, and `javascript:` links, since those aren't real HTTP checks)
3. Check each link's status in parallel (using threads, so it's fast even on big sites)
4. Print a live, color-coded report to the terminal — green for working links, red for dead ones
5. Generate a polished, dark-themed HTML report with stats, a health score, and a "Download as CSV" button for exporting every scanned link

## Requirements

- Python 3.7+
- `requests`
- `beautifulsoup4`

## Installation

```bash
pip install requests beautifulsoup4
```

On Kali or other externally-managed environments:

```bash
pip install requests beautifulsoup4 --break-system-packages
```

## Usage

```bash
python3 dead_link_finder.py https://yoursite.com
```

Optionally, specify a custom name for the HTML report:

```bash
python3 dead_link_finder.py https://yoursite.com my_report.html
```

Or run it without arguments and it'll prompt you for a URL:

```bash
python3 dead_link_finder.py
```

## Example Terminal Output

```
[+] Crawling https://yoursite.com ...

[~] Crawling: https://yoursite.com
[~] Crawling: https://yoursite.com/about

[+] Found 42 links. Checking status...

[✓] 38 links OK
[✗] 4 links DEAD:

  [404] https://yoursite.com/old-page
  [ERROR] https://yoursite.com/broken-external
  [404] https://yoursite.com/removed-post
  [500] https://yoursite.com/server-error

==================================================
ALIVE: 38   DEAD: 4
==================================================

[+] HTML report saved to: report.html
```

## HTML Report

Opening `report.html` in a browser gives you:

- **Stat cards** — total links, working links, broken links, and an overall health score
- **A health progress bar** showing the ratio of working to broken links at a glance
- **Two tables** — broken links and working links, each with clickable URLs and color-coded status badges
- **Download as CSV** — a button that exports every scanned link (URL + status) as `dead_link_report.csv`, no server required, works entirely in the browser

## How It Works

- **Crawling**: starts at the given URL and follows internal links (same domain only, by default) to discover more pages, building a full site map.
- **Link checking**: sends a `HEAD` request to each discovered link — faster than `GET` since it only needs the status code, not the full page body.
- **Concurrency**: uses `ThreadPoolExecutor` to check many links at once instead of one at a time, which matters a lot on sites with hundreds of links.
- **Dead link criteria**: any link that times out, throws a connection error, or returns a status code of 400 or higher is flagged as dead.
- **Report generation**: results are rendered into a self-contained HTML file with embedded CSS and JavaScript — no external dependencies, works offline.

## Notes

- Only crawls links on the same domain as the starting URL by default — it won't wander off to check every external link on the internet.
- Best tested on your own site or a site you have permission to scan.
- No GUI — this is a CLI-only tool by design, built for fast iteration and clean terminal output. The HTML report is generated as an output artifact, not a live interface.

## Disclaimer

This tool is for educational purposes and for checking sites you own or have permission to test. Always get permission before scanning a site you don't control.

---

Built as part of the [Softramming](https://youtube.com/@softramming) "I Built a Tool" series.
