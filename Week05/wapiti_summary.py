# wapiti_summary.py
# Reads a Wapiti JSON report and prints a clear summary of what was found.
# Usage:  python3 wapiti_summary.py gruyere_report.json
#
# Based on the lab's report-finder script, but instead of just displaying the
# raw HTML report it groups the findings by type and severity, and also saves
# a simple summary page (wapiti_summary.html).

import html
import json
import os
import sys
from collections import Counter

SEVERITY = {0: "Info", 1: "Low", 2: "Medium", 3: "High", 4: "Critical"}

# Plain-English notes for the findings we're most likely to see
EXPLAIN = {
    "Cross Site Scripting": "Attacker's JavaScript runs in a victim's browser (steal cookies, fake pages)",
    "Stored Cross Site Scripting": "Malicious script is saved on the site and runs for every visitor",
    "SQL Injection": "Input changes the database query (read/modify/delete data)",
    "Blind SQL Injection": "SQL injection detected through timing or behaviour, not error messages",
    "Command execution": "Input runs operating-system commands on the server",
    "Path Traversal": "Input like ../../ reads files outside the web folder",
    "Open Redirect": "Site can be used to bounce users to a phishing page",
    "Cross Site Request Forgery": "Other sites can make a logged-in user's browser perform actions",
    "Content Security Policy Configuration": "No/weak CSP header, so XSS is easier to exploit",
    "HTTP Secure Headers": "Missing headers like X-Frame-Options (clickjacking) or HSTS",
    "Secure Flag cookie": "Cookie can be sent over plain HTTP and intercepted",
    "HttpOnly Flag cookie": "JavaScript can read the cookie, so XSS can steal sessions",
    "Unrestricted File Upload": "Users can upload files the server might run",
    "Server Side Request Forgery": "Server can be tricked into making requests for the attacker",
}


def find_report(path):
    """Like the lab's find_html_report(), but for the JSON report."""
    if os.path.isfile(path):
        return path
    if os.path.isdir(path):
        files = sorted((os.path.join(path, f) for f in os.listdir(path) if f.endswith(".json")),
                       key=os.path.getmtime, reverse=True)
        if files:
            return files[0]
    return None


def main():
    report_path = find_report(sys.argv[1] if len(sys.argv) > 1 else "gruyere_report.json")
    if not report_path:
        print("No JSON report found. Check the -o name you gave Wapiti.")
        return

    with open(report_path, encoding="utf-8") as f:
        report = json.load(f)

    infos = report.get("infos", {})
    print("=" * 70)
    print("WAPITI SCAN SUMMARY")
    print("=" * 70)
    print("Target:        ", infos.get("target"))
    print("Date:          ", infos.get("date"))
    print("Wapiti version:", infos.get("version"))
    print("Scope:         ", infos.get("scope"))
    print("Pages crawled: ", infos.get("crawled_pages_nbr"))

    rows = []
    for section in ("vulnerabilities", "anomalies", "additionals"):
        for category, findings in report.get(section, {}).items():
            for item in findings:
                rows.append((section, category, item))

    by_category = Counter((s, c) for s, c, _ in rows)
    by_level = Counter(SEVERITY.get(item.get("level"), "Info") for _, _, item in rows)

    print(f"\nTotal findings: {len(rows)}   ", "  ".join(f"{k}: {v}" for k, v in by_level.items()))
    print("\nFindings by type:")
    print(f"  {'Type':<40}{'Count':<7}What it means")
    for (section, category), count in sorted(by_category.items(), key=lambda x: -x[1]):
        print(f"  {category:<40}{count:<7}{EXPLAIN.get(category, '-')}")

    print("\nDetails of real vulnerabilities (first 15):")
    vulns = [r for r in rows if r[0] == "vulnerabilities"]
    for _, category, item in vulns[:15]:
        level = SEVERITY.get(item.get("level"), "Info")
        param = item.get("parameter") or "-"
        print(f"  [{level:<6}] {category:<28} {item.get('method', ''):<5}{item.get('path', '')}  param={param}")
        if item.get("info"):
            print(f"           {item['info'][:110]}")

    # Simple HTML summary page
    out = "wapiti_summary.html"
    with open(out, "w", encoding="utf-8") as f:
        f.write("<html><head><meta charset='utf-8'><title>Wapiti summary</title>"
                "<style>body{font-family:sans-serif;margin:2em}td,th{border:1px solid #ccc;"
                "padding:4px 8px}table{border-collapse:collapse}</style></head><body>")
        f.write(f"<h1>Wapiti scan of {html.escape(str(infos.get('target')))}</h1>")
        f.write(f"<p>{len(rows)} findings, {infos.get('crawled_pages_nbr')} pages crawled</p>")
        f.write("<table><tr><th>Severity</th><th>Type</th><th>Method</th><th>Path</th><th>Parameter</th></tr>")
        for _, category, item in rows:
            f.write("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in (
                SEVERITY.get(item.get("level"), "Info"), category, item.get("method", ""),
                item.get("path", ""), item.get("parameter") or "-")) + "</tr>")
        f.write("</table></body></html>")
    print(f"\nSummary page saved to {out}")


if __name__ == "__main__":
    main()
