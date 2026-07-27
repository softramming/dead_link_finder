import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import warnings
import sys
import html as html_lib

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# ANSI color codes
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"
BOLD = "\033[1m"

SKIP_SCHEMES = ("mailto:", "tel:", "javascript:")


def get_links(url):
    """Fetch a page and return all <a href> links, resolved to absolute URLs."""
    resp = requests.get(url, timeout=5)
    soup = BeautifulSoup(resp.text, "html.parser")
    links = set()
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if href.startswith(SKIP_SCHEMES) or href == "":
            continue
        full_url = urljoin(url, href)
        links.add(full_url)
    return links


def check_link(url):
    """Return (url, status) — status is an int or 'ERROR'."""
    try:
        resp = requests.head(url, timeout=5, allow_redirects=True)
        return url, resp.status_code
    except requests.RequestException:
        return url, "ERROR"


def crawl(start_url, same_domain_only=True):
    """Basic recursive crawl — visits internal pages, collects all links found."""
    visited = set()
    to_visit = {start_url}
    all_links = set()
    domain = urlparse(start_url).netloc

    while to_visit:
        url = to_visit.pop()
        if url in visited:
            continue
        visited.add(url)
        print(f"{YELLOW}[~] Crawling: {url}{RESET}")
        try:
            links = get_links(url)
        except requests.RequestException:
            continue
        all_links.update(links)
        for link in links:
            if same_domain_only and urlparse(link).netloc != domain:
                continue
            if link not in visited:
                to_visit.add(link)

    return all_links


def status_label(status):
    if status == "ERROR":
        return "ERROR"
    return str(status)


