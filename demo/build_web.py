"""Build the website in docs/ from the templates here and the saved results.

    docs/index.html      from demo/site.html
    docs/explorer.html   from demo/template.html, with demo/kernel.js inlined
    docs/audit.html      from results/audit.json
    docs/story.html, docs/guide.html and journal/STORY.md, GUIDE.md   from journal/*.tmpl.md
    icons and the social card
"""
import html
import json
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DOCS = os.path.join(ROOT, "docs")
INK, PAPER, RED = "#171A2B", "#F6F1E7", "#C0271D"


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def pages(pdf):
    out = subprocess.run(["pdfinfo", os.path.join(DOCS, pdf)], capture_output=True, text=True).stdout
    m = re.search(r"Pages:\s+(\d+)", out)
    return m.group(1) if m else "?"


def fill(template, values):
    def sub(m):
        if m.group(1) not in values:
            raise KeyError(f"no value for {{{{{m.group(1)}}}}}")
        return str(values[m.group(1)])
    return re.sub(r"\{\{(\w+)\}\}", sub, template)


AUDIT_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rakshasutra Audit</title>
<meta name="description" content="Every checkable number in the first draft of the Rakshasutra white paper, recomputed by open code, with a verdict for each.">
<meta name="theme-color" content="#F6F1E7"><link rel="icon" href="rs-icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400..700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
{{CSS}}
header{padding:54px 0 30px}header h1{font-size:clamp(36px,5.6vw,60px)}header p{margin-top:16px;color:#33384F;font-size:18px}
.tally{display:flex;flex-wrap:wrap;gap:8px 28px;margin:26px 0 0;font:500 14px var(--mono)}.tally b{font:560 28px var(--serif);margin-right:6px}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin:34px 0 18px}
.filters button{font:500 13px var(--mono);padding:8px 13px;border:1.5px solid var(--ink);background:transparent;color:var(--ink);cursor:pointer;border-radius:2px;min-height:38px}
.filters button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
.claim{display:grid;grid-template-columns:46px minmax(0,1.5fr) minmax(0,1fr) minmax(0,1fr) 112px;gap:6px 20px;padding:16px 0;border-top:1px solid var(--rule);font-size:15.5px;align-items:baseline}
.claim .id{font:500 13px var(--mono);color:var(--muted)}.claim .sec{font:12px var(--mono);color:var(--muted);display:block;margin-top:2px}
.claim .v{font:14px var(--mono)}.claim .v::before{display:block;font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);margin-bottom:2px}
.claim .was::before{content:"First draft"}.claim .now::before{content:"This model"}
.claim .note{grid-column:2/-1;font-size:14.5px;color:#3A3F55;max-width:78ch}
.verdict{font:500 12px var(--mono);padding:3px 8px;border:1.5px solid;border-radius:3px;justify-self:start;white-space:nowrap}
.verdict.reproduced{color:#0B6B62;border-color:#0B6B62}.verdict.differs{color:#7A5800;border-color:#B8860B}
.verdict.fix{color:var(--red);border-color:var(--red)}.verdict.open{color:var(--muted);border-color:var(--muted)}
@media (max-width:760px){.claim{grid-template-columns:40px 1fr 1fr}.claim .what{grid-column:2/-1}.claim .was{grid-column:2}.claim .verdict{grid-column:2}}
main{padding-bottom:80px}
.nownote{margin-top:4px}.nowtag{font:500 12px var(--mono);margin-right:6px}
.nowtag.stands,.nowtag.corrected,.nowtag.fixed{color:#0B6B62}.nowtag.fix-specified{color:#7A5800}.nowtag.still-open{color:var(--red)}
</style></head><body>
<nav><div class="wrap"><a class="brand" href="./"><span class="knot"></span>Rakshasutra</a>
<div class="links"><a href="./">Home</a><a href="explorer.html">Explorer</a><a href="audit.html" aria-current="page">Audit</a>
<a href="A-Thread-Through-the-Crowd-Rakshasutra.pdf">Book</a><a href="https://github.com/0xr4j/rakshasutra">GitHub</a></div></div></nav>
<header><div class="wrap"><span class="eyebrow">Reproduction audit</span>
<h1>{{AuditTotal}} claims, recomputed.</h1>
<p>The first draft of White Paper WP-01 described its results as empirical. Nothing had been measured. Each checkable number was recomputed by the code in the repository from the paper's own equations and parameters, and the revised paper and the book use the model's values. All values are calculated or simulated.</p>
<div class="tally"><span><b>{{AuditRep}}</b>reproduced</span><span><b>{{AuditDiff}}</b>differ</span><span><b>{{AuditFix}}</b>need a design fix</span><span><b>{{AuditOpen}}</b>open</span></div>
<p style="margin-top:18px"><b>After four review rounds:</b> {{NowStands}} stand, {{NowCorrected}} are corrected, {{NowFixed}} are fixed in the design or code, {{NowSpecified}} have a fix specified but not built, and {{NowOpen}} are still open.</p>
</div></header>
<main class="wrap">
<div class="filters" role="group" aria-label="Filter by verdict"><button data-f="all" aria-pressed="true">All</button><button data-f="reproduced" aria-pressed="false">Reproduced</button><button data-f="differs" aria-pressed="false">Differs</button><button data-f="fix" aria-pressed="false">Design fix</button><button data-f="open" aria-pressed="false">Open</button></div>
{{ROWS}}
</main>
<footer><div class="wrap"><p>Written by <code>demo/build_web.py</code> from <code>results/audit.json</code>. The same list is <a href="https://github.com/0xr4j/rakshasutra/blob/main/AUDIT.md">AUDIT.md</a>, and <code>rakshasutra audit</code> prints it.</p></div></footer>
<script>
document.querySelectorAll('.filters button').forEach(function(b){b.addEventListener('click',function(){
  document.querySelectorAll('.filters button').forEach(function(o){o.setAttribute('aria-pressed',o===b)});
  document.querySelectorAll('.claim').forEach(function(c){c.hidden=b.dataset.f!=='all'&&c.dataset.v!==b.dataset.f})})});
</script></body></html>
"""


def audit_rows(items):
    out = []
    for e in items:
        cls = "fix" if e["verdict"] == "design fix" else e["verdict"]
        note = f'<p class="note">{html.escape(e["note"])}</p>' if e["note"] else ""
        note += (f'<p class="note nownote"><b class="nowtag {e["now"].replace(" ", "-")}">After four reviews: '
                 f'{html.escape(e["now"])}</b> {html.escape(e["now_note"])}</p>')
        out.append(f'<div class="claim" data-v="{cls}"><span class="id">{e["id"]}</span>'
                   f'<span class="what">{html.escape(e["claim"])}<span class="sec">WP-01 section {html.escape(e["section"])}</span></span>'
                   f'<span class="v was">{html.escape(str(e["paper"]))}</span>'
                   f'<span class="v now">{html.escape(str(e["model"]))} {html.escape(e["unit"])}</span>'
                   f'<span class="verdict {cls}">{e["verdict"]}</span>{note}</div>')
    return "\n".join(out)


def route_json(root):
    """The poles for the 3D mountain: segment, distance along it, altitude, fibre; and each segment's length."""
    import csv
    rows = list(csv.DictReader(open(os.path.join(root, "data", "poles.csv"), encoding="utf-8")))
    seg = {}
    for r in rows:
        seg.setdefault(r["segment"], []).append(float(r["along_m"]))
    length = {k: round(max(v) + min(v), 1) for k, v in seg.items()}
    poles = [dict(seg=r["segment"], along=float(r["along_m"]), alt=float(r["altitude_m"]), fibre=r["backhaul"] == "fibre")
             for r in rows]
    return json.dumps(dict(length=length, poles=poles), separators=(",", ":"))


def climb_svg(root):
    """Elevation profile of the model route from data/poles.csv: the main line as a lit thread, the second track dashed."""
    import csv
    rows = list(csv.DictReader(open(os.path.join(root, "data", "poles.csv"), encoding="utf-8")))
    seg = {}
    for r in rows:
        seg.setdefault(r["segment"], []).append(r)
    length = {k: max(float(r["along_m"]) for r in v) + min(float(r["along_m"]) for r in v) for k, v in seg.items()}

    def route(names):
        out, x0 = [], 0.0
        for n in names:
            for r in sorted(seg[n], key=lambda r: float(r["along_m"])):
                out.append(((x0 + float(r["along_m"])) / 1000, float(r["altitude_m"]), n, r["backhaul"]))
            x0 += length[n]
        return out, x0 / 1000
    main, main_km = route(["old-track", "adhkuwari", "sanjichhat", "bhawan", "bhairon"])
    alt, alt_km = route(["tarakote", "adhkuwari", "himkoti", "bhawan", "bhairon"])
    W, H, L, R, T, B = 1200, 430, 64, 24, 34, 46
    xmax, y0, y1 = 14.0, 700.0, 2100.0
    X = lambda km: L + (W - L - R) * km / xmax                    # noqa: E731
    Y = lambda h: T + (H - T - B) * (y1 - h) / (y1 - y0)          # noqa: E731
    start = (X(0), Y(762.0))
    line = "M%.1f %.1f " % start + " ".join("L%.1f %.1f" % (X(k), Y(h)) for k, h, _, _ in main)
    altline = "M%.1f %.1f " % start + " ".join("L%.1f %.1f" % (X(k), Y(h)) for k, h, _, _ in alt)
    area = line + " L%.1f %.1f L%.1f %.1f Z" % (X(main[-1][0]), Y(y0), X(0), Y(y0))
    g = ['<svg class="climb" id="climbSvg" viewBox="0 0 %d %d" role="img" aria-label="Elevation profile of the model route: '
         'from Banganga at 762 m the main line climbs about 6 km to Adhkuwari, 3 km more to the Bhawan, and 1.5 km to Bhairon '
         'Ghati near 2,000 m; the second track is longer. Each pole is a dot.">' % (W, H),
         '<defs><linearGradient id="climbFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF8A1F" stop-opacity=".35"/>'
         '<stop offset="1" stop-color="#FF8A1F" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="thread2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#D7263D"/><stop offset=".5" stop-color="#FF8A1F"/>'
         '<stop offset="1" stop-color="#FFB627"/></linearGradient>'
         '<filter id="glow2" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="3" result="b"/>'
         '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>', '<g class="grid">']
    for h in (800, 1200, 1600, 2000):
        g.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f"/><text x="%d" y="%.1f" text-anchor="end">%s m</text>'
                 % (L, W - R, Y(h), Y(h), L - 8, Y(h) + 4, f"{h:,}"))
    for k in range(0, 15, 2):
        g.append('<text x="%.1f" y="%d" text-anchor="middle">%d km</text>' % (X(k), H - 18, k))
    g.append('</g>')
    g.append('<path class="area" d="%s"/><path class="alt" d="%s"/><path class="line" d="%s"/>' % (area, altline, line))
    for k, h, n, b in alt:
        if n in ("tarakote", "himkoti"):
            g.append('<circle class="pa" cx="%.1f" cy="%.1f" r="2.2"/>' % (X(k), Y(h)))
    for k, h, n, b in main:
        g.append('<circle class="p%s" cx="%.1f" cy="%.1f" r="3.6" data-km="%.2f" data-h="%.0f" data-z="%s"/>'
                 % (" fib" if b == "fibre" else "", X(k), Y(h), k, h, n))

    def mean_alt(n):
        return sum(float(r["altitude_m"]) for r in seg[n]) / len(seg[n])
    marks = [(0.0, 762.0, "BANGANGA", "762 m", "start"),
             (length["old-track"] / 1000, mean_alt("adhkuwari"), "ADHKUWARI", "≈%s m" % f"{round(mean_alt('adhkuwari'), -1):,.0f}", "middle"),
             ((length["old-track"] + length["adhkuwari"] + length["sanjichhat"]) / 1000, mean_alt("bhawan"), "BHAWAN",
              "≈%s m" % f"{round(mean_alt('bhawan'), -1):,.0f}", "middle"),
             (main_km, 2017.0, "BHAIRON GHATI", "2,017 m", "end")]
    for k, h, name, hh, anchor in marks:
        ty = Y(h) - 34
        g.append('<g class="lm"><line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f"/><text x="%.1f" y="%.1f" text-anchor="%s">%s '
                 '<tspan class="h">%s</tspan></text></g>' % (X(k), X(k), ty + 6, Y(h) - 6, X(k), ty, anchor, name, hh))
    g.append('<text class="ax" x="%.1f" y="%.1f">second track · %.1f km</text>' % (X(alt_km) - 150, Y(1700) + 70, alt_km))
    g.append('<circle class="wring" id="climbRing" r="8"/><circle class="walker" id="climbWalker" r="6"/></svg>')
    return "".join(g)


JOURNAL_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{{TITLE}} · Rakshasutra</title>
<meta name="description" content="{{DESC}}">
<meta name="theme-color" content="#14081A"><link rel="icon" href="rs-icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300..800;1,9..144,300..800&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Tiro+Devanagari+Hindi&display=swap" rel="stylesheet">
<style>
{{CSS}}
:root{--marigold:#FFB627;--saffron:#FF8A1F;--sindoor:#D7263D;--cream2:#FFF3DC}
body{background:#FFF3DC;color:#2A0F1A}
nav{background:rgba(20,8,26,.85);border-bottom-color:rgba(255,182,39,.2)}nav a{color:#D9C3B5}nav a:hover{color:var(--marigold)}nav .brand{color:var(--cream2)}nav .knot{border-color:var(--marigold)}nav a[aria-current]{color:var(--marigold)}
.progress{position:fixed;top:0;left:0;height:3px;width:0;background:linear-gradient(90deg,var(--sindoor),var(--saffron),var(--marigold));z-index:20}
.jhero{position:relative;overflow:hidden;isolation:isolate;color:var(--cream2);padding:80px 0 120px;background:linear-gradient(180deg,#0E0614 0%,#1C0A24 40%,#4A1430 75%,#7A2A22 100%)}
.jhero .deva{position:absolute;right:-2vw;top:30px;font:400 clamp(90px,15vw,220px)/1 "Tiro Devanagari Hindi",serif;color:transparent;-webkit-text-stroke:1px rgba(255,182,39,.18);z-index:-1;white-space:nowrap}
.jhero svg{position:absolute;left:0;right:0;bottom:-1px;width:100%;height:150px;z-index:-1}
.jhero .eyebrow{color:var(--marigold)}
.jhero h1{font:400 clamp(42px,6.4vw,80px)/1 var(--serif);letter-spacing:-.03em;max-width:15ch;text-shadow:0 4px 40px rgba(0,0,0,.45)}
.jhero p{color:#E8D5C8;font-size:19px;margin-top:20px;max-width:52ch}
.jhero .sw{display:flex;flex-wrap:wrap;gap:10px;margin-top:24px}
.jhero .sw a{font:500 13px var(--mono);text-decoration:none;color:#F3DDD0;padding:9px 15px;border-radius:40px;border:1px solid rgba(255,182,39,.4);background:rgba(255,182,39,.08)}
.jhero .sw a[aria-current]{background:linear-gradient(135deg,var(--marigold),var(--saffron));color:#2A0F1A;border-color:transparent}
article{max-width:760px;margin:0 auto;padding:50px 24px 90px;font-size:18px;line-height:1.75}
article>h1:first-child,article>h1:first-child+p{display:none}
article h2{font:500 clamp(28px,3.6vw,38px)/1.15 var(--serif);margin:2.2em 0 .6em;color:#2A0F1A;padding-top:.4em;position:relative}
article h2::before{content:"";display:block;width:56px;height:4px;border-radius:4px;margin-bottom:18px;background:linear-gradient(90deg,var(--sindoor),var(--saffron),var(--marigold))}
article h3{font:600 22px var(--serif);margin:1.6em 0 .5em}
article p,article li{max-width:none;color:#3A2028}
article a{color:#B0281F}
article strong{color:#2A0F1A}
article blockquote{margin:1.6em 0;padding:18px 22px;border-radius:18px;background:linear-gradient(160deg,#FFF8EA,#FBE6C2);border:1px solid #EBCB93;box-shadow:inset 0 0 0 5px rgba(255,255,255,.45)}
article blockquote p{margin:0}
article table{width:100%;border-collapse:collapse;margin:1.4em 0;font-size:15.5px;line-height:1.5}
article th{text-align:left;font:500 12px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:#8A6A5A;border-bottom:2px solid #2A0F1A;padding:8px 10px}
article td{border-bottom:1px solid #E7CFA6;padding:9px 10px;vertical-align:top}
article tr:hover td{background:rgba(255,182,39,.08)}
article code{font:14.5px var(--mono);background:rgba(122,31,34,.08);padding:1px 5px;border-radius:4px}
article pre{background:#16071C;color:#F3DDD0;padding:18px 22px;border-radius:16px;overflow-x:auto;font:14px/1.6 var(--mono)}
article pre code{background:none;padding:0;color:inherit}
article hr{border:0;height:30px;margin:2.4em 0;background:radial-gradient(circle at 50% 50%,var(--marigold) 5px,transparent 6px),radial-gradient(circle at 46% 50%,var(--saffron) 3px,transparent 4px),radial-gradient(circle at 54% 50%,var(--saffron) 3px,transparent 4px)}
article em{color:#5A4038}
.storyboard article{max-width:1180px}.storyboard article table{font-size:14.5px;display:block;overflow-x:auto}.storyboard article td:nth-child(2){white-space:nowrap;font-family:var(--mono);font-size:13px}
.story article>h2+p::first-letter{float:left;font:500 4.2em/.8 var(--serif);color:var(--sindoor);margin:.08em .1em 0 0}
footer{background:#12061A;color:#B89C90;border:0}footer a{color:#E3CBC0}footer strong{color:var(--cream2)}
figure.ill{margin:1.2em 0 1.6em}figure.ill svg{display:block;width:100%;height:auto;border-radius:20px;box-shadow:0 26px 50px -30px rgba(74,14,27,.8)}
.sfont{font:500 10.5px var(--mono);fill:#FFE3B0;letter-spacing:.06em}
.wave{fill:none;stroke-width:2;opacity:0;animation:wave 2.6s ease-out infinite}.wave.b{stroke:#FFE3B0}
@keyframes wave{0%{opacity:.9;transform:scale(.3)}100%{opacity:0;transform:scale(1)}}
.ill .pulse{animation:pulse 1.8s ease-out infinite;transform-box:fill-box;transform-origin:center}@keyframes pulse{0%{opacity:1;transform:scale(.5)}100%{opacity:0;transform:scale(1.6)}}
.ill .march{animation:dash 1.1s linear infinite}@keyframes dash{to{stroke-dashoffset:-20}}
.ill .kid{animation:kid 5s ease-in-out infinite}.ill .gran{animation:gran 5s ease-in-out infinite}
@keyframes kid{0%,15%{transform:translate(52px,44px)}70%,100%{transform:translate(0,0)}}@keyframes gran{0%,15%{transform:translate(-58px,42px)}70%,100%{transform:translate(0,0)}}
.ill .blink,.ill .buzz{animation:flick 1.2s infinite}@keyframes flick{0%,100%{opacity:1}40%{opacity:.55}60%{opacity:.9}}
.ill .walk{animation:walk 1.6s ease-in-out infinite}@keyframes walk{50%{transform:translateX(8px)}}
.ill .flick{animation:fl 1.2s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:50% 100%}@keyframes fl{100%{transform:scale(1.06,1.14)}}
@media (prefers-reduced-motion:reduce){.ill *{animation:none!important}}
@media print{nav,.jhero svg,.progress{display:none}.jhero{background:none;color:#000;padding:20px 0}.jhero p{color:#333}}
</style></head>
<body class="{{KIND}}"><div class="progress" id="progress"></div>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<linearGradient id="skyS" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1C0A24"/><stop offset=".65" stop-color="#4A1430"/><stop offset="1" stop-color="#7A2A22"/></linearGradient>
<radialGradient id="haloG"><stop offset="0" stop-color="#FFB627" stop-opacity=".75"/><stop offset="1" stop-color="#FFB627" stop-opacity="0"/></radialGradient>
<radialGradient id="flameg" cx="50%" cy="70%" r="60%"><stop offset="0" stop-color="#FFFBEA"/><stop offset=".35" stop-color="#FFD27A"/><stop offset=".75" stop-color="#FF8A1F"/><stop offset="1" stop-color="#D7263D" stop-opacity=".2"/></radialGradient></defs></svg>
<nav><div class="wrap"><a class="brand" href="./"><span class="knot"></span>Rakshasutra</a>
<div class="links"><a href="./">Home</a><a href="story.html"{{CUR_STORY}}>Story</a><a href="guide.html"{{CUR_GUIDE}}>Guide</a><a href="storyboard.html"{{CUR_BOARD}}>Storyboard</a><a href="explorer.html">Explorer</a><a href="audit.html">Audit</a><a href="https://github.com/0xr4j/rakshasutra">GitHub</a></div></div></nav>
<header class="jhero"><span class="deva" aria-hidden="true">रक्षासूत्र</span>
<svg viewBox="0 0 1440 150" preserveAspectRatio="none" aria-hidden="true"><path fill="#3A1230" d="M0 110 L160 70 L300 96 L460 40 L560 78 L700 18 L760 50 L840 34 L980 84 L1120 52 L1260 90 L1440 64 L1440 150 L0 150Z"/><path fill="#FFF3DC" d="M0 132 C 240 112, 480 140, 720 124 S 1200 112, 1440 130 L1440 150 L0 150Z"/><g fill="#FFD27A"><circle cx="700" cy="18" r="3.4"/><circle cx="560" cy="78" r="1.8"/><circle cx="840" cy="34" r="1.8"/><circle cx="460" cy="40" r="1.8"/><circle cx="1120" cy="52" r="1.8"/></g></svg>
<div class="wrap"><span class="eyebrow">{{EYEBROW}}</span><h1>{{TITLE}}</h1><p>{{DESC}}</p>
<div class="sw"><a href="story.html"{{CUR_STORY}}>The story · for everyone</a><a href="guide.html"{{CUR_GUIDE}}>The guide · formal</a><a href="storyboard.html"{{CUR_BOARD}}>The storyboard · video</a></div></div></header>
<article>
{{BODY}}
</article>
<footer><div class="wrap"><p><strong>Rakshasutra</strong> · Raj Jha, independent researcher · code under the MIT licence, text under CC BY 4.0. A design study, not a safety system. Written from <code>journal/{{SRC}}</code> by <code>demo/build_web.py</code>.</p></div></footer>
<script>(function(){var b=document.getElementById("progress");addEventListener("scroll",function(){var h=document.documentElement;b.style.width=(100*h.scrollTop/Math.max(1,h.scrollHeight-h.clientHeight))+"%"},{passive:true})})();</script>
</body></html>
"""


def illustrate(body, site):
    """Put the six frames of the site's story strip into the chapters they illustrate."""
    svgs = re.findall(r'<li class="frame6[^"]*">\s*(<svg viewBox="0 0 320 210".*?</svg>)', site, re.S)
    assert len(svgs) == 6, len(svgs)
    for chapter, svg in zip((3, 6, 5, 7, 9, 12), svgs):
        m = re.search(r'(<h2 id="chapter-%d-[^"]*">.*?</h2>)' % chapter, body)
        body = body[:m.end()] + '<figure class="ill">' + svg + "</figure>" + body[m.end():]
    return body


def journal(values):
    """Fill journal/*.tmpl.md with the shared numbers: Markdown for GitHub, styled pages for the site."""
    import markdown
    jdir = os.path.join(ROOT, "journal")
    pages_ = [("story", "STORY.md", "Mini and the Listening Lamps", "The story",
               "The whole of Rakshasutra told as a story a child can follow: a lost girl, a red thread, and the poles that listen."),
              ("guide", "GUIDE.md", "Rakshasutra, explained", "The guide",
               "A plain-language technical guide: what each part is, how it works, what the numbers say and how sure we are."),
              ("storyboard", "STORYBOARD.md", "The film, scene by scene", "The storyboard",
               "A storyboard for a four-minute video of how the whole system works, with narration, shots and every number.")]
    for kind, md_name, title, eyebrow, desc in pages_:
        text = fill(read(jdir, kind + ".tmpl.md"), values)
        with open(os.path.join(jdir, md_name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("<!-- Written by demo/build_web.py from journal/" + kind + ".tmpl.md. Do not edit. -->\n" + text)
        body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"])
        for a, b in (('href="GUIDE.md', 'href="guide.html'), ('href="STORY.md', 'href="story.html'),
                     ('href="STORYBOARD.md', 'href="storyboard.html'),
                     ('href="../AUDIT.md"', 'href="audit.html"'),
                     ('href="https://0xr4j.github.io/rakshasutra/explorer.html"', 'href="explorer.html"'),
                     ('href="https://0xr4j.github.io/rakshasutra/"', 'href="./"')):
            body = body.replace(a, b)
        if kind == "story":
            body = illustrate(body, fill(read(HERE, "site.html"), dict(values, CSS="", KERNEL="", AUDIT_JSON="[]", CLIMB_SVG="")))
        page = fill(JOURNAL_PAGE, dict(CSS=values["CSS"], TITLE=title, DESC=desc, EYEBROW=eyebrow, KIND=kind, BODY=body,
                                       SRC=kind + ".tmpl.md",
                                       CUR_STORY=' aria-current="page"' if kind == "story" else "",
                                       CUR_GUIDE=' aria-current="page"' if kind == "guide" else "",
                                       CUR_BOARD=' aria-current="page"' if kind == "storyboard" else ""))
        with open(os.path.join(DOCS, kind + ".html"), "w", encoding="utf-8") as fh:
            fh.write(page)


def font(size, bold=False):
    for name in (("Inter-Bold.otf" if bold else "Inter-Regular.otf"), "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        for base in ("/usr/share/fonts/opentype/inter/", "/usr/share/fonts/truetype/dejavu/"):
            if os.path.exists(base + name):
                return ImageFont.truetype(base + name, size)
    return ImageFont.load_default()


def icons():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#171A2B"/>'
           '<path d="M6 50C22 44 26 22 58 14" fill="none" stroke="#C0271D" stroke-width="5" stroke-linecap="round"/>'
           '<circle cx="31" cy="33" r="8" fill="#171A2B" stroke="#F6F1E7" stroke-width="4.5"/></svg>\n')
    with open(os.path.join(DOCS, "rs-icon.svg"), "w") as fh:
        fh.write(svg)
    for size, name in ((32, "rs-icon-32.png"), (180, "rs-touch-icon.png")):
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.19), fill=INK)
        pts = [(s * (6 + 52 * t) / 64, s * (50 - 36 * (t ** 0.8) - 6 * (1 - abs(2 * t - 1))) / 64) for t in
               [i / 60 for i in range(61)]]
        d.line(pts, fill=RED, width=int(s * 5 / 64), joint="curve")
        cx, cy, r = s * 31 / 64, s * 33 / 64, s * 8 / 64
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK, outline=PAPER, width=int(s * 4.5 / 64))
        im.resize((size, size), Image.LANCZOS).save(os.path.join(DOCS, name))
    im = Image.open(os.path.join(DOCS, "rs-icon-32.png"))
    im.save(os.path.join(DOCS, "favicon.ico"), sizes=[(32, 32)])


def card(path, size=(1200, 630), title=("A thread", "through", "the crowd."), sub=None):
    w, h = size
    k = h / 630
    im = Image.new("RGB", (w * 2, h * 2), INK)
    d = ImageDraw.Draw(im)

    def bez(p0, p1, p2, p3, n=80):
        return [tuple(2 * ((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e)
                      for a, b, c, e in zip(p0, p1, p2, p3)) for t in [i / n for i in range(n + 1)]]
    sx, sy = w / 1200, h / 630
    S = lambda x, y: (x * sx, y * sy)   # noqa: E731
    tracks = [bez(S(560, 560), S(690, 470), S(790, 430), S(900, 410)), bez(S(560, 560), S(720, 580), S(820, 520), S(900, 410)),
              [tuple(2 * v for v in S(900, 410)), tuple(2 * v for v in S(940, 400))],
              bez(S(940, 400), S(990, 320), S(1050, 330), S(1100, 350)), bez(S(940, 400), S(1000, 420), S(1060, 410), S(1100, 350)),
              bez(S(1100, 350), S(1130, 330), S(1160, 250), S(1180, 180))]
    for t in tracks:
        d.line(t, fill=RED, width=int(6 * k), joint="curve")
        for i in range(0, len(t), max(1, len(t) // 5)):
            x, y = t[i]
            r = 9 * k
            d.ellipse([x - r, y - r, x + r, y + r], fill=INK, outline=PAPER, width=int(4 * k))
    d.text((2 * 64 * sx, 2 * 60 * sy), "RAKSHASUTRA", font=font(int(44 * k), True), fill=PAPER)
    y = 2 * 150 * sy
    for line in title:
        d.text((2 * 64 * sx, y), line, font=font(int(150 * k), True), fill=PAPER)
        y += 160 * k
    d.text((2 * 64 * sx, 2 * h - 2 * 76 * sy),
           sub or "Finding separated pilgrims without phones or cellular.",
           font=font(int(38 * k)), fill="#A9ADC4")
    im.resize((w, h), Image.LANCZOS).save(path)


def main():
    os.makedirs(os.path.join(DOCS, "img"), exist_ok=True)
    values = json.loads(read(ROOT, "generated", "numbers.json"))
    params = {r[0]: r[1] for r in __import__("csv").reader(open(os.path.join(ROOT, "data", "params.csv")))}
    values.update(CSS=read(HERE, "base.css"), KERNEL=read(HERE, "kernel.js"), GiBle=params["gi_loss_ble_db"],
                  TrekKm=params["trek_km"], PolesTotal=params["poles_total"],
                  Gateways=params["gateways"],
                  GiLora=params["gi_loss_lora_db"], BookPages=pages("A-Thread-Through-the-Crowd-Rakshasutra.pdf"),
                  WpPages=pages("Rakshasutra-White-Paper-WP01.pdf"))
    items = json.loads(read(ROOT, "results", "audit.json"))
    slim = [{k: e[k] for k in ("id", "section", "claim", "paper", "model", "unit", "verdict", "now", "now_note")}
            for e in items]
    values["AUDIT_JSON"] = json.dumps(slim).replace("</", "<\\/")
    values["CLIMB_SVG"] = climb_svg(ROOT)
    values["ROUTE_JSON"] = route_json(ROOT)
    os.makedirs(os.path.join(DOCS, "js"), exist_ok=True)
    with open(os.path.join(DOCS, "js", "scenes3d.js"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(read(HERE, "scenes3d.js"))
    for name, template in (("index.html", read(HERE, "site.html")), ("explorer.html", read(HERE, "template.html")),
                           ("audit.html", AUDIT_PAGE)):
        with open(os.path.join(DOCS, name), "w", encoding="utf-8") as fh:
            fh.write(fill(template, dict(values, ROWS=audit_rows(items))))
    journal(values)
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    icons()
    card(os.path.join(DOCS, "img", "og-card.png"))
    card(os.path.join(DOCS, "banner.png"), size=(1280, 420), title=("A thread through", "the crowd."),
         sub="Finding separated pilgrims without phones or cellular.")
    print("wrote docs/index.html, explorer.html, audit.html, icons and cards")


if __name__ == "__main__":
    main()
