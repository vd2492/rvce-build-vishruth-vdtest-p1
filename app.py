"""Run with: python3 app.py, then open http://127.0.0.1:8000"""

from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from triage import triage

HOST, PORT = "127.0.0.1", 8000

PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Delivery triage</title>
<style>
  body {{ font-family: sans-serif; margin: 24px; }}
  table {{ border-collapse: collapse; }}
  th, td {{ border: 1px solid #999; padding: 6px 10px; text-align: left; vertical-align: top; }}
</style>
<h1>Delivery triage</h1>
<form method="get">
  <label>Hub <select name="hub" onchange="this.form.submit()">{options}</select></label>
  <noscript><button>Filter</button></noscript>
</form>
<p>{summary}</p>
<table>
  <tr><th>Shipment</th><th>Hub</th><th>Next action</th><th>Reason</th><th>Notes</th></tr>
  {rows}
</table>
"""


def render(hub=""):
    results = triage()  # read the file on every request
    hubs = sorted({r["hub"] for r in results})
    shown = [r for r in results if not hub or r["hub"] == hub]

    options = '<option value="">All hubs</option>' + "".join(
        f'<option value="{escape(h)}"{" selected" if h == hub else ""}>{escape(h)}</option>'
        for h in hubs
    )
    counts = {}
    for r in shown:
        counts[r["action"]] = counts.get(r["action"], 0) + 1
    summary = f"Shipments not delivered: {len(shown)}. " + ", ".join(
        f"{action}: {n}" for action, n in sorted(counts.items())
    )
    rows = "".join(
        "<tr>"
        f"<td>{escape(r['shipment_id'])}</td>"
        f"<td>{escape(r['hub'])}</td>"
        f"<td>{escape(r['action'])}{' <strong>[FLAG]</strong>' if r['flagged'] else ''}</td>"
        f"<td>{escape(r['reason'])}</td>"
        f"<td>{'<br>'.join(escape(n) for n in r['notes'])}</td>"
        "</tr>"
        for r in shown
    )
    return PAGE.format(options=options, summary=escape(summary), rows=rows)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/":
            self.send_error(404)
            return
        body = render(parse_qs(url.query).get("hub", [""])[0]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"Open http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