def generate_html_report(start_url, results, output_path="report.html"):
    """Generate a polished, dark-themed HTML report of the scan results."""
    dead = [(u, s) for u, s in results if s == "ERROR" or (isinstance(s, int) and s >= 400)]
    alive = [(u, s) for u, s in results if (u, s) not in dead]
    total = len(results)
    dead_count = len(dead)
    alive_count = len(alive)
    dead_pct = round((dead_count / total) * 100, 1) if total else 0
    timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")

    def row(url, status, kind):
        safe_url = html_lib.escape(url)
        label = status_label(status)
        badge_class = "badge-dead" if kind == "dead" else "badge-ok"
        return f"""
        <tr class="row-{kind}">
          <td class="url-cell"><a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_url}</a></td>
          <td><span class="badge {badge_class}">{label}</span></td>
        </tr>"""

    dead_rows = "\n".join(row(u, s, "dead") for u, s in sorted(dead, key=lambda x: x[0])) or \
        '<tr><td colspan="2" class="empty">No dead links found 🎉</td></tr>'
    alive_rows = "\n".join(row(u, s, "ok") for u, s in sorted(alive, key=lambda x: x[0])) or \
        '<tr><td colspan="2" class="empty">No working links found.</td></tr>'

    import json as _json
    csv_rows_json = _json.dumps([[u, status_label(s)] for u, s in sorted(results, key=lambda x: x[0])])

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dead Link Report — {html_lib.escape(start_url)}</title>
<style>
  :root {{
    --bg: #0b0e14;
    --panel: #10141d;
    --panel-border: #1e2532;
    --text: #e6e9ef;
    --muted: #8b93a7;
    --green: #34d399;
    --green-bg: rgba(52, 211, 153, 0.1);
    --red: #f87171;
    --red-bg: rgba(248, 113, 113, 0.1);
    --accent: #7c9cff;
    --mono: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: radial-gradient(circle at top left, #131826, var(--bg) 60%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    padding: 48px 24px 80px;
  }}
  .container {{ max-width: 980px; margin: 0 auto; }}
  header {{ margin-bottom: 36px; }}
  .eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-family: var(--mono);
    font-size: 12px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent);
    background: rgba(124, 156, 255, 0.1);
    border: 1px solid rgba(124, 156, 255, 0.25);
    padding: 6px 12px;
    border-radius: 999px;
    margin-bottom: 18px;
  }}
  .eyebrow::before {{ content: "●"; color: var(--accent); font-size: 8px; }}
  h1 {{
    font-size: 30px;
    margin: 0 0 8px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }}
  .target-url {{
    font-family: var(--mono);
    color: var(--muted);
    font-size: 14px;
    word-break: break-all;
  }}
  .timestamp {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}

  .stats {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin: 32px 0 40px;
  }}
  .stat-card {{
    background: var(--panel);
    border: 1px solid var(--panel-border);
    border-radius: 14px;
    padding: 20px;
  }}
  .stat-value {{ font-size: 28px; font-weight: 700; font-family: var(--mono); }}
  .stat-label {{
    font-size: 12px;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 4px;
  }}
  .stat-total .stat-value {{ color: var(--text); }}
  .stat-alive .stat-value {{ color: var(--green); }}
  .stat-dead .stat-value {{ color: var(--red); }}
  .stat-rate .stat-value {{ color: var(--accent); }}

  .progress-bar {{
    height: 8px;
    border-radius: 999px;
    overflow: hidden;
    background: var(--red-bg);
    display: flex;
    margin-bottom: 40px;
    border: 1px solid var(--panel-border);
  }}
  .progress-fill {{
    background: linear-gradient(90deg, #34d399, #10b981);
    height: 100%;
  }}

  section {{ margin-bottom: 36px; }}
  .section-title {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 15px;
    font-weight: 600;
    margin-bottom: 14px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .section-title .dot {{ width: 8px; height: 8px; border-radius: 50%; }}
  .dot-red {{ background: var(--red); box-shadow: 0 0 8px var(--red); }}
  .dot-green {{ background: var(--green); box-shadow: 0 0 8px var(--green); }}

  table {{
    width: 100%;
    border-collapse: collapse;
    background: var(--panel);
    border: 1px solid var(--panel-border);
    border-radius: 14px;
    overflow: hidden;
  }}
  thead th {{
    text-align: left;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    padding: 12px 18px;
    border-bottom: 1px solid var(--panel-border);
  }}
  td {{
    padding: 12px 18px;
    border-bottom: 1px solid var(--panel-border);
    font-size: 13px;
    vertical-align: middle;
  }}
  tr:last-child td {{ border-bottom: none; }}
  .row-dead:hover, .row-ok:hover {{ background: rgba(255,255,255,0.02); }}
  .url-cell a {{
    color: var(--text);
    text-decoration: none;
    font-family: var(--mono);
    font-size: 12.5px;
    word-break: break-all;
  }}
  .url-cell a:hover {{ color: var(--accent); text-decoration: underline; }}
  .badge {{
    display: inline-block;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .badge-dead {{ background: var(--red-bg); color: var(--red); border: 1px solid rgba(248,113,113,0.3); }}
  .badge-ok {{ background: var(--green-bg); color: var(--green); border: 1px solid rgba(52,211,153,0.3); }}
  .empty {{ text-align: center; color: var(--muted); padding: 24px; font-style: italic; }}

  footer {{
    text-align: center;
    color: var(--muted);
    font-size: 12px;
    margin-top: 48px;
    font-family: var(--mono);
  }}
  footer a {{ color: var(--accent); text-decoration: none; }}

  .csv-btn {{
    margin-top: 18px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--accent);
    color: #0b0e14;
    font-weight: 700;
    font-size: 13px;
    font-family: var(--mono);
    border: none;
    padding: 10px 18px;
    border-radius: 10px;
    cursor: pointer;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
  }}
  .csv-btn:hover {{
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(124, 156, 255, 0.35);
  }}
  .csv-btn:active {{ transform: translateY(0); }}

  @media (max-width: 640px) {{
    .stats {{ grid-template-columns: repeat(2, 1fr); }}
  }}
</style>
</head>
<body>
  <div class="container">
    <header>
      <div class="eyebrow">Dead Link Scan Report</div>
      <h1>Link Health Report</h1>
      <div class="target-url">{html_lib.escape(start_url)}</div>
      <div class="timestamp">Generated on {timestamp}</div>
      <button id="downloadCsvBtn" class="csv-btn">⬇ Download as CSV</button>
    </header>

    <div class="stats">
      <div class="stat-card stat-total">
        <div class="stat-value">{total}</div>
        <div class="stat-label">Total Links</div>
      </div>
      <div class="stat-card stat-alive">
        <div class="stat-value">{alive_count}</div>
        <div class="stat-label">Working</div>
      </div>
      <div class="stat-card stat-dead">
        <div class="stat-value">{dead_count}</div>
        <div class="stat-label">Broken</div>
      </div>
      <div class="stat-card stat-rate">
        <div class="stat-value">{100 - dead_pct}%</div>
        <div class="stat-label">Health Score</div>
      </div>
    </div>

    <div class="progress-bar">
      <div class="progress-fill" style="width: {100 - dead_pct}%;"></div>
    </div>

    <section>
      <div class="section-title"><span class="dot dot-red"></span> Broken Links ({dead_count})</div>
      <table>
        <thead><tr><th>URL</th><th>Status</th></tr></thead>
        <tbody>
          {dead_rows}
        </tbody>
      </table>
    </section>

    <section>
      <div class="section-title"><span class="dot dot-green"></span> Working Links ({alive_count})</div>
      <table>
        <thead><tr><th>URL</th><th>Status</th></tr></thead>
        <tbody>
          {alive_rows}
        </tbody>
      </table>
    </section>

    <footer>
      Generated by Dead Link Finder — part of the <a href="https://youtube.com/@softramming" target="_blank">Softramming</a> "I Built a Tool" series
    </footer>
  </div>

  <script>
    const csvRows = {csv_rows_json};
    document.getElementById('downloadCsvBtn').addEventListener('click', function() {{
      const header = 'URL,Status\\n';
      const body = csvRows.map(function(row) {{
        const url = '"' + row[0].replace(/"/g, '""') + '"';
        const status = '"' + String(row[1]).replace(/"/g, '""') + '"';
        return url + ',' + status;
      }}).join('\\n');
      const csvContent = header + body;
      const blob = new Blob([csvContent], {{ type: 'text/csv;charset=utf-8;' }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'dead_link_report.csv';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }});
  </script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_doc)

    return output_path


def main():
    start_url = sys.argv[1] if len(sys.argv) > 1 else input("Enter starting URL: ")
    output_path = sys.argv[2] if len(sys.argv) > 2 else "report.html"

    print(f"\n{BOLD}[+] Crawling {start_url} ...{RESET}\n")
    links = crawl(start_url)
    print(f"\n{BOLD}[+] Found {len(links)} links. Checking status...{RESET}\n")

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(check_link, links))

    dead = [(url, status) for url, status in results if status == "ERROR" or (isinstance(status, int) and status >= 400)]
    alive = [r for r in results if r not in dead]

    print(f"\n{GREEN}[✓] {len(alive)} links OK{RESET}")
    print(f"{RED}[✗] {len(dead)} links DEAD:{RESET}\n")
    for url, status in dead:
        print(f"  {RED}[{status}] {url}{RESET}")

    print(f"\n{BOLD}{'='*50}{RESET}")
    print(f"{GREEN}ALIVE: {len(alive)}{RESET}   {RED}DEAD: {len(dead)}{RESET}")
    print(f"{BOLD}{'='*50}{RESET}\n")

    report_path = generate_html_report(start_url, results, output_path)
    print(f"{BOLD}[+] HTML report saved to: {report_path}{RESET}\n")


if __name__ == "__main__":
    main()