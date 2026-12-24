"""Offline report with a server-rendered SVG flamegraph and embedded JSON."""
import json
from dataclasses import asdict
from html import escape


def _flamegraph(tree):
    pending = [(tree, 0, 0)]
    rectangles = []
    height = 0
    scale = 1200 / (tree["after"] or 1)
    while pending:
        node, x, y = pending.pop()
        width = node["after"] * scale
        if width <= 0:
            continue
        height = max(height, y + 21)
        color = "#d5dce4"
        if node["significant"]:
            color = "#ff937c" if node["delta"] > 0 else "#72d5c4"
        name = escape(node["name"])
        label = escape(node["name"][:max(0, int(width / 8) - 1)])
        rectangles.append(
            f'<g><title>{name} | {node["before"]} → {node["after"]} samples '
            f'({node["delta"]:+.2f} pp)</title>'
            f'<rect x="{x}" y="{y}" width="{width}" height="20" fill="{color}" stroke="white"/>'
            f'<text x="{x+3}" y="{y+14}">{label}</text></g>'
        )
        for child in node["children"]:
            pending.append((child, x, y + 21))
            x += child["after"] * scale
    return f'<svg viewBox="0 0 1200 {height}">' + "".join(rectangles) + "</svg>"


def export_html(result, path):
    data = json.dumps(asdict(result), allow_nan=False).replace("<", r"\u003c")
    html = ["""<!doctype html><meta charset="utf-8"><title>TachyonPulse comparison</title>
<style>
body{margin:4% auto;width:92%;max-width:1200px;font:16px system-ui;color:#153047}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:8px;text-align:right;border-bottom:1px solid #dee6ed}
th:first-child,td:first-child{text-align:left;overflow-wrap:anywhere}
th{background:#edf3f8}svg{width:100%;font:12px monospace}
</style><h1>TachyonPulse · Profile comparison</h1>""",
            (f"<p>{result.before_total} → {result.after_total} samples. "
            "Width shows after share. Coral indicates increases, teal decreases and grey noise. "
            "Hover for counts. Removed paths have zero width.</p>"), _flamegraph(result.tree)]
    for title, rows in (("Self regressions", result.regressions),
                        ("Self improvements", result.improvements), ("New", result.new),
                        ("Removed", result.removed), ("Within noise", result.noise),
                        ("Inclusive", result.inclusive)):
        html.append(f"<h2>{title}</h2>")
        if not rows:
            html.append("<p>None</p>")
            continue
        html.append("<table><tr><th>Function<th>Before<th>After<th>Δ pp<th>Samples<th>Result</tr>")
        for r in rows:
            suffix = " (inclusive)" if r.get("basis") else ""
            html.append(f'<tr><td>{escape(r["name"])}{suffix}<td>{r["before_pct"]:.2f}%'
                        f'<td>{r["after_pct"]:.2f}%<td>{r["delta_pct_points"]:+.2f}'
                        f'<td>{r["before_samples"]} → {r["after_samples"]}<td>{r["label"]}</tr>')
        html.append("</table>")
    html.append(f'<script type="application/json" id="profile">{data}</script>')
    path.write_text("\n".join(html), encoding="utf-8")
