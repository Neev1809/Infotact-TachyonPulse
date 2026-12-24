"""Standalone HTML with a small, dependency-free flamegraph viewer."""
import json
import platform
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from tachyonpulse import __version__
from tachyonpulse.blocker.detector import find_blockers
from tachyonpulse.diff.engine import diff_profiles
from tachyonpulse.flamegraph import folded_to_tree, parse_folded, read_folded


def safe(value):
    return escape(str(value))


def table(columns, rows):
    head = "".join(f"<th>{safe(c)}</th>" for c in columns)
    body = "".join("<tr>" + "".join(f"<td>{safe(v)}</td>" for v in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def checked(source):
    rows = read_folded(Path(source)) if isinstance(source, (str, Path)) else list(source)
    if not rows or not all(parse_folded(line) for line in rows):
        raise ValueError("Expected nonempty folded stacks.")
    return rows


def comparison(rows, other):
    result = diff_profiles(rows, checked(other))
    groups = [result.regressions, result.improvements, result.new, result.removed, result.noise]
    records = [(r["name"], r.get("basis", "self"), f'{r["before_pct"]:.2f}%',
                f'{r["after_pct"]:.2f}%', f'{r["delta_pct_points"]:+.2f}', r["label"])
               for group in groups for r in group]
    return (f"<section><h2>Comparison</h2><p>{result.before_total:,} → {result.after_total:,} samples. "
            "Changes with fewer than 30 combined samples or at most 2 percentage points "
            "are within noise by rule. This is a heuristic.</p>" +
            table(["Function", "Basis", "Before", "After", "Δ pp", "Result"], records) + "</section>")


def snapshot_section(path):
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("Empty snapshot")
    sidecar = path.with_suffix(".json")
    meta = sidecar.read_text(encoding="utf-8") if sidecar.exists() else "No sidecar provided."
    return (f"<section><h2>Snapshot · {safe(path.name)}</h2>"
            "<p>Separate attachment. It may describe a different process from the profile.</p>"
            f"<pre>{safe(meta)}</pre><pre>{safe(text)}</pre></section>")


def build_report(source, *, compare=None, snapshot=None, pid=None, duration=None, title=None):
    rows = checked(source)
    tree = folded_to_tree(rows)
    total = tree["value"]
    leaves, inclusive = Counter(), Counter()
    for line in rows:
        frames, weight = parse_folded(line)
        leaves[frames[-1]] += weight
        for frame in set(frames):
            if not frame.startswith("tid:"):
                inclusive[frame] += weight

    def summary(counts):
        return table(["Frame", "Samples", "Share"],
                     [(name, f"{n:,}", f"{100*n/total:.2f}%") for name, n in counts.most_common(10)])

    name = title or (Path(source).name if isinstance(source, (str, Path)) else "Folded profile")
    stamp = datetime.now(timezone.utc).strftime("%d %b %Y · %H:%M:%S UTC")
    blockers = find_blockers(rows)
    candidates = table(["Candidate", "Sampled leaf", "Evidence", "Samples", "Share"],
                       [(b["leaf_function"], b["stack"][-1], b["basis"] + " · " + b["attribution"],
                         b["samples"], f'{b["percent_of_total"]:.2f}%') for b in blockers])
    graph = safe(json.dumps(tree, ensure_ascii=True, separators=(",", ":")))
    heading = "Profile comparison" if compare is not None else "Performance report"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{heading} · {safe(name)}</title><style>{STYLE}</style></head><body>
<header><div><b>⌁ &nbsp; TachyonPulse {safe(__version__)}</b><span>{stamp}</span></div>
<h1>{heading}</h1><div>{safe(name)}<span>Python {safe(platform.python_version())} · generator</span></div></header>
<main><section class="metrics">
<div>Samples<strong>{total:,}</strong></div><div>Distinct stacks<strong>{len(set(line.rsplit(None,1)[0] for line in rows)):,}</strong></div>
<div>Profile PID<strong>{safe(pid or 'Unknown')}</strong></div>
<div>Capture duration<strong>{safe(duration or 'Unknown')}</strong></div></section>
<section><h2>Event-loop blockers</h2>
<p>Task markers or loop heuristics identify candidates. Source-line labels use the local simulator.
Shares refer to samples and cannot measure milliseconds.</p>
{candidates if blockers else '<p>No matching blocker candidates.</p>'}</section>
<section><h2>Flamegraph</h2><p>Read from the bottom up. Width shows inclusive share. Click a frame to zoom.</p>
<button id="reset">Reset zoom</button> <output id="info"></output>
<div id="chart" data-tree="{graph}"></div></section>
<div class="pair"><section><h2>Self · top frames</h2>{summary(leaves)}</section>
<section><h2>Inclusive · top frames</h2>{summary(inclusive)}</section></div>
{comparison(rows, compare) if compare is not None else ''}
{snapshot_section(snapshot) if snapshot is not None else ''}
<section><h2>Method and limits</h2>
<p>Sampling is statistical. Short calls can be missed. A wide frame may be waiting or doing CPU work.
Self counts the last frame. Inclusive counts each distinct frame once per stack. Shares below 30 samples are particularly uncertain.</p>
<p>Unknown fields were absent from the profile. The chart and rankings describe the input profile.
Comparison normalizes each run separately. Capture gaps and a shared machine can affect results.</p></section>
<footer>Private diagnostic data · Reports and snapshots can reveal internal code structure, paths and function names. Review before sharing.</footer>
</main><script>{VIEWER}</script></body></html>"""


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f1f5f8;color:#132e45;font:15px/1.5 system-ui}
header{background:#10273e;color:white;padding:26px max(4%,(100% - 1140px)/2)}
header div,.metrics{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap}
header b{color:#65e4c4;font-size:18px}header span{color:#c1d7e5}h1{font-size:34px;margin:20px 0 0}
main{width:92%;max-width:1140px;margin:18px auto}section{background:white;padding:20px;border:1px solid #dbe5eb;border-radius:12px;margin-bottom:16px;min-width:0}
h2{font-size:19px;margin:0}strong{display:block;font-size:24px;color:#12354c}p,.metrics{color:#466176}
table{width:100%;border-collapse:collapse;font-size:13px;text-align:right;font-variant-numeric:tabular-nums}
td,th{padding:8px 5px;border-bottom:1px solid #e0e8ed;overflow-wrap:anywhere}th{background:#ecf4f8}
td:first-child,th:first-child{text-align:left}td:first-child,pre{font-family:Consolas,monospace}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f7fa;padding:14px}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
button{cursor:pointer;border:0;padding:6px 10px;border-radius:5px;background:#153c53;color:white}
#chart{position:relative;margin-top:12px}#chart button{position:absolute;border-radius:2px;padding:0;height:20px;
font:12px/20px monospace;white-space:nowrap;overflow:hidden;color:#10283d;text-align:left;box-shadow:inset 0 0 0 .5px white}
#chart button:hover{outline:2px solid #10273e;z-index:1}output{overflow-wrap:anywhere}
footer{padding:18px;background:#ffedd4;border-radius:10px}
@media(max-width:800px){.pair{display:block}section{overflow:auto}strong{font-size:18px}}
@media print{body{background:white;print-color-adjust:exact}header{background:white;color:black}
header span,header b{color:#20415a}main{width:100%}#reset{display:none}tr,h2,#chart{break-inside:avoid}
section{overflow:visible;padding:8px}td,th{font-size:10px}pre{font-size:10px}}
"""

VIEWER = """
const chart=document.querySelector('#chart'), info=document.querySelector('#info');
const root=JSON.parse(chart.dataset.tree);
function render(top){
  chart.replaceChildren();
  let levels=0;
  function draw(node,start,level){
    levels=Math.max(levels,level+1);
    const label=node.name+' · '+node.value+' samples · '+(100*node.value/root.value).toFixed(2)+'%';
    const bar=document.createElement('button');
    bar.textContent=node.name;
    bar.title=label;
    Object.assign(bar.style,{left:100*start/top.value+'%',bottom:21*level+'px',
      width:100*node.value/top.value+'%',background:node.children.length ?
      ['#9dc9ed','#8bd5c4','#b8dcec'][level%3] : '#ffae81'});
    bar.onclick=()=>render(node);
    bar.onfocus=bar.onmouseenter=()=>{info.textContent=label};
    chart.append(bar);
    for(const child of node.children){draw(child,start,level+1);start+=child.value}
  }
  draw(top,0,0);
  chart.style.height=21*levels+'px';
  info.textContent=top.name+' · '+top.value+' samples';
}
document.querySelector('#reset').onclick=()=>render(root);
render(root);
"""
