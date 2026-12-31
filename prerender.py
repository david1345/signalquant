"""NEXUS pre-render (2026-12-15 user "텔레그램은 잠시 보류하고 나머지는 해" — review item 1: AI readers and crawlers read the page before
or without JavaScript and saw "—" / "Loading…"). Called by export.py after each data export: fills the numbers and main tables into
tpl/*.html and writes site/*.html, plus one pre-rendered page per engine (site/engine-<name>.html). The browser script then redraws
the same data with filters and charts. Mirrors the renderers in assets/nexus.js; keep both in step."""
import html, json, os, re, datetime as dt
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
TPL, OUT = os.path.join(HERE, "tpl"), os.path.join(HERE, "site")
FAM = {"A": "1-min 4-EMA", "B": "5-min 4-EMA", "B+": "5-min + flip", "C": "Partial TP + trail + timer", "D": "rev4 own exits", "E": "3R trail", "F": "Big-win model, own exits", "G": "Chart-pattern match", "H": "Fixed stop, target or time limit", "-": "Unclassified"}
GLOSS = {
    "hunter": "Wide stop, holds the trend to the end. Lives on a few large runs. Long only.",
    "winfollow_long4": "Same long-ride shape as hunter, from a different signal, so the big days do not overlap.",
    "duet_pre25s5": "duet enters the hourly trend list, stops at one ATR, takes half at +1.5R and trails the rest. pre25 allows a long only after that coin is up 25% or more in 3 hours; shorts are unchanged. s5 blocks a new short when the market median is −5% or lower. This portfolio account follows the short side only.",
    "duet_pre25t3": "Same duet and pre25 rules. t3 widens the long trail from 1R to 3R; the short still banks at 1R.",
    "roi8_h3": "Big-win model paper (since 12/22). Long only. Exits when the 5-minute 4-EMA alignment breaks; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_hunter": "Big-win model paper (since 12/22). Long only. Exits when the 5-minute 4-EMA alignment breaks; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_thrust": "Big-win model paper (since 12/22). Long and short. Exits when price closes across the EMA50; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_reclaim": "Big-win model paper (since 12/22). Long only. Exits after two closes below the EMA20; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_retest": "Big-win model paper (since 12/22). Short only. Holds for 48 hours; stop at −250% ROE. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_fan": "Big-win model paper (since 12/22). Short only. Once price has moved 20% in its favor, it exits on an 8% pullback from the best close. Stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_stack": "Big-win model paper (since 12/22). Short only. Once price has moved 20% in its favor, it exits on an 8% pullback from the best close. Stop at −250% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    "roi8_turn": "Big-win model paper (since 12/22). Short only. Once price has moved 20% in its favor, it exits on an 8% pullback from the best close. Stop at −250% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
}
esc = lambda x: html.escape("" if x is None else str(x))


def usd(x, sign=False):
    if x is None:
        return "—"
    x = float(x); a = abs(x)
    s = f"{round(a):,}" if a >= 100 else f"{a:.2f}"
    return ("−" if x < 0 else "+" if sign and x > 0 else "") + "$" + s


def pct(x, d=1, sign=False):
    if x is None:
        return "—"
    x = float(x)
    return ("−" if x < 0 else "+" if sign and x > 0 else "") + f"{abs(x):.{d}f}%"


cls = lambda x: "up" if (x or 0) > 0 else "dn" if (x or 0) < 0 else ""
side = lambda s: "Long" if str(s).upper().startswith("L") else "Short"
hm = lambda s: str(s)[5:16].replace("-", "/", 1) if s else "—"
link = lambda n, alive=True: f'<a class="eng-link{"" if alive else " dead"}" title="{"running" if alive else "stopped"}" href="engine-{esc(n)}.html">{esc(n)}</a>'
status_tag = lambda e: ('<span class="tag acc">live</span>' if e.get("live") else '<span class="tag ok">running</span>' if e.get("running") else '<span class="tag bad">stopped</span>')


def size_tag(e):
    if not e.get("running"):
        return ""
    if e.get("floor"):
        return '<span class="tag wn">floor $20 · 3 slots</span>'
    return '<span class="tag wn">size cut</span>' if e.get("size_state") == "cut" else ""


days_txt = lambda e: "—" if e.get("days") is None else "&lt;1" if e["days"] < 1 else str(round(e["days"]))
wr_txt = lambda e: f'<span class="mut">— ({e["positions"]})</span>' if e["positions"] < 10 else pct(e["win_rate"], 0)
new_tag = lambda e: '<span class="tag acc">new</span>' if e.get("days") is not None and e["days"] < 3 else ""
health_tag = lambda e: '<span class="tag bad">negative balance</span>' if e.get("health") == "negative" else ""
WPG = dt.timezone.utc  # all displayed times are UTC (legacy name kept)


