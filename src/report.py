"""Builds results/<model>/report.html: before vs after, learning curve and real examples."""
import argparse, html, json, yaml
from pathlib import Path
from common import dumps, is_correct, read_jsonl

NAMES = {"all_correct": "Whole record correct", "clean_json": "JSON only, no extra text", "adverse_event": "Side effect or not", "suspect_drugs": "Suspect medicine", "other_drugs": "Other medicines",
         "reactions": "Reactions", "criteria": "Seriousness criteria", "onset_days": "Days to onset", "action": "Action taken", "outcome": "Outcome", "reporter": "Who reported", "drugs": "Medicine", "effects": "Side effect"}
TITLES = {"report": ("Patient messages", "80 synthetic messages, with medicines and wording never used in training"),
          "sentence": ("Medical journal sentences", "100 real sentences from the public ADE Corpus, labelled by human annotators")}
CSS = """
:root{color-scheme:light dark;--bg:#fff;--ink:#191919;--mut:#666;--grid:#e6e6e6;--b:#257de0;--a:#f47230}
@media(prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--mut:#9c9c9c;--grid:#333;--b:#338ced;--a:#e76624}}
body{background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 20px}
h1{font-size:28px;line-height:1.2;margin:0 0 8px}h2{font-size:20px;margin:44px 0 4px}p{margin:4px 0 12px}.m{color:var(--mut)}
.k{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 6px 0 14px}.big{font-size:32px;font-weight:600}
svg{width:100%;height:auto;display:block}svg text{fill:var(--ink);font-size:13px}svg .m{fill:var(--mut)}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:6px 8px;border-bottom:1px solid var(--grid)}td+td,th+th{text-align:right}
.scroll{overflow-x:auto}.ex{border-top:1px solid var(--grid);padding:14px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;margin:2px 0 10px}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);padding:4px 8px;border-radius:4px;font-size:13px;display:none}"""
JS = """const t=document.getElementById('tip');document.addEventListener('mousemove',e=>{const d=e.target.closest('[data-tip]');t.style.display=d?'block':'none';
if(d){t.textContent=d.dataset.tip;t.style.left=Math.min(e.clientX+12,innerWidth-t.offsetWidth-8)+'px';t.style.top=e.clientY+14+'px'}})"""
LEGEND = '<p class="m"><span class="k" style="background:var(--b);margin-left:0"></span>Before tuning<span class="k" style="background:var(--a)"></span>After tuning</p>'


def bars(before, after):
    keys = [k for k in NAMES if k in before]
    x0, w, row, out = 190, 560, 42, []
    for g in (0, .5, 1):
        x = x0 + g * w
        out.append(f'<line x1="{x}" x2="{x}" y1="0" y2="{len(keys)*row}" stroke="var(--grid)"/><text class="m" x="{x}" y="{len(keys)*row+18}" text-anchor="middle">{g:.0%}</text>')
    for i, k in enumerate(keys):
        y = i * row + 6
        out.append(f'<text x="{x0-10}" y="{y+19}" text-anchor="end">{NAMES[k]}</text>')
        for v, c, dy, lab in ((before[k], "--b", 0, "before"), (after[k], "--a", 15, "after")):
            out.append(f'<g data-tip="{NAMES[k]}, {lab}: {v:.1%}"><rect x="{x0}" y="{y+dy}" width="{max(v*w,2):.1f}" height="13" rx="3" fill="var({c})"/><text x="{x0+v*w+6:.1f}" y="{y+dy+11}">{v:.0%}</text></g>')
    return f'<svg viewBox="0 0 800 {len(keys)*row+26}" role="img" aria-label="Scores before and after tuning">{"".join(out)}</svg>'