def line_svg(series, zero=None, label="chart"):
    """series: [(color, [[ts, value], ...]), ...] -> inline SVG (same look as nexus.js lineChart)"""
    pts = [p for _, ps in series for p in ps]
    if len(pts) < 2:
        return f'<div class="empty">Not enough points yet ({len(pts)})</div>'
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    if zero is not None:
        y0, y1 = min(y0, zero), max(y1, zero)
    x1 = x1 if x1 > x0 else x0 + 1
    if y1 == y0:
        y0, y1 = y0 - 1, y1 + 1
    r = (y1 - y0) * 0.08; y0 -= r; y1 += r
    W, H, P = 900, 260, 44
    X = lambda x: P + (x - x0) / (x1 - x0) * (W - P - 12); Y = lambda y: 12 + (1 - (y - y0) / (y1 - y0)) * (H - 40)
    g = ""
    for i in range(5):
        v = y0 + (y1 - y0) * i / 4
        g += f'<line x1="{P}" x2="{W-12}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#1E2940"/><text x="{P-6}" y="{Y(v)+4:.1f}" text-anchor="end" fill="#9AA8BF" font-size="11" font-family="JetBrains Mono">{usd(v)}</text>'
    for i in range(6):
        t = x0 + (x1 - x0) * i / 5
        g += f'<text x="{X(t):.1f}" y="{H-8}" text-anchor="middle" fill="#9AA8BF" font-size="11" font-family="JetBrains Mono">{dt.datetime.fromtimestamp(t, WPG).strftime("%m/%d")}</text>'
    if zero is not None:
        g += f'<line x1="{P}" x2="{W-12}" y1="{Y(zero):.1f}" y2="{Y(zero):.1f}" stroke="#475569" stroke-dasharray="4 4"/>'
    for c, ps in series:
        if ps:
            g += f'<polyline fill="none" stroke="{c}" stroke-width="2" points="{" ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in ps)}"/>'
    return f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{g}</svg>'


def bar_svg(rows):
    """rows: [day, median24 (fraction) or None, paper P&L $] -> bars + overlay line (same look as nexus.js barChart)"""
    if not rows:
        return '<div class="empty">No breadth data yet</div>'
    W, H, P, R = 1100, 300, 56, 76; n = len(rows); bw = (W - P - R) / n
    m = max([0.02] + [abs(r[1]) for r in rows if r[1] is not None]); om = max([1] + [abs(r[2]) for r in rows if r[2] is not None])
    mid = 12 + (H - 40) / 2; Yb = lambda v: mid - v / m * (H - 40) / 2; Yo = lambda v: mid - v / om * (H - 40) / 2
    g = f'<line x1="{P}" x2="{W-R}" y1="{mid}" y2="{mid}" stroke="#334155"/>'
    for v in (m, -m):
        g += (f'<text x="{P-6}" y="{Yb(v)+4:.1f}" text-anchor="end" fill="#9AA8BF" font-size="13" font-family="JetBrains Mono">{pct(v*100, 0, True)}</text>'
              f'<text x="{W-R+6}" y="{Yb(v)+4:.1f}" fill="#F5B46A" font-size="13" font-family="JetBrains Mono">{usd(v/m*om, True)}</text>')
    line = []
    for i, (d, v, o) in enumerate(rows):
        x = P + i * bw
        if v is not None:
            y = Yb(v); c = "#4ADE9B" if v > 0.01 else "#F87171" if v < -0.01 else "#64748B"
            g += f'<rect x="{x+bw*0.15:.1f}" y="{min(y, mid):.1f}" width="{bw*0.7:.1f}" height="{max(1, abs(y-mid)):.1f}" fill="{c}" opacity=".75"><title>{d} · median {pct(v*100, 1, True)} · paper P&amp;L {usd(o, True)}</title></rect>'
        if o is not None:
            line.append(f"{x+bw/2:.1f},{Yo(o):.1f}")
        if i % max(1, -(-n // 8)) == 0:
            g += f'<text x="{x+bw/2:.1f}" y="{H-6}" text-anchor="middle" fill="#9AA8BF" font-size="13" font-family="JetBrains Mono">{d[5:].replace("-", "/")}</text>'
    if line:
        g += f'<polyline fill="none" stroke="#F5B46A" stroke-width="2" points="{" ".join(line)}"/>'
    return f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Daily breadth and paper P&amp;L">{g}</svg>'


COLORS = ["#5B9DFF", "#4ADE9B", "#F5B46A", "#C084FC", "#F87171", "#22D3EE"]
top_tag = lambda e: f'<span class="tag">topped up ×{e["deposit_n"]}</span>' if e.get("deposit_n") else ""
crowd_tag = lambda n: '<span class="tag bad">very crowded</span>' if n >= 10 else '<span class="tag wn">crowded</span>' if n >= 5 else ""


def table(head, rows, cards=True):
    th = "".join(f'<th{" class=n" if n else ""}>{h}</th>' for h, n in head)
    return f'<div class="tw"><table class="t{" cards" if cards else ""}"><thead><tr>{th}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def td(v, label=None, n=False, c="", first=False):
    k = " ".join(x for x in ["first" if first else "", "n" if n else "", c] if x)
    return f'<td{f" class={chr(34)}{k}{chr(34)}" if k else ""}{f" data-l={chr(34)}{label}{chr(34)}" if label else ""}>{v}</td>'


def crowd_table(rows, lim):
    if not rows:
        return '<div class="empty">No open paper positions</div>'
    r = ["<tr>" + td(esc(c[0].replace("USDT", "")) + " " + crowd_tag(c[2]), first=True) + td(side(c[1]), "Side") + td(c[2], "Engines", n=True) +
         td(usd(c[5]) if len(c) > 5 else "—", "Margin", n=True) + td(usd(c[6]) if len(c) > 6 else "—", "Notional", n=True) +
         td(", ".join(link(x) for x in (c[4] if len(c) > 4 else [])) or '<span class="mut">none</span>', "Portfolio engines", c="small") + "</tr>" for c in rows[:lim]]
    return (table([("Coin", 0), ("Side", 0), ("Engines", 1), ("Margin", 1), ("Notional", 1), ("Portfolio engines in it", 0)], r) +
            '<p class="mut small">5 or more engines on the same coin and side = crowded; 10 or more = very crowded. Margin is the posted margin of those open positions. Notional is margin × leverage. One move against it hits all of them at once.</p>')


def port_table(P):
    if not P or not P.get("ports"):
        return '<div class="empty">Portfolio data unavailable</div>'
    r = ["<tr>" + td(esc(p["label"]), first=True) +
         td(" · ".join(link(a["engine"]) + (" " + a["side"][0] if a.get("side") else "") for a in p["accounts"]), "Accounts", c="small") +
         td(usd(p["value"]), "Value", n=True) + td(usd(p["realized"], True), "Realized", n=True, c=cls(p["realized"])) +
         td(usd(p["unreal"], True), "Unrealized", n=True, c=cls(p["unreal"])) +
         td(pct((p["value"] - 4000) / 4000 * 100, 1, True), "Return", n=True, c=cls(p["value"] - 4000)) +
         td(pct(p["mdd"]), "Max DD", n=True) + "</tr>" for p in P["ports"]]
    days = max(0, len(P.get("days") or []) - 1)
    return (table([("Composition", 0), ("Accounts", 0), ("Value", 1), ("Realized", 1), ("Unrealized", 1), ("Return", 1), ("Max DD", 1)], r) +
            f'<p class="mut small">Day {days} of the forward test (started {hm(P.get("start_wpg"))} UTC). $1,000 per account; each engine\'s dollars are scaled by '
            "$1,000 ÷ its equity at the start; only entries after the start count. Return is value versus the $4,000 start and includes unrealized P&amp;L. "
            "Max DD is the peak-to-valley of cumulative realized P&amp;L. Value is not a ranking. Funding is booked when a position closes, since 12/18.</p>")


def fam_table(engs):
    r = []
    for f in ["A", "C", "B", "B+", "D", "E", "F", "G", "H"]:
        g = [e for e in engs if e["family"] == f and not e["live"]]
        href = "engines.html?fam=" + quote(f)
        r.append(f'<tr data-href="{href}">' + td(f'<a href="{href}">{esc(f + " · " + FAM[f])}</a>', first=True) + td(len(g), "Engines", n=True) + td(sum(e["running"] for e in g), "Running", n=True) +
                 td(sum(e["net"] >= 1000 for e in g), "$1,000+", n=True) + td(sum(500 <= e["net"] < 1000 for e in g), "$500–1,000", n=True) +
                 td(sum(e["net"] < 500 for e in g), "&lt; $500", n=True) + td(sum(e["big_wins"] for e in g), "Big wins", n=True) + "</tr>")
    return table([("Exit family", 0), ("Engines", 1), ("Running", 1), ("$1,000+", 1), ("$500–1,000", 1), ("&lt; $500", 1), ("Big wins", 1)], r)


def engine_rows(engs):
    rows = sorted([e for e in engs if not e["live"] and e["running"]], key=lambda e: -e["net"])
    out = []
    for e in rows:
        bal = usd(e["net"]) + (' <span class="mut small">*</span>' if e["deposit_n"] else "")
        out.append("<tr>" + td(" ".join(x for x in [link(e["engine"], e.get("live") or e.get("running")), new_tag(e), health_tag(e), size_tag(e), top_tag(e)] if x), first=True) + td(esc(e["family"]), "Exit") +
                   td(esc(e["side"]), "Side") + td(f"<span>{bal}</span>", "Balance", n=True) + td(usd(e["capital"]), "Capital in", n=True) +
                   td(pct(e["roc"], 0, True), "Return on capital", n=True, c=cls(e["roc"])) +
                   td("—" if e["entries_day"] is None else f'{e["entries_day"]:.1f}', "Entries / day", n=True) + td(wr_txt(e), "Win rate", n=True) +
                   td(e["big_wins"], "Big wins", n=True) + td(days_txt(e), "Days", n=True) +
                   td(usd(e["pnl_7d"], True), "7 days", n=True, c=cls(e["pnl_7d"])) + "</tr>")
    return "".join(out), len(rows)


def fill(page, binds, boxes, extra=()):
    s = open(os.path.join(TPL, page + ".html"), encoding="utf-8").read()
    for k, v in binds.items():
        s = re.sub(r'(data-b="%s"[^>]*>)[^<]*(<)' % re.escape(k), lambda m, v=v: m.group(1) + str(v) + m.group(2), s)
    for k, v in boxes.items():
        s = re.sub(r"<!--pre:%s-->.*?<!--/pre:%s-->" % (k, k), lambda m, v=v, k=k: f"<!--pre:{k}-->{v}<!--/pre:{k}-->", s, count=1, flags=re.S)
    for a, b in extra:
        s = s.replace(a, b, 1)
    return s


def write(name, s):
    p = os.path.join(OUT, name)
    open(p + ".tmp", "w", encoding="utf-8").write(s)
    os.replace(p + ".tmp", p)


def run(S, E, P, M, L):
    engs = E["engines"]; paper = [e for e in engs if not e["live"]]; run_ = [e for e in paper if e["running"]]
    G = {"asof": hm(S["generated_wpg"]), "basis": f'paper {S["paper_running"]} of {S["paper_total"]} engines running · live {S["live_running"]} of {S["live_total"]}'}
    f = S.get("feed") or {}
    feed = ("ok", "Feed OK") if f.get("state") == "ok" else ("wn", f"Feed stale {f.get('age_s') or 0}s") if f.get("state") == "stale" else ("bad", "Feed down")
    pills = (f'<span id="pills" class="pills"><span class="pill hide-m">Paper · {S["paper_running"]} of {S["paper_total"]} running</span>'
             f'<span class="pill {"ok" if S["live_running"] else "wn"}">Live · {S["live_running"]} of {S["live_total"]} running</span>'
             f'<span class="pill {feed[0]} hide-m">{feed[1]}</span><span class="pill">Updated {hm(S["generated_wpg"])[6:]} UTC</span></span>')
    PILL = [('<span id="pills" class="pills"><span class="pill">Loading…</span></span>', pills)]
    chart_js = '<div class="empty">Chart draws in the browser</div>'

    # intro
    A = (P.get("ports") or [None])[0]
    acc = {}
    if A:
        for i, a in enumerate(A["accounts"]):
            e = next((x for x in paper if x["engine"] == a["engine"]), {})
            v = a["realized"] + a["unreal"]
            acc[f"acc{i}"] = (f'<span class="{cls(v)}">{usd(v, True)}</span> realized + unrealized on $1,000 since {hm(P.get("start_wpg"))} · ' +
                              ('<span class="tag ok">engine running</span>' if e.get("running") else '<span class="tag bad">engine stopped</span>'))
    days = max(0, len(P.get("days") or []) - 1)
    # 2026-12-21: Composition A vs its start, from the feed (start = value - realized - unrealized = 4 accounts x $1,000)
    a_start = (A["value"] - A["realized"] - A["unreal"]) if A else 0.0
    a_pct = (A["value"] / a_start - 1) * 100 if A and a_start > 0 else None
    a_pct_html = f'<span class="{cls(a_pct)}">{a_pct:+.1f}%</span>' if a_pct is not None else "—"
    write("index.html", fill("index", dict(G, **acc, **{"paper-run": f'{S["paper_running"]} of {S["paper_total"]}', "live-run": f'{S["live_running"]} of {S["live_total"]}',
                                                       "updated": hm(S["generated_wpg"]), "fwd-start": hm(P.get("start_wpg")), "fam-n": sum(e["family"] != "-" for e in paper),
                                                       "port-a": usd(A["value"]) if A else "—", "day-n": days,
                                                       # 2026-12-21 intro redesign: hero button count + entry cards (all from the 5-minute feed)
                                                       "eng-n": S["paper_total"], "port-n": len(P.get("ports") or []) or "—",
                                                       "big-n": f'{sum(e["big_wins"] for e in paper):,}', "big-eng": sum(e["big_wins"] > 0 for e in paper),
                                                       "brk-n": S["brakes"], "floor-n": S["floor"],
                                                       "port-a-pct": a_pct_html, "port-a-start": usd(a_start) if A else "—"}),
                             {"fam": fam_table(engs)}))

    # overview
    al = []
    inport = {a["engine"] for p in P.get("ports", []) for a in p["accounts"]}
    if f.get("state") != "ok":
        al.append(("bad", f"Price feed is {esc(f.get('state'))}: engines that read it cannot enter or manage positions."))
    sp = [n for n in sorted(inport) if any(x["engine"] == n and not x["running"] for x in paper)]
    if sp:
        al.append(("bad", "Stopped engines inside the portfolio forward test: " + ", ".join(link(n) for n in sp) + ". Their compositions earn nothing while they are off."))
    if not S["live_running"]:
        al.append(("wn", 'No live account is running. The four-account portfolio is a paper forward test for now.'))
    so = [e for e in paper if not e["running"] and e["open_n"]]
    if so:
        npos = sum(e["open_n"] for e in so)
        al.append(("wn", f"{len(so)} stopped {'engine' if len(so) == 1 else 'engines'} · {npos} unmanaged {'position' if npos == 1 else 'positions'}: " + ", ".join(f'{link(e["engine"], False)} ({e["open_n"]})' for e in so[:8]) + (" …" if len(so) > 8 else "") + '. <a href="engines.html?status=stopped">Stopped engines</a>'))
    attn = "".join(f'<div class="note {"bad" if k == "bad" else ""}">{t}</div>' for k, t in al) or '<div class="note info">Nothing needs attention.</div>'
    p24 = sum(e["pnl_24h"] or 0 for e in paper); op = sum(e["open_pnl"] or 0 for e in run_)
    cuts = [e for e in run_ if e["size_state"] == "cut"]
    floors = sorted([e for e in run_ if e["floor"]], key=lambda e: e["equity"])
    shown = floors[:8]
    floor_html = (table([("Engine on the floor", 0), ("State", 0), ("Equity", 1)],
                        ["<tr>" + td(link(e["engine"], e.get("running"))) + td(size_tag(e)) + td(usd(e["equity"]), n=True) + "</tr>" for e in shown], cards=False) +
                  (f'<p class="mut small"><a href="risk.html#floorl">All {len(floors)} floors → Risk &amp; Brakes</a></p>' if len(floors) > 8 else "")) if floors else '<div class="empty">No engine on the floor</div>'
    brk = f'<p class="mut small">Size cuts: {len(cuts)}. <a href="risk.html#cutl">Size cuts → Risk &amp; Brakes</a></p>' + floor_html
    m = M.get("meta") or {}
    write("overview.html", fill("overview", dict(G, **{"k-run": f'{len(run_)} / {len(paper)}', "k-live": f'{S["live_running"]} / {S["live_total"]}',
                                                       "k-24": f'<span class="{cls(p24)}">{usd(p24, True)}</span>', "k-open": f'<span class="{cls(op)}">{usd(op, True)}</span>',
                                                       "k-brake": S["brakes"], "k-floor": S["floor"],
                                                       "k-feed": '<span class="up">OK</span>' if f.get("state") == "ok" else f'<span class="dn">{esc(f.get("state"))}</span>',
                                                       "k-med": f'<span class="{cls(m.get("market_med_r24"))}">{pct((m.get("market_med_r24") or 0) * 100, 1, True)}</span>' if m else "—"}),
                                {"attn": attn, "port": port_table(P), "crowd": crowd_table(M.get("crowd") or [], 8), "brk": brk}, PILL))

    # portfolio
    stopped = {e["engine"] for e in paper if not e["running"]}
    bad = [p for p in P.get("ports", []) if any(a["engine"] in stopped for a in p["accounts"])]
    pw = (f'<div class="note bad">{len(bad)} of {len(P["ports"])} compositions contain a stopped engine. Those accounts add no new trades until the engine runs again.</div>' if bad else "")
    ov = [(p, o) for p in P.get("ports", []) for o in p.get("overlap", [])]
    ovh = table([("Composition", 0), ("Coin", 0), ("Side", 0), ("Margin", 1), ("Notional", 1), ("Accounts holding it", 0)],
                ["<tr>" + td(esc(p["label"].split(" ")[0]) + f' <span class="tag {"bad" if len(o[2]) >= 3 else "wn"}">{len(o[2])} accounts</span>', first=True) +
                 td(esc(o[0].replace("USDT", "")), "Coin") + td(side(o[1]), "Side") + td(usd(o[3] if len(o) > 3 else None), "Margin", n=True) +
                 td(usd(o[4] if len(o) > 4 else None), "Notional", n=True) + td(", ".join(link(x) for x in o[2]), "Accounts", c="small") + "</tr>" for p, o in ov]) \
        if ov else '<div class="empty">No coin is held by two accounts of the same composition right now</div>'
    daily = table([("UTC day", 0)] + [(esc(p["label"].split(" ")[0]), 1) for p in P.get("ports", [])],
                  ["<tr>" + td(esc(d)) + "".join(td(usd(p["daily"][i][1], True), n=True, c=cls(p["daily"][i][1])) for p in P["ports"]) + "</tr>" for i, d in enumerate(P.get("days") or [])], cards=False)
    daily += '<p class="mut small">Days are UTC dates (00:00–24:00 UTC).</p>'
    ser = []
    for i, p in enumerate(P.get("ports", [])):
        c = 4000.0; pts = [[P["start"], 4000.0]]
        for d, x in p["daily"]:
            c += x; pts.append([dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() + 86340, c])
        pts.append([P["now"], p["value"]]); ser.append((COLORS[i % 6], sorted(pts)))
    pch = line_svg(ser, 4000, "Composition value") + '<div class="legend">' + "".join(f'<span><i style="background:{c}"></i>{esc(p["label"].split(" ")[0])}</span>' for (c, _), p in zip(ser, P.get("ports", []))) + "</div>"
    pch += f'<p class="mut small">Day {max(0, len(P.get("days") or []) - 1)}: the line has one point per closed day plus the current value.</p>'
    xr = [p for p in P.get("ports", []) if p.get("exposure")]
    expo = table([("Composition", 0), ("Open", 1), ("Margin", 1), ("Margin used", 1), ("Long notional", 1), ("Short notional", 1), ("Net", 1), ("Margin by account", 0)],
                 ["<tr>" + td(esc(p["label"].split(" ")[0]), first=True) + td(p["exposure"]["n"], "Open", n=True) + td(usd(p["exposure"]["margin"]), "Margin", n=True) +
                  td(pct(p["exposure"]["util"]), "Margin used", n=True) + td(usd(p["exposure"]["long"]), "Long notional", n=True, c="up") +
                  td(usd(p["exposure"]["short"]), "Short notional", n=True, c="dn") + td(usd(p["exposure"]["net"], True), "Net", n=True, c=cls(p["exposure"]["net"])) +
                  td(" · ".join(f'{esc(a["engine"])} {usd((a.get("exposure") or {}).get("margin", 0))}' for a in p["accounts"]), "By account", c="small") + "</tr>" for p in xr]) \
        if xr else '<div class="empty">No exposure data</div>'
    write("portfolio.html", fill("portfolio", dict(G, **{"fwd-start": hm(P.get("start_wpg")), "day-n": max(0, len(P.get("days") or []) - 1)}),
                                 {"pwarn": pw, "port": port_table(P), "expo": expo, "overlap": ovh, "pchart": pch, "daily": daily}, PILL))

    # engines
    rows, n = engine_rows(engs)
    tu = [e for e in paper if e["deposit_n"]]; ng = [e for e in paper if e.get("health") == "negative"]
    tsum = (f'{len(tu)} of {len(paper)} engines have been topped up · {usd(sum(e["deposits"] for e in tu))} in {sum(e["deposit_n"] for e in tu)} top-ups in total · '
            f'{len(ng)} with a negative balance (losses larger than the first $1,000; they keep trading on top-ups)')
    write("engines.html", fill("engines", G, {"tb": rows, "topsum": tsum}, PILL + [('<span class="mut small" id="cnt"></span>', f'<span class="mut small" id="cnt">{n} of {len(paper)} paper engines</span>'),
                                                                  ('<span id="gen">—</span>', f'<span id="gen">{hm(E["generated_wpg"])}</span>')]))

    # market
    def mrows(rows, k):
        if not rows:
            return f'<div class="empty">No coin meets the {k} criteria this hour</div>'
        r = ["<tr>" + td(f'{x["rank"]} · {esc(x["sym"].replace("USDT", ""))}' + ("" if x["full"] else ' <span class="mut small">△</span>'), first=True) +
             td(side(x["dir"]), "Direction", c="up" if x["dir"] == "LONG" else "dn") + td(f'{float(x["score"]):.2f}', "Score", n=True) +
             "".join(td(pct(x[k2] * 100, 1, True), lab, n=True, c=cls(x[k2])) for k2, lab in (("r1", "1h"), ("r4", "4h"), ("r24", "24h"), ("r72", "72h"))) +
             td(f'{float(x["vr"]):.1f}', "Vol ×", n=True) + td(f'${x["turn24"] / 1e6:.1f}M', "Turnover", n=True) + td(hm(x.get("since_wpg")), "Listed since", c="mono small") +
             td((f'{len(x["held_by"])} · ' + ", ".join(link(e) for e in x["held_by"][:4]) + (" …" if len(x["held_by"]) > 4 else "")) if x["held_by"] else '<span class="mut">none</span>', "Held by", c="small") + "</tr>"
             for x in rows]
        return table([("# · Coin", 0), ("Direction", 0), ("Score", 1), ("1h", 1), ("4h", 1), ("24h", 1), ("72h", 1), ("Vol ×", 1), ("Turnover 24h", 1), ("Listed since", 0), ("Held by", 0)], r)
    dr = (m.get("dropped") or {}).get("trend", []) + (m.get("dropped") or {}).get("start", [])
    drop = " ".join(f'<span class="tag" title="{esc(d.get("why"))}">{esc(d["sym"].replace("USDT", ""))} {"L" if d["dir"] == "LONG" else "S"}'
                    + (f' · {pct(d["roi"] * 100, 0, True)} at {d.get("lev")}x' if d.get("roi") is not None else "") + "</span>" for d in dr) or '<span class="mut">none this hour</span>'
    write("market.html", fill("market", dict(G, med=f'<span class="{cls(m.get("market_med_r24"))}">{pct((m.get("market_med_r24") or 0) * 100, 1, True)}</span>' if m else "—",
                                             liq=f'{m.get("liquid", "—")} <span class="mut small">of {m.get("universe", "—")}</span>', n=f'{len(M.get("trend") or [])} + {len(M.get("start") or [])}',
                                             scan=hm(m.get("bar_close_wpg")), regime=hm(M.get("regime_last"))),
                              {"trend": mrows(M.get("trend") or [], "trend"), "start": mrows(M.get("start") or [], "start"), "dropped": drop, "breadth": bar_svg(M.get("breadth") or []),
                               "crowd": crowd_table(M.get("crowd") or [], 12)}, PILL))

    # risk
    def rtab(rows, empty):
        return table([("Engine", 0), ("Equity", 1), ("Entry size now", 0)], ["<tr>" + td(link(e["engine"], e.get("running")), first=True) + td(usd(e["equity"]), "Equity", n=True) +
                                                                               td(esc(e["size_text"]), "Entry size", c="small") + "</tr>" for e in rows]) if rows else f'<div class="empty">{empty}</div>'
    cut = [e for e in run_ if e["size_state"] == "cut"]; fl = [e for e in run_ if e["floor"]]
    write("risk.html", fill("risk", dict(G, cut=len(cut), floor=len(fl), upd=hm(E["generated_wpg"])),
                            {"cutl": rtab(cut, "No size cut active"), "floorl": rtab(fl, "No engine below $400")}, PILL))


    for pg in ("research", "methodology", "sitemap", "chart"):
        write(pg + ".html", fill(pg, G, {}, PILL))

    # one pre-rendered page per engine
    for e in engs:
        try:
            d = json.load(open(os.path.join(OUT, "data", "engine", e["engine"] + ".json")))
        except Exception:
            continue
        binds = dict(G, name=esc(d["engine"]), label=esc(d.get("label")), gloss=esc(GLOSS.get(d["engine"], "")), status=" ".join(x for x in [status_tag(d), new_tag(d), health_tag(d), size_tag(d), top_tag(d)] if x),
                     fam=esc(d["family"] + " · " + FAM.get(d["family"], "")), side=esc(d["side"]), start=hm(d.get("start")), net=usd(d["net"]), eq=usd(d["equity"]),
                     dep=f'{usd(d["deposits"])} in {d["deposit_n"]} top-ups' if d["deposit_n"] else "none", wr=wr_txt(d), pos=d["positions"], bigusd=usd(d.get("big_usd"), True),
                     epd="—" if d["entries_day"] is None else f'{d["entries_day"]:.1f}', big=f'{d["big_wins"]} ({d["big_long"]} long)',
                     p7=f'<span class="{cls(d["pnl_7d"])}">{usd(d["pnl_7d"], True)}</span>', p24=f'<span class="{cls(d["pnl_24h"])}">{usd(d["pnl_24h"], True)}</span>',
                     peak=usd(d.get("peak")), size=esc(d.get("size_text") or "—"), exit=esc((d.get("exit_mode") or {}).get("label") or "—"))
        det = "".join(f"<li>{esc(x)}</li>" for x in ((d.get("exit_mode") or {}).get("detail") or []) + ((d.get("entry_size") or {}).get("detail") or [])) or "<li class='mut'>No detail</li>"
        def _px(v):
            return "—" if v is None else "$" + format(float(v), ".4g")
        def _chart(t, open_pos=False):
            from urllib.parse import urlencode
            if open_pos:
                return "chart.html?" + urlencode(dict(engine=d["engine"], symbol=t["symbol"], side=t["side"], open=1,
                    entry_ts=t.get("entry_ts") or "",
                    entry_price=t.get("entry_price") if t.get("entry_price") is not None else "",
                    pnl=t.get("pnl"), roi=t.get("roi"), lev=t.get("lev") or "", kind=t.get("kind") or "", entry_reason=t.get("entry_reason") or "",
                    hold_h=t.get("hold_h") if t.get("hold_h") is not None else "", margin=t.get("margin") if t.get("margin") is not None else "",
                    stake_pct=t.get("stake_pct") if t.get("stake_pct") is not None else ""))
            return "chart.html?" + urlencode(dict(engine=d["engine"], symbol=t["symbol"], side=t["side"],
                entry_ts=t.get("entry_ts") or "", exit_ts=t.get("exit_ts") or "",
                entry_price=t.get("entry_price") if t.get("entry_price") is not None else "",
                exit_price=t.get("exit_price") if t.get("exit_price") is not None else "",
                pnl=t["pnl"], roi=t["roi"], lev=t.get("lev") or "", reason=t.get("reason") or "", kind=t.get("kind") or "", entry_reason=t.get("entry_reason") or "",
                hold_h=t.get("hold_h") if t.get("hold_h") is not None else "", margin=t.get("margin") if t.get("margin") is not None else "",
                stake_pct=t.get("stake_pct") if t.get("stake_pct") is not None else "", no=t.get("no") or ""))
        def _pill(t, label, open_pos=False):
            return (f'<a href="{esc(_chart(t, open_pos))}" style="display:inline-block;padding:2px 8px;border:1px solid '
                    + ("rgba(91,157,255,.55);background:rgba(91,157,255,.12);color:#5B9DFF" if str(t["side"]).upper().startswith("L") else "rgba(229,72,77,.55);background:rgba(229,72,77,.12);color:#ff7a7e")
                    + f';border-radius:6px;font-weight:600;text-decoration:none">{esc(label)}</a>')
        tr = table([("#", 0), ("Coin", 0), ("Side", 0), ("Stake", 1), ("Lev", 1), ("Entered (UTC)", 0), ("Closed (UTC)", 0), ("Hold", 1), ("Entry", 1), ("Exit", 1), ("P&amp;L (ROI)", 1), ("Exit reason", 0)],
                   ["<tr>" + td(str(t.get("no") or ""), "#") +
                    td(f'<a href="{esc(_chart(t))}" style="display:inline-block;padding:2px 8px;border:1px solid ' + ("rgba(91,157,255,.55);background:rgba(91,157,255,.12);color:#5B9DFF" if str(t["side"]).upper().startswith("L") else "rgba(229,72,77,.55);background:rgba(229,72,77,.12);color:#ff7a7e") + f';border-radius:6px;font-weight:600;text-decoration:none">{esc(t["symbol"])}</a>' + (f' <span class="mut small">{t["parts"]} parts</span>' if t["parts"] > 1 else ""), first=True) + td(side(t["side"]), "Side") +
                    td((f'{t["stake_pct"]}%<br><span class="mut small">({usd(t.get("margin"))})</span>' if t.get("stake_pct") is not None else "—"), "Stake", n=True) +
                    td(f'{t["lev"]}x' if t.get("lev") else "—", "Lev", n=True) +
                    td(hm(t["entry"]), "Entered") + td(hm(t["exit"]), "Closed") + td(f'{t["hold_h"]}h', "Hold", n=True) +
                    td(_px(t.get("entry_price")), "Entry", n=True) + td(_px(t.get("exit_price")), "Exit", n=True) +
                    td(usd(t["pnl"], True) + f'<br><span class="small">({pct(t["roi"], 0, True)})</span>', "P&L", n=True, c=cls(t["pnl"])) +
                    td(esc(t["reason"]), "Exit", c="small") + "</tr>" for t in d["trades"][:50]])
        bl = d.get("big_list") or []
        bigs = (f'<p class="small mut">{len(bl)} positions closed at +500% ROE or more · {usd(sum(b["pnl"] for b in bl), True)} in total · held '
                f'{sum(b["hold_h"] for b in bl) / len(bl):.1f} h on average · {len({b["symbol"] for b in bl})} different coins</p>' +
                table([("Coin", 0), ("Side", 0), ("Entered", 0), ("Closed", 0), ("Hold", 1), ("P&amp;L", 1), ("ROE", 1)],
                      ["<tr>" + td(f'<a href="{esc(_chart(b))}" style="display:inline-block;padding:2px 8px;border:1px solid ' + ("rgba(91,157,255,.55);background:rgba(91,157,255,.12);color:#5B9DFF" if str(b["side"]).upper().startswith("L") else "rgba(229,72,77,.55);background:rgba(229,72,77,.12);color:#ff7a7e") + f';border-radius:6px;font-weight:600;text-decoration:none">{esc(b["symbol"].replace("USDT", ""))}</a>', first=True) + td(side(b["side"]), "Side") + td(hm(b["entry"]), "Entered") + td(hm(b["exit"]), "Closed") +
                       td(f'{b["hold_h"]}h', "Hold", n=True) + td(usd(b["pnl"], True), "P&L", n=True, c="up") + td(pct(b["roi"], 0, True), "ROE", n=True, c="up") + "</tr>" for b in bl[:8]])
                + (f'<p class="mut small">Showing 8 of {len(bl)}.</p>' if len(bl) > 8 else "")
                ) if bl else '<div class="empty">No position has closed at +500% ROE yet</div>'
        op = d.get("open") or []
        open_tab = (table([("Coin", 0), ("Side", 0), ("Entered", 0), ("Lev", 1), ("Margin", 1), ("Entry", 1), ("Now", 1), ("Stop", 1), ("P&amp;L", 1), ("ROE", 1)],
                      ["<tr>" + td(_pill(o, o["symbol"], True), first=True) + td(side(o["side"]), "Side") + td(hm(o["entry"]), "Entered") +
                       td(f'{o["lev"]}x' if o.get("lev") else "—", "Lev", n=True) + td(usd(o.get("margin")), "Margin", n=True) +
                       td(_px(o.get("entry_price")), "Entry", n=True) + td(_px(o.get("price")), "Now", n=True) +
                       td(_px(o.get("stop")), "Stop", n=True) + td(usd(o.get("pnl"), True), "P&L", n=True, c=cls(o.get("pnl") or 0)) +
                       td(pct(o.get("roi"), 0, True), "ROE", n=True, c=cls(o.get("roi") or 0)) + "</tr>" for o in op])
                    + '<p class="mut small">Open positions. Click a coin to see it on a chart (entry only, no exit yet).</p>') if op else ""
        curve = line_svg([("#5B9DFF", d.get("curve") or [])], d.get("start_equity") or 1000, "Equity")
        s = fill("engine", binds, {"curve": curve, "bigs": bigs, "exitd": det, "tabc": open_tab + tr + '<p class="mut small">Latest 50 positions shown before scripts run; the Trades tab lists 150.</p>'}, PILL)
        s = s.replace('<body data-page="engine">', f'<body data-page="engine" data-engine="{esc(e["engine"])}">', 1).replace("<title>SignalQuant — Engine</title>", f'<title>SignalQuant — {esc(e["engine"])}</title>', 1)
        write(f'engine-{e["engine"]}.html', s)