def lines(series, ymax, fmt):
    """series: [(name, colour, [(x, y)])]"""
    xs = [x for _, _, p in series for x, _ in p]
    if not xs or max(xs) == 0:
        return '<p class="m">Not enough data yet.</p>'
    X = lambda x: 50 + x / max(xs) * 580
    Y = lambda y: 210 - min(y / ymax, 1) * 190
    out = [f'<line x1="50" x2="630" y1="{Y(g*ymax)}" y2="{Y(g*ymax)}" stroke="var(--grid)"/><text class="m" x="42" y="{Y(g*ymax)+4}" text-anchor="end">{fmt(g*ymax)}</text>' for g in (0, .5, 1)]
    out += [f'<text class="m" x="{X(x)}" y="232" text-anchor="middle">{x:.0f}</text>' for x in (0, max(xs) / 2, max(xs))]
    ends = sorted(((Y(p[-1][1]), n) for n, _, p in series if p))
    lab = {}
    for y, n in ends:  # keep end labels from overlapping
        lab[n] = max(y, max(lab.values(), default=-99) + 17)
    for n, c, p in series:
        if p:
            out.append(f'<polyline fill="none" stroke="var({c})" stroke-width="2" points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in p)}"/>')
            out += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{4 if len(p) < 25 else 2}" fill="var({c})" data-tip="{n}, step {x}: {fmt(y)}"/>' for x, y in p]
            out.append(f'<circle cx="644" cy="{lab[n]}" r="4" fill="var({c})"/><text x="654" y="{lab[n]+4}">{n}</text>')
    return f'<svg viewBox="0 0 800 240" role="img">{"".join(out)}</svg>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    cfg = yaml.safe_load(open(ap.parse_args().config))
    d = Path("results") / Path(cfg["adapter_path"]).name
    b, a = (json.loads((d / f"{t}.json").read_text()) for t in ("before", "after"))
    h = [f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Side-effect extraction: before and after tuning</title><style>{CSS}</style><div id=tip></div>",
         f"<h1>Side-effect extraction: before and after tuning</h1><p class=m>{html.escape(cfg['model'])}. Both versions got the same prompts and the same unseen test data.</p>"]
    for t, (title, sub) in TITLES.items():
        if t not in b["metrics"] or t not in a["metrics"]:
            continue
        mb, ma = b["metrics"][t], a["metrics"][t]
        rb, ra = [r for r in b["rows"] if r["task"] == t], [r for r in a["rows"] if r["task"] == t]
        assert [r["text"] for r in rb] == [r["text"] for r in ra], "before and after were scored on different examples"
        if (t, len(rb)) not in (("report", 80), ("sentence", 100)):
            sub += f". This run scored only {len(rb)}"
        fixed = sum(is_correct(t, y) and not is_correct(t, x) for x, y in zip(rb, ra))
        broke = sum(is_correct(t, x) and not is_correct(t, y) for x, y in zip(rb, ra))
        h.append(f"<h2>{title}</h2><p class=m>{sub}.</p><p><span class=big>{mb['all_correct']:.0%} → {ma['all_correct']:.0%}</span> of records completely correct. Tuning fixed {fixed} and broke {broke}.</p>{LEGEND}{bars(mb, ma)}")
        key = "reactions" if t == "report" else "effects"
        h.append(f"<div class=scroll><table><tr><th>{NAMES[key]} in detail</th><th>Before</th><th>After</th></tr>"
                 f"<tr><td>Found, out of those really there (recall)</td><td>{mb[key+'_recall']:.0%}</td><td>{ma[key+'_recall']:.0%}</td></tr>"
                 f"<tr><td>Correct, out of those it listed (precision)</td><td>{mb[key+'_precision']:.0%}</td><td>{ma[key+'_precision']:.0%}</td></tr></table></div>")
    if (d / "curve.json").exists():
        c = json.loads((d / "curve.json").read_text())
        h.append("<h2>Accuracy as training went on</h2><p class=m>Records completely correct on validation data, by training step. Small sample, so expect some wobble.</p>")
        h.append(lines([(n, col, [(r["step"], r[k]) for r in c if k in r]) for n, col, k in (("Messages", "--b", "report"), ("Journal", "--a", "sentence"))], 1, lambda v: f"{v:.0%}"))
    log = d / "losses.jsonl"
    if log.exists():
        pts = read_jsonl(log)
        tr, va = ([(p["step"], p["loss"]) for p in pts if p["kind"] == k] for k in ("train", "valid"))
        if tr and va:
            h.append("<h2>Error during training (loss)</h2><p class=m>Lower is better. If validation rises while training keeps falling, the model is memorising.</p>")
            h.append(lines([("Training", "--b", tr), ("Validation", "--a", va)], max(v for _, v in tr + va), lambda v: f"{v:.2f}"))
    h.append("<h2>Examples</h2>")
    pairs = list(zip(b["rows"], a["rows"]))
    good = [p for p in pairs if not is_correct(p[0]["task"], p[0]) and is_correct(p[1]["task"], p[1])]
    bad = [p for p in pairs if not is_correct(p[1]["task"], p[1])]
    for head, ps in (("Fixed by tuning", good[:4]), ("Still wrong after tuning", bad[:4])):
        h.append(f"<h3>{head}</h3>" + ("" if ps else "<p class=m>None in this test.</p>"))
        for x, y in ps:
            h.append(f"<div class=ex><p>{html.escape(x['text'])}</p>" + "".join(f"<span class=m>{n}</span><pre>{html.escape(v)}</pre>" for n, v in
                     (("Before", x["raw"][:900]), ("After", y["raw"][:900]), ("Correct answer", dumps(x["gold"])))) + "</div>")
    h.append(f"<script>{JS}</script>")
    (d / "report.html").write_text("\n".join(h), encoding="utf-8")
    print("Report:", (d / "report.html").resolve())


if __name__ == "__main__":
    main()
