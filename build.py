"""SignalQuant site build (2026-12-15 rebuild after the reviews; user: "로그인은 버튼만 만들어 놓고 처음은 그냥 다 공개야").
Writes plain HTML pages into ./site. Pages carry no numbers of their own except dated research notes:
everything live is drawn by assets/nexus.js from site/data/*.json (export.py, every 5 minutes).
The old design-canvas build is kept as build.py.bak202612150829 (source artboards in ./src).
usage: python build.py"""
import html as htmlmod
import os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site")
V = "20261231a"     # asset version for cache busting (2026-12-31 families G and H, funding text)
SITE = "https://signalquant.app"
GA_ID = "G-T0TSWWYP2H"
# Operator opt-out: open any page once with ?me=1 and this browser is no longer counted (?me=0 counts it again).
GA_OFF = ('<script>(function(){var m=null,ok=false,off=false;try{m=new URLSearchParams(location.search).get("me");'
          'if(m==="1")localStorage.setItem("sq_me","1");if(m==="0")localStorage.removeItem("sq_me");'
          'off=localStorage.getItem("sq_me")==="1";ok=true}catch(e){}'
          f'if(off||m==="1")window["ga-disable-{GA_ID}"]=true;'
          'if(m!=="1"&&m!=="0")return;'
          'function show(){var d=document.createElement("div"),b=document.createElement("button");d.id="sq-me";d.setAttribute("role","status");'
          'd.style.cssText="position:fixed;left:0;right:0;top:0;z-index:9999;background:"+(ok?"#4ADE9B":"#F87171")+";color:#0A0F1C;padding:18px 20px;font:600 18px/1.4 Inter,sans-serif;text-align:center";'
          'd.textContent=!ok?"This browser blocks site storage, so the setting could not be saved.":off?"Done: this browser is no longer counted in Analytics.":"This browser is counted in Analytics again.";'
          'b.textContent="Close";b.style.cssText="margin-left:16px;padding:6px 14px;border:0;border-radius:8px;background:#0A0F1C;color:#fff;font:inherit;font-size:15px;cursor:pointer";'
          'b.onclick=function(){d.remove()};d.appendChild(b);document.body.appendChild(d)}'
          'if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",show);else show()})();</script>')
GA_TAG = (GA_OFF + f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>'
          '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
          f'gtag("js",new Date());gtag("config","{GA_ID}");</script>')

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600'
         '&amp;family=Space+Grotesk:wght@500;700&amp;family=JetBrains+Mono:wght@400;600&amp;display=swap" rel="stylesheet">')
LOGO = ('<a class="logo" href="index.html"><svg aria-hidden="true" width="22" height="22" viewBox="0 0 26 26"><path d="M3 21 L9 9 L14 16 L19 5 L23 12"></path></svg>SignalQuant</a>')
SHOW_SIGNIN = False   # 2026-12-21 David: Sign in button + sign-in dialog hidden during the public preview; set True to bring both back
_LOGIN_DLG = ('<dialog id="login-dlg"><h3>Sign-in is coming</h3><p class="mut" style="margin:10px 0 18px">During the public preview every page is open. '
             'Accounts and sign-in will be added later.</p><form method="dialog"><button class="btn sm">Close</button></form></dialog>')
LOGIN_DLG = _LOGIN_DLG if SHOW_SIGNIN else ""
LOGIN_BTN = '<button class="btn login" data-login>Sign in</button>' if SHOW_SIGNIN else ""

FOOT = ('<footer class="f"><span>SignalQuant · public preview · paper and simulated results are not live results. Research log, not financial advice; nothing here is an offer or a recommendation to trade.</span>'
        '<span>Leveraged futures can lose more than the margin posted. All times are UTC. Table days are UTC dates.</span></footer>')
NAV = [("DECIDE", [("overview", "Overview"), ("portfolio", "Portfolio Lab"), ("engines", "Engines"), ("market", "Market Radar")]),
       ("VERIFY &amp; CONTROL", [("research", "Research Lab"), ("risk", "Risk &amp; Brakes"), ("methodology", "Methodology")])]


def head(title, desc, url=SITE + "/"):
    t, d = htmlmod.escape(title, quote=True), htmlmod.escape(desc, quote=True)
    u = htmlmod.escape(url, quote=True)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#0A0F1C"><meta name="mobile-web-app-capable" content="yes">'
            f'<title>{t}</title><meta name="description" content="{d}">'
            f'<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">'
            f'<meta property="og:type" content="website"><meta property="og:url" content="{u}">'
            f'<meta property="og:image" content="{SITE}/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}">'
            f'<meta name="twitter:image" content="{SITE}/og.png">'
            f'<link rel="icon" href="favicon.svg" type="image/svg+xml">'
            f'{FONTS}<link rel="stylesheet" href="assets/nexus.css?v={V}"><script src="assets/nexus.js?v={V}" defer></script>{GA_TAG}</head>')


def page_js(p):
    return {"live-vs-paper": "live"}.get(p, p)


def console(page, title, desc, body):
    side = "".join(f'<span class="grp">{g}</span>' + "".join(
        f'<a href="{k}.html"{" aria-current=page" if k == page else ""}>{n}</a>' for k, n in items) for g, items in NAV)
    return (head(f"SignalQuant — {title}", desc, f"{SITE}/{page}.html") + f'<body data-page="{page_js(page)}"><header class="top"><div class="top-in">{LOGO}'
            '<div class="pills"><span id="pills" class="pills"><span class="pill">Loading…</span></span>'
            f'{LOGIN_BTN}</div></div></header>'
            f'<div class="shell"><nav class="side" aria-label="Console">{side}</nav><main class="c">{body}</main></div>{FOOT}{LOGIN_DLG}</body></html>')


def h(title, lead, basis=True):
    b = ('<p class="small mut"><span class="tag ok">live data</span> as of <span data-b="asof">—</span> UTC · <span data-b="basis">—</span> · refreshes every 5 minutes</p>'
         if basis is True else f'<p class="small mut"><span class="tag">{basis}</span></p>' if basis else "")
    return f'<div style="display:flex;flex-direction:column;gap:6px"><h1>{title}</h1><p class="lead">{lead}</p>{b}</div>'


def kpi(label, key, sub=""):
    s = f'<span class="small mut">{sub}</span>' if sub else ""
    return f'<div class="kpi"><span class="l">{label}</span><span class="v" data-b="{key}">—</span>{s}</div>'


PAGES = {}

# ------------------------------------------------------------------ intro (public landing)
PAGES["index"] = head("SignalQuant — Many engines, one portfolio",
                      "SignalQuant runs dozens of crypto futures engines on paper, judges each by how it makes money, and forward-tests a fixed four-account portfolio.",
                      SITE + "/") + """
<body data-page="intro"><header class="top"><div class="top-in">""" + LOGO + """
<nav class="pubnav" aria-label="Site"><a href="portfolio.html" data-ga="click_portfolio" data-ga-loc="nav">Portfolio</a><a href="engines.html" data-ga="click_engines" data-ga-loc="nav">Engines</a><a href="risk.html" data-ga="click_risk" data-ga-loc="nav">Risk</a><a href="market.html" data-ga="click_market" data-ga-loc="nav">Market Radar</a><a href="research.html" data-ga="click_research" data-ga-loc="nav">Research Lab</a><a href="methodology.html" data-ga="click_methodology" data-ga-loc="nav">Methodology</a>
<a class="btn sm" href="overview.html" data-ga="click_console" data-ga-loc="header">Open console</a>""" + LOGIN_BTN + """</nav></div></header>
<div class="wrap">
<section class="hero ix-hero">
<span class="eyebrow">CRYPTO FUTURES · MULTI-ENGINE RESEARCH · BYBIT</span>
<h1>Many engines.<br> One portfolio.<br> No chasing.</h1>
<p class="lead ix-one">Dozens of futures engines on paper, judged by <em>how</em> they make money, not by last week's return.</p>
<div class="ctl"><a class="btn pri" href="portfolio.html" data-ga="click_portfolio" data-ga-loc="hero">See the 4-account test</a><a class="btn" href="engines.html" data-ga="click_engines" data-ga-loc="hero"><span>Compare <span data-b="eng-n">—</span> engines</span></a></div>
<p class="small"><span class="tag ok">live data</span> <span class="mut"><span data-b="eng-n">—</span> paper engines on file · every 5 min · updated <span data-b="updated">—</span> UTC</span></p>
<div class="grid ix-kpis">
<a class="kpi ix-lnk" href="portfolio.html" data-ga="click_portfolio" data-ga-loc="kpi_composition_a"><span class="l">Composition A now</span><span class="v"><span data-b="port-a">—</span> <span class="ix-pct" data-b="port-a-pct">—</span></span><span class="small mut">paper · vs <span data-b="port-a-start">—</span> start · day <span data-b="day-n">—</span> · since <span data-b="fwd-start">—</span> · not a ranking</span><span class="ix-go">Portfolio Lab →</span></a>
<a class="kpi ix-lnk" href="portfolio.html" data-ga="click_portfolio" data-ga-loc="kpi_rotation"><span class="l">Rotation rules that lost</span><span class="v">11 of 12</span><span class="small mut">swapping into the last 1–14 days' top engines · measured 12/07 · so compositions stay fixed</span><span class="ix-go">Portfolio Lab →</span></a>
<a class="kpi ix-lnk" href="engines.html" data-ga="click_engines" data-ga-loc="kpi_long_short"><span class="l">Closed at +1,000% ROE or more</span><span class="v">63 long · 4 short</span><span class="small mut">23,087 paper positions of 36 engines (Oct–Dec run) · measured 12/07</span><span class="ix-go">Engines →</span></a>
</div>
<p class="small mut ix-basis">How these are counted: <a href="methodology.html" data-ga="click_methodology" data-ga-loc="kpi_basis">Methodology</a></p>
</section>

<section class="sec ix-entry" aria-label="Start here">
<div class="grid ix-cards">
<a class="card ix-lnk" href="portfolio.html" data-ga="click_portfolio" data-ga-loc="card_portfolio"><span class="eyebrow">PORTFOLIO LAB</span><h3>Can a fixed four-account mix beat chasing the leaderboard?</h3><div class="big" data-b="port-n">—</div><span class="small mut">compositions on paper, left fixed since <span data-b="fwd-start">—</span> UTC</span><span class="ix-go">Open the Portfolio Lab →</span></a>
<a class="card ix-lnk" href="engines.html" data-ga="click_engines" data-ga-loc="card_engines"><span class="eyebrow">ENGINES</span><h3>Which engines earn from a few very large wins?</h3><div class="big" data-b="big-n">—</div><span class="small mut">positions closed at +500% ROE or more, in <span data-b="big-eng">—</span> of <span data-b="eng-n">—</span> paper engines on file, since each started</span><span class="ix-go">Compare the engines →</span></a>
<a class="card ix-lnk" href="risk.html" data-ga="click_risk" data-ga-loc="card_risk"><span class="eyebrow">RISK &amp; BRAKES</span><h3>Which engines are cutting their size right now?</h3><div class="big" data-b="brk-n">—</div><span class="small mut">running engines on a size brake, <span data-b="floor-n">—</span> on the $20 floor · as of <span data-b="updated">—</span> UTC</span><span class="ix-go">See Risk &amp; Brakes →</span></a>
</div>
</section>

<section class="sec" id="accounts">
<h2>Four accounts, four payoff shapes</h2><p class="small"><span class="tag ok">live data</span> <span class="mut">as of <span data-b="updated">—</span> UTC</span></p>
<p class="lead">Accounts are split by how they earn, not by direction. This composition (A) runs as a <strong>paper forward test</strong> next to four alternatives; no live money follows it yet.</p>
<div class="grid">
<div class="card"><span class="eyebrow">ACCOUNT 1</span><h3>Long-term trend</h3><p class="mut">Wide stop, holds the trend to the end. Lives on a few large runs.</p><p class="small" data-b="acc0">—</p><details class="ix-more"><summary>Engine and rules</summary><p class="small"><b>Long ride</b></p><p class="mono small">hunter · long</p></details></div>
<div class="card"><span class="eyebrow">ACCOUNT 2</span><h3>Long-term trend, second signal</h3><p class="mut">Same shape, different signal source, so the big days do not overlap.</p><p class="small" data-b="acc1">—</p><details class="ix-more"><summary>Engine and rules</summary><p class="small"><b>Long ride, another family</b></p><p class="mono small">winfollow_long4 · long</p></details></div>
<div class="card"><span class="eyebrow">ACCOUNT 3</span><h3>Short-term harvest</h3><p class="mut">1R stop, half off at +1.5R. Earns on frequency, not size. No adds.</p><p class="small" data-b="acc2">—</p><details class="ix-more"><summary>Engine and rules</summary><p class="small"><b>Quick-harvest short</b></p><p class="mono small">duet_pre25s5 · short side only in this account</p><p class="mut small">duet enters the hourly trend list, stops at one ATR, takes half at +1.5R and trails the rest. pre25 allows a long only after that coin is up 25% or more in 3 hours; shorts are unchanged. s5 blocks a new short when the market median is −5% or lower.</p></details></div>
<div class="card"><span class="eyebrow">ACCOUNT 4</span><h3>Adaptive long/short</h3><p class="mut">Longs trail 3R and run; shorts trail 1R and bank. One engine, two exits.</p><p class="small" data-b="acc3">—</p><details class="ix-more"><summary>Engine and rules</summary><p class="small"><b>Direction-aware long/short</b></p><p class="mono small">duet_pre25t3 · both</p><p class="mut small">Same duet and pre25 rules. t3 widens the long trail from 1R to 3R; the short still banks at 1R.</p></details></div>
</div>
<details class="ix-more"><summary>The other four compositions (B–E)</summary><p class="mut small">The other four compositions, also on paper and left fixed until the review:</p>
<ul class="mut small" style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:4px">
<li><b>B · 2-1-1</b> — two long rides (hunter, hunter v2 copy), one short (m5m1_gs150) and one long/short (claude ATR F).</li>
<li><b>C · cross-family</b> — one engine from four families: claude ATR F, hunter v2 copy, regime and the G short.</li>
<li><b>D · long ×4</b> — four long rides: hunter, hunter v2, its copy and winfollow long4.</li>
<li><b>E · long/short ×4</b> — four two-sided engines: winfollow ls6, claude ATR F, regime and claude srx.</li>
</ul></details>
<p class="mut small">Each card = realized + unrealized P&amp;L of that account since the start, on $1,000. The Portfolio Lab shows realized and unrealized separately and sums the four accounts.</p>
<p><a href="portfolio.html" data-ga="click_portfolio" data-ga-loc="accounts">See all five compositions in the Portfolio Lab →</a></p>
</section>

<section class="sec">
<h2>Engines are grouped by how they exit</h2><p class="small"><span class="tag ok">live data</span> <span class="mut">as of <span data-b="updated">—</span> UTC</span></p>
<p class="lead">Live count of the <span data-b="fam-n">—</span> classified paper engines (<span data-b="fam-n">—</span> of <span data-b="eng-n">—</span> on file have an exit family; the rest are unclassified). Balances are net of top-ups. Big wins = positions closed at +500% ROE or more since each engine started.</p>
<div class="card" id="fam"><div class="empty">Loading…</div></div>
<p class="mut small">A count of big wins and a balance answer different questions. The balance also includes the losses in between and the size of each entry.</p>
<p class="mut small">The family is the engine's exit rule <em>today</em>. Balances and big wins include results earned under earlier exits — family E switched to the 3R trail on 12/14, so its numbers are not 3R results yet. A row opens that family's engines.</p>
<p><a href="engines.html" data-ga="click_engines" data-ga-loc="families">Browse all engines →</a></p>
</section>

<section class="sec ix-fold" id="what">
<h2>What SignalQuant does</h2>
<p class="ix-key">Run dozens of engines on paper, record every trade, group them by how they earn, put a few into a fixed four-account portfolio, and check any live account trade by trade against its paper engine.</p>
<details class="ix-more"><summary>Read the full research</summary>
<div class="steps">
<div class="step"><b>1 · RUN</b><span>Runs dozens of automated futures engines at the same time, each with its own $1,000 paper account.</span></div>
<div class="step"><b>2 · RECORD</b><span>Keeps every trade of every engine in a ledger you can open: entry, exit, reason, fees.</span></div>
<div class="step"><b>3 · CLASSIFY</b><span>Groups engines by how they earn — how they exit, how often they trade, how big their wins are.</span></div>
<div class="step"><b>4 · ASSIGN</b><span>Places a few proven engines into a fixed four-account portfolio and leaves it alone for four weeks.</span></div>
<div class="step"><b>5 · VERIFY</b><span>When an account trades live, checks it trade by trade against its paper engine and lists every gap.</span></div>
</div>
<p class="mut small">Open the <a href="overview.html" data-ga="click_console" data-ga-loc="what_it_does">console overview</a> to see the engines, the portfolio test and what needs attention right now.</p>
</details>
</section>

<section class="sec ix-fold">
<h2>From idea to live account</h2>
<p class="ix-key">Research, paper, portfolio, live: a change is re-simulated with the engine's own code, traded on paper from $1,000, and reviewed every four weeks before anything goes live.</p>
<details class="ix-more"><summary>Read the full research</summary>
<div class="steps">
<div class="step"><b>01 · RESEARCH</b><span>Re-simulate the change with the engine's code on historical bars. Copies, never edits to a running engine.</span></div>
<div class="step"><b>02 · PAPER</b><span>Every engine and copy trades live prices on paper from $1,000, with a ledger you can audit.</span></div>
<div class="step"><b>03 · PORTFOLIO</b><span>Four accounts, four payoff shapes. Reviewed every four weeks, one change at most.</span></div>
<div class="step"><b>04 · LIVE</b><span>Planned: each live account copies its paper engine exactly — entries, adds, stop price, exits, brakes. <span class="warn">One earlier live account still runs outside this portfolio; no live money follows the four-account test yet.</span></span></div>
</div>
</details>
</section>

<section class="sec ix-fold">
<h2>Long and short are not mirror images</h2><p class="small"><span class="tag">analysis · measured 12/07 · fixed</span></p>
<p class="ix-key">Of positions closed at +1,000% ROE or more, 63 were long and 4 short; longs win less often (30% vs 35%) but far bigger. 36 engines, measured 12/07.</p>
<details class="ix-more"><summary>Read the full research</summary>
<div class="grid2">
<div class="card"><span class="mut small">Positions closed at +1,000% ROE or more</span><div class="big">63 <span class="mut" style="font-size:18px">long</span> vs 4 <span class="mut" style="font-size:18px">short</span></div>
<p class="mut small">This card alone uses +1,000%. Everywhere else a "big win" is +500% ROE or more.</p></div>
<div class="card"><span class="mut small">Win rate</span><div class="big">30% <span class="mut" style="font-size:18px">long</span> vs 35% <span class="mut" style="font-size:18px">short</span></div>
<p class="mut small">Longs win less often but far bigger; shorts win more often but small. Accounts 1 and 2 are both longs for that reason: the portfolio keeps two wide-stop long rides, from different signals, so those rare large runs are not missed.</p></div>
</div>
<div class="grid2">
<div class="card"><h3>Long</h3><p class="mut">Rare, very large wins. Needs wide stops and long holds.</p></div>
<div class="card"><h3>Short</h3><p class="mut">Frequent, small wins. Needs tight stops and a fast harvest.</p></div>
</div>
<p class="mut small">Basis: 23,087 paper positions of 36 engines that ran in Oct–Dec 2026, measured 12/07. ROE = position P&amp;L ÷ its margin, so leverage is included.
Fees and realistic stop fills are booked. Funding is booked when a position closes, since 12/18. Partial closes of one entry count as one position. <a href="methodology.html#numbers" data-ga="click_methodology" data-ga-loc="long_short">How the numbers are counted</a></p>
</details>
</section>

<section class="sec ix-fold">
<h2>What we learned running dozens of engines at once</h2><p class="small"><span class="tag">analysis · measured 12/07 · fixed</span></p>
<p class="ix-key">Rotating into recent winners lost in 11 of 12 rules, the best engines traded 3–14 times a day, and no rule ships without an engine-in-the-loop re-simulation. Measured 12/07.</p>
<details class="ix-more"><summary>Read the full research</summary>
<div class="grid">
<div class="card"><div class="big">11 of 12</div><h3>Rotating into recent winners loses</h3><p class="mut">Swapping into the top engines of the last 1, 3, 7 or 14 days lost in 11 of 12 rotation rules (measured 12/07). By the time an engine tops the board, its big move has passed. Compositions here stay fixed for four weeks.</p></div>
<div class="card"><div class="big">3–14 / day</div><h3>The best engines traded less</h3><p class="mut">On 12/07 the top balances entered 3 to 14 positions a day, and all seven engines above 20 entries a day were in the red. That was one snapshot; the <a href="engines.html">engine table</a> shows today's entries a day next to every result, exceptions included.</p></div>
<div class="card"><div class="big">Engine-in-the-loop</div><h3>No rule ships on a ledger replay</h3><p class="mut">Deleting trades from a ledger ignores the slot each one frees. Every rule change is re-simulated with the engine's own code running, so later entries and exits cascade as they would live.</p></div>
</div>
</details>
</section>

<section class="sec">
<h2>What we show, and what we don't claim</h2>
<div class="card"><ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px">
<li>Paper and live are always labelled. Live figures come from the exchange ledger only.</li>
<li>Fees and realistic stop fills are booked. Funding is booked when a position closes, since 12/18.</li>
<li>Every rule change is dated in each engine's changelog, with a backup of the code it replaced.</li>
<li>Big wins are counted as the way these engines earn, not removed from the results.</li>
<li>All times are UTC. A day on the tables is a UTC date (00:00–24:00 UTC).</li></ul></div>
<p style="font-family:'Space Grotesk',Inter,sans-serif;font-size:24px;margin-top:10px">Judge the portfolio, not the engine of the week.</p>
<div class="ctl"><a class="btn pri" href="overview.html" data-ga="click_console" data-ga-loc="bottom">Open the console</a></div>
</section>
</div>""" + FOOT + LOGIN_DLG + """<script>/* 2026-12-21: GA4 click events of the intro (event = data-ga, location = data-ga-loc) */document.addEventListener("click",function(e){var a=e.target.closest("[data-ga]");if(!a||typeof gtag!=="function")return;gtag("event",a.getAttribute("data-ga"),{location:a.getAttribute("data-ga-loc")||"",link_url:a.getAttribute("href")||"",transport_type:"beacon"});});</script></body></html>"""

# ------------------------------------------------------------------ overview
PAGES["overview"] = console("overview", "Overview", "Paper engines, the portfolio forward test and what needs attention now.",
    h("Overview", "Everything that runs right now, in one place. The four-account portfolio is being tested on paper first; one earlier live account runs outside it.") +
    '<div id="attn" style="display:flex;flex-direction:column;gap:8px"><div class="empty">Loading…</div></div>'
    '<div class="grid">' + kpi("Paper engines running", "k-run") + kpi("Live accounts running", "k-live") +
    kpi("Paper realized, last 24h", "k-24", "closed P&amp;L, rolling 24h, all paper engines") + kpi("Paper unrealized", "k-open", "open positions now") +
    kpi("Size brakes active", "k-brake", "4-step cut after stop clusters") + kpi("Engines below $400", "k-floor", "$20 entries · 3 slots") +
    kpi("Price feed", "k-feed") + kpi("Market median 24h", "k-med", "liquid perps, last hourly scan") + '</div>'
    '<p class="mut small">The 24h figure and the unrealized figure are not a change in net assets, and they are not added together. Funding is in neither. Top-ups are not in the 24h figure.</p>'
    '<section class="card"><div class="card-h"><h2>Portfolio forward test</h2><a href="portfolio.html">Details →</a></div><div id="port"><div class="empty">Loading…</div></div></section>'
    '<div class="grid2"><section class="card"><div class="card-h"><h2>Crowded coins</h2><span class="mut small">one event across many engines is one risk</span></div><div id="crowd"></div></section>'
    '<section class="card"><div class="card-h"><h2>Brakes and floors now</h2><a href="risk.html">Rules →</a></div><div id="brk"></div></section></div>')

# ------------------------------------------------------------------ portfolio
PAGES["portfolio"] = console("portfolio", "Portfolio Lab", "Five fixed four-account compositions under a paper forward test.",
    h("Portfolio Lab", 'Five fixed four-account compositions, $1,000 per account, counted only from entries after <span data-b="fwd-start">—</span> UTC. '
      "Compositions are never re-picked from results; the first review is 01/11.") +
    '<div class="note info">Day <span data-b="day-n">—</span> of the forward test. The first review is 01/11. Until then these values are not a ranking.</div>'
    '<div id="pwarn"></div>'
    '<section class="card"><div class="card-h"><h2>Forward test</h2><span class="mut small">realized + unrealized of new entries · not a ranking</span></div><div id="port"><div class="empty">Loading…</div></div></section>'
    '<section class="card"><div class="card-h"><h2>Exposure now</h2><span class="mut small">open positions entered after the start · scaled like the P&amp;L · notional = margin × leverage</span></div><div id="expo"><div class="empty">Loading…</div></div>'
    '<p class="mut small">Margin used = posted margin ÷ $4,000. Net = long notional − short notional. A large net long means the composition moves with the market; the same coin in two accounts is counted once per account.</p></section>'
    '<section class="card"><div class="card-h"><h2>Same coin inside one composition</h2><span class="mut small">open now · one event across several accounts is one risk</span></div><div id="overlap"><div class="empty">Loading…</div></div>'
    '<p class="mut small">Margin and notional here are scaled by $1,000 ÷ that engine\'s equity at the start, and only inside this composition. Crowded coins on Overview are the raw posted margin of every paper engine.</p></section>'
    '<section class="card"><div class="card-h"><h2>Value over time</h2><span class="mut small">UTC daily close (00:00 UTC)</span></div><div id="pchart"></div></section>'
    '<section class="card"><div class="card-h"><h2>Daily realized</h2></div><div id="daily"></div></section>'
    '<div class="grid2"><section class="card"><h2>Account roles · what qualifies an engine</h2>'
    '<h3>Long ride (×2)</h3><ul class="mut"><li>Stop ROE −125% or wider; holds winners for hours</li><li>Big wins are how it earns — counted, not removed</li><li>The two accounts come from different signal families</li></ul>'
    '<h3>Quick-harvest short</h3><ul class="mut"><li>Tight stop resting on the exchange; half taken at +1.5R</li><li>No adds, no pyramiding</li><li>Not a hedge: trend-holding shorts lost with the longs 12/07–12/14</li></ul>'
    '<h3>Direction-aware long/short</h3><ul class="mut"><li>Different exits per side: longs run, shorts bank</li><li>Earns on both sides over a full review period</li></ul></section>'
    '<section class="card"><h2>Review rules</h2><ul class="mut" style="display:flex;flex-direction:column;gap:6px"><li>Review every 4 weeks; change at most one account.</li><li>Never swap on the last 1–14 days\' rank.</li>'
    '<li>A new engine starts at half size for its first 4 weeks.</li><li>Out-of-cycle stop only past 1.5× the engine\'s worst paper drawdown, or a live/paper gap.</li>'
    '<li>Track every removed engine for 4 more weeks to price the swap.</li></ul>'
    '<details class="fold"><summary>Before the test: the week after the 12/07 proposals</summary>'
    '<p class="mut small">Realized 12/08 00:00 – 12/15 00:00 UTC, engine dollars as booked. Reference only — this is not the forward test.</p>'
    '<div class="tw"><table class="t"><tbody><tr><td>B · 2-1-1</td><td class="n dn">−$682</td></tr><tr><td>C · cross-family</td><td class="n dn">−$325</td></tr>'
    '<tr><td>D · long ×4</td><td class="n dn">−$329</td></tr><tr><td>Short "hedge" m5m1_gs150</td><td class="n dn">−$396</td></tr></tbody></table></div></details></section></div>')

# ------------------------------------------------------------------ engines
PAGES["engines"] = console("engines", "Engines", "Every paper engine with how it earns: exit family, side, entries a day and big wins.",
    h("Engines", "Every paper engine with the columns that describe how it earns. The 7-day column is last on purpose: judge the shape, not the week. Stopped engines are under the Stopped filter.") +
    '<section class="card"><div class="ctl">'
    '<input id="f-q" type="search" placeholder="Search engine" aria-label="Search engine">'
    '<select id="f-fam" aria-label="Exit family"><option value="">All exit families</option></select>'
    '<select id="f-side" aria-label="Side"><option value="">Long + short</option><option value="L">Long only</option><option value="S">Short only</option><option value="L/S">Both sides</option></select>'
    '<div class="seg" id="f-status" role="group" aria-label="Status"><button data-v="running" aria-pressed="true">Running</button><button data-v="stopped" aria-pressed="false">Stopped</button><button data-v="all" aria-pressed="false">All</button></div>'
    '<select id="f-sort" aria-label="Sort"><option value="net">Sort: balance</option><option value="big_wins">Sort: big wins</option><option value="entries_day">Sort: entries a day</option>'
    '<option value="roc">Sort: return on capital</option><option value="days">Sort: days running</option><option value="pnl_7d">Sort: 7 days</option><option value="engine">Sort: name</option></select></div>'
    '<div class="small" style="display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center"><span class="mut">Status:</span>'
    '<span><span class="tag ok">running</span> trading now</span><span><span class="tag bad">stopped</span> no process; keeps its record</span>'
    '<span><span class="tag wn">size cut</span> entries shrunk after a stop cluster</span><span><span class="tag wn">floor $20 · 3 slots</span> balance below $400</span>'
    '<span><span class="tag">topped up ×N</span> refilled with $1,000 N times after falling below $100; it keeps trading, and the losses stay in its balance</span>'
    '<span><span class="tag bad">negative balance</span> lost more than its first $1,000 (account health, separate from running/stopped)</span>'
    '<span><span class="tag acc">new</span> running less than 3 days</span><span><span class="mut">— (n)</span> win rate hidden below 10 closed positions</span></div>'
    '<p class="mut small">Balance = equity minus automatic top-ups (* = topped up). Capital in = $1,000 start + all top-ups. Return on capital = (equity − capital in) ÷ capital in. '
    'A top-up refills $1,000 after the balance falls below $100; the engine keeps trading and the loss stays in the balance. '
    'Funding is booked when a position closes, since 12/18. <a href="methodology.html#numbers">How the numbers are counted</a></p>'
    '<p class="small mut" id="topsum"></p>'
    '<div class="card-h"><span class="mut small" id="cnt"></span><span class="mut small">updated <span id="gen">—</span></span></div>'
    '<div class="tw"><table class="t cards"><thead><tr><th class="sort" data-k="engine">Engine</th><th class="sort" data-k="family">Exit</th><th>Side</th>'
    '<th class="n sort" data-k="net">Balance</th><th class="n sort" data-k="capital">Capital in</th><th class="n sort" data-k="roc">Return on capital</th><th class="n sort" data-k="entries_day">Entries / day</th><th class="n sort" data-k="win_rate">Win rate</th>'
    '<th class="n sort" data-k="big_wins">Big wins</th><th class="n sort" data-k="days">Days</th><th class="n sort" data-k="pnl_7d">7 days</th></tr></thead><tbody id="tb"><tr><td colspan="11"><div class="empty">Loading…</div></td></tr></tbody></table></div>'
    '<p class="mut small">Entries / day = last 7 days. Big wins = positions closed at +500% ROE or more since start. Win rate counts positions (partial closes merged). '
    '7 days = realized over the last 7×24 hours: a large 7-day number is one good or bad week, not a reason to pick the engine — portfolio changes happen only at the 4-week review. Exit families: A 1-min 4-EMA · B 5-min 4-EMA · B+ 5-min + flip · '
    'C partial take-profit + trail + timer · D rev4 own exits · E 3R trail (since 12/14) · F big-win model, own exits (since 12/22) · G chart-pattern match · H fixed stop, target or time limit.</p></section>')

# ------------------------------------------------------------------ engine detail
PAGES["engine"] = console("engine", "Engine", "One engine: equity, exits, entry size, open positions, trades and changelog.",
    '<div id="eng" style="display:flex;flex-direction:column;gap:6px"><a href="engines.html" class="small">← All engines</a><h1 data-b="name">—</h1>'
    '<p class="lead" data-b="label"></p><div data-b="status"></div></div>'
    '<div class="grid">' + kpi("Balance (net of top-ups)", "net") + kpi("Equity", "eq") + kpi("Top-ups", "dep") + kpi("Peak equity", "peak") +
    kpi("Positions", "pos") + kpi("Win rate", "wr") + kpi("Entries / day (7d)", "epd") + kpi("Big wins (+500%)", "big") + kpi("Big wins, total P&amp;L", "bigusd") + kpi("Last 24h", "p24") + kpi("Last 7 days", "p7") +
    kpi("Exit family", "fam") + kpi("Running since", "start") + '</div>'
    '<p class="mut small" data-b="gloss"></p>'
    '<p class="mut small">Fees and realistic stop fills are booked. Funding is booked when a position closes, since 12/18. <a href="methodology.html#numbers">How the numbers are counted</a></p>'
    '<section class="card"><div class="card-h"><h2>Equity</h2><span class="mut small">start + top-ups + realized; dashed line = start</span></div><div id="curve"></div></section>'
    '<div class="grid2"><section class="card"><h2>Exit rule</h2><p data-b="exit"></p><ul id="exitd" class="mut small"></ul></section>'
    '<section class="card"><h2>Entry size now</h2><p data-b="size"></p><p class="mut small">Below a $400 balance every engine enters with $20 and at most 3 slots; '
    'below $100 it is topped up with $1,000; above $400 it returns to its own size and slots.</p></section></div>'
    '<section class="card"><div class="card-h"><h2>How it earns · big wins</h2><span class="mut small">positions closed at +500% ROE or more since start</span></div><div id="bigs"><div class="empty">Loading…</div></div></section>'
    '<section class="card"><div class="seg" id="tabs" role="tablist"><button data-t="open">Open</button><button data-t="trades">Trades</button>'
    '<button data-t="changes">Changelog</button><button data-t="topups">Top-ups</button></div><div id="tabc"></div></section>')

# ------------------------------------------------------------------ live vs paper
PAGES["live-vs-paper"] = console("live-vs-paper", "Live vs Paper", "Live account status and the live-versus-paper gap list.",
    h("Live vs Paper", "Each live account must copy its paper engine exactly: entries, adds, stop price, exits and brakes. A gap means the account trades a different "
      "strategy from the one we evaluated.") +
    '<div class="grid" id="acc"><div class="empty">Loading…</div></div>'
    '<section class="card"><div class="card-h"><h2>Earlier live runs</h2><span class="mut small">exchange-side records kept from before this test</span></div><div id="ledg"></div>'
    '<p class="mut small">Started is UTC. Capital in is the ledger\'s starting equity plus top-ups. Equity − capital in includes open P&amp;L. A zero equity means the stored balance is zero and the trades are kept. Fees and funding are not split out of these exchange ledgers.</p></section>'
    '<section class="card"><h2>Differences, newest first</h2><div id="gap"></div>'
    '<h3>What counts as a difference</h3><ul class="mut small"><li>Missed or extra entry: a paper position with no live twin within 2 minutes, or the reverse</li>'
    '<li>Size: live margin share differs from paper beyond rounding</li><li>Stop: no stop resting on the exchange, or a different price</li>'
    '<li>Exit timing: the exchange stop hit a wick the paper did not, or the reverse</li><li>Brake: a size brake active on one side only</li></ul></section>')

# ------------------------------------------------------------------ research (dated notes, static on purpose)
R = [("duet ×5", "4-step size cut on stop clusters", "6 weeks", "Worse on 5 of 5, −$40 to −$449", "bad", "Rejected"),
     ("duet ×5", "Slots split 3 long / 3 short", "6 weeks", "Worse on 4 of 5; pre25 +$85, drawdown 65% → 43%", "bad", "Rejected"),
     ("duet ×5", "Slots split 2 long / 4 short", "6 weeks", "Worse on 4 of 5; only pre25s5 better, +$103, drawdown 60% → 41%", "bad", "Rejected · not deployed"),
     ("duet ×5", "Long entry = MAJOR_RIDE 1h breakout", "6 weeks", "Worse on 5 of 5, −$19 to −$959", "bad", "Rejected"),
     ("duet ×5", "Long entry = winner-follow signals", "6 weeks", "Worse on 5 of 5, −$265 to −$1,021", "bad", "Rejected"),
     ("rev4_srx", "24h coin block after a losing close", "11/16 – 12/14", "+$503 → −$614; entries 20.1 → 18.4 a day", "bad", "Rejected"),
     ("ladder", "24h coin block after a losing close", "12/07 – 12/14", "$49 → $151 of $1,000; still −85%", "wn", "Not enough"),
     ("adaptive_follow", "Coin block / 3 entries per coin per day", "—", "Replay matched 16 of 257 real entries: result not valid", "", "Undecided · needs a valid re-sim")]
V2 = [("As-is: harvest 1.5R + trail 1R", "$700.59", "−29.9%", "36.2%", 70, "0.70", "−205.64", "−93.72"),
      ("Harvest + trail 2R", "$687.22", "−31.3%", "37.4%", 68, "0.68", "−202.22", "−110.53"),
      ("Harvest + trail 3R (copy duet_pre25t3)", "$1,014.91", "+1.5%", "22.0%", 59, "1.02", "−0.12", "+15.01"),
      ("No harvest + trail 1R", "$659.94", "−34.0%", "39.9%", 70, "0.64", "−251.82", "−88.19"),
      ("No harvest + trail 2R", "$669.73", "−33.0%", "39.0%", 68, "0.67", "−218.92", "−111.38"),
      ("No harvest + trail 3R", "$1,084.52", "+8.5%", "24.1%", 59, "1.10", "+73.11", "+11.43"),
      ("No harvest + 1-min alignment exit", "$778.62", "−22.1%", "29.1%", 70, "0.75", "−133.92", "−87.44")]
CHANGES = [
    ("12/31", "Ledger corrections", "Four copies (qwen_lb, follow_lb, hunter_ls_lb, deepseek_pb) were offline from 11/09 to 12/18 and had booked positions left open in that gap at the 12/18 price. "
     "Those positions are now booked where each engine's own exit rule would have closed them. This lowered the four balances by $1,685 in total. Later entry sizes were not recomputed."),
    ("12/31", "Delisted coins", "Paper positions in a delisted coin are settled at the last traded price by an hourly check. Two positions were settled (gemini_h3, roi8_fan)."),
    ("12/31", "Uptime", "A paper engine whose process dies is restarted automatically, normally within a minute. It keeps its ledger."),
    ("12/30", "Top-ups", "A topped-up engine whose settled balance, top-ups included, is above $2,000 at the daily close returns $1,000. A return is not counted as a loss."),
    ("12/27 – 12/29", "New papers", "Chart-pattern match (family G): 12 engines that compare a coin's recent chart with past charts."),
    ("12/22 – 12/30", "New papers", "Rule variants of running engines: tighter stop with a profit lock, late-chase filter, wide-range filter, pause after a drawdown, $25 cap, and exits on a fixed stop, target or time limit (family H)."),
    ("12/25 – 12/30", "New papers", "Nine variants of the big-win model engines (family F): more trades, other slot counts, position replacement, and an extra re-alignment entry."),
    ("12/18", "Funding", "Exchange funding is booked on paper positions when they close. Holding time before 12/18 carries no funding."),
]
PAGES["research"] = console("research", "Research Lab", "Engine-in-the-loop re-simulations and their verdicts.",
    h("Research Lab", "Every proposed rule is re-simulated with the engine's own code in the loop, on a copy. Ledger replays that just delete trades are not accepted: "
      "they ignore the slot each blocked trade frees.", "dated research notes · 12/13 – 12/31 · not live data") +
    '<section class="card"><div class="card-h"><h2>What changed · 12/18 – 12/31</h2><span class="mut small">dated notes, not live data</span></div>'
    '<div class="tw"><table class="t cards"><thead><tr><th>Date</th><th>Area</th><th>Change</th></tr></thead><tbody>' +
    "".join(f'<tr><td class="first">{a}</td><td data-l="Area">{b}</td><td data-l="Change">{c}</td></tr>' for a, b, c in CHANGES) +
    '</tbody></table></div><p class="mut small">New papers are experiments, not picks. Each starts at $1,000, and most have run for less than two weeks.</p></section>'
    '<section class="card"><div class="card-h"><h2>Re-sims run 12/13 – 12/14</h2><span class="mut small">8 runs · dated notes, not live data</span></div>'
    '<p class="mut small">Each row is the window, the result, and whether that change is in production. A change ships only if it is better on most engines it would apply to.</p>'
    '<div class="tw"><table class="t cards"><thead><tr><th>Engine</th><th>Change tested</th><th>Window</th><th>Result</th><th>In production</th></tr></thead><tbody>' +
    "".join(f'<tr><td class="first">{a}</td><td data-l="Change">{b}</td><td data-l="Window">{c}</td><td data-l="Result">{d}</td><td data-l="In production"><span class="tag {e}">{f}</span></td></tr>' for a, b, c, d, e, f in R) +
    '</tbody></table></div><p class="mut small">"Not deployed" means one engine improved but the family did not. "Undecided" means the re-sim did not reproduce the ledger, so the result is not used.</p></section>'
    '<section class="card"><div class="card-h"><h2>Variant table · duet long exit, one week</h2><span class="mut small">$1,000 start · realistic fills</span></div>'
    '<p class="mut small">Window: one week. Sample: 59–70 positions per case, in the Positions column. In production: the running copy keeps the harvest; the no-harvest rows are not shipped.</p>'
    '<div class="tw"><table class="t cards"><thead><tr><th>Case</th><th class="n">Final</th><th class="n">Return</th><th class="n">Max DD</th><th class="n">Positions</th><th class="n">PF</th><th class="n">Long $</th><th class="n">Short $</th></tr></thead><tbody>' +
    "".join(f'<tr><td class="first">{a}</td><td class="n" data-l="Final">{b}</td><td class="n" data-l="Return">{c}</td><td class="n" data-l="Max DD">{d}</td><td class="n" data-l="Positions">{e}</td>'
            f'<td class="n" data-l="PF">{f}</td><td class="n" data-l="Long $">{g}</td><td class="n" data-l="Short $">{i}</td></tr>' for a, b, c, d, e, f, g, i in V2) +
    '</tbody></table></div><div class="note">Small sample: one week and 59–70 positions per case. The gap between the two 3R rows (PF 1.02 vs 1.10) is within noise. '
    'The running copy keeps the harvest because that rule was chosen before this table; the no-harvest variant is not proven better.</div></section>'
    '<section class="card"><h2>How a re-sim is run</h2><ul class="mut"><li>The engine\'s own code runs on historical bars with realistic stop fills; changed rules cascade into later entries and exits.</li>'
    '<li>A run must first reproduce the real ledger as-is; if it cannot, it is flagged and its result is not used (see adaptive_follow above).</li>'
    '<li>At most two runs at a time on this machine, so live engines are not slowed.</li><li>A winning change goes to a paper copy first, never straight into a running engine.</li></ul></section>')

# ------------------------------------------------------------------ market radar
PAGES["market"] = console("market", "Market Radar", "The hourly trend scan the engines draw from, and the market's breadth.",
    h("Market Radar", "The hourly trend scan the engines read, and the market's breadth.") +
    '<div class="grid">' + kpi("Median 24h, liquid perps", "med") + kpi("Liquid coins scanned", "liq") + kpi("Trend + start lists", "n") + kpi("Last scan (bar close)", "scan", "WebSocket bars · gap-filled") + '</div>'
    '<section class="card"><div class="card-h"><h2>Trend list · this hour</h2><div class="seg" id="dir" role="group" aria-label="Direction">'
    '<button data-v="" aria-pressed="true">All</button><button data-v="LONG" aria-pressed="false">Up</button><button data-v="SHORT" aria-pressed="false">Down</button></div></div>'
    '<div class="ctl"><select id="f-turn" aria-label="Turnover"><option value="0">Any turnover</option><option value="5000000">Turnover ≥ $5M</option><option value="10000000">≥ $10M</option>'
    '<option value="20000000">≥ $20M</option><option value="50000000">≥ $50M</option></select>'
    '<select id="f-held" aria-label="Held"><option value="">Held or not</option><option value="held">Held by an engine</option><option value="none">Not held yet</option></select>'
    '<select id="f-full" aria-label="Criteria"><option value="">Full + relaxed criteria</option><option value="1">Full criteria only</option></select></div>'
    '<p class="mut small">Score = 24h move in σ × efficiency. △ = relaxed criteria. "Held by" = paper engines already in the coin on the same side.</p>'
    '<div id="trend"><div class="empty">Loading…</div></div></section>'
    '<section class="card"><h2>Trend starting</h2><p class="mut small">Score = volume surge × breakout depth.</p><div id="start"></div>'
    '<div class="small"><span class="mut">Dropped this hour: </span><span id="dropped"></span></div></section>'
    '<section class="card"><div class="card-h"><h2>Breadth · last 30 days</h2><span class="mut small">bars: median 24h of all perps at day close · line: paper P&amp;L that day</span></div>'
    '<p class="mut small">Breadth sets size, never direction: regimes flipped within 1.4 days on average. Bands at ±1% mark up / flat / down days. It does not choose long or short. History last updated <span data-b="regime">—</span>.</p>'
    '<div id="breadth"></div></section>'
    '<section class="card"><h2>Crowded coins</h2><div id="crowd"></div></section>')

# ------------------------------------------------------------------ risk
PAGES["risk"] = console("risk", "Risk & Brakes", "Stops, size brakes, floors and top-ups, engine by engine.",
    h("Risk &amp; Brakes", "Stops, size brakes and flips, engine by engine. A brake is switched on only after a re-sim shows it helps that engine.") +
    '<div class="grid"><div class="card"><h3>Shrink, don\'t block</h3><p class="mut">Brakes lower the size of new entries; they never close slots, so the next big run is still taken.</p></div>'
    '<div class="card"><h3>Release fast</h3><p class="mut">A brake ends hours after its trigger and returns straight to full size. Slow recovery kept big wins small in tests.</p></div>'
    '<div class="card"><h3>Per engine</h3><p class="mut">The same 4-step cut helped a 23-engine replay and hurt all five duet engines. No brake is global.</p></div></div>'
    '<section class="card"><h2>Account floor and top-up (all paper engines, since 12/15)</h2><div class="tw"><table class="t"><thead><tr><th>Balance</th><th>Entry size</th><th>Slots</th></tr></thead><tbody>'
    '<tr><td>$400 or more</td><td>The engine\'s own size (2.5% of balance, or its fixed amount)</td><td>Its own (6, or 4 where it had 4)</td></tr>'
    '<tr><td>Below $400</td><td>$20 fixed</td><td>At most 3</td></tr><tr><td>Below $100</td><td colspan="2">Topped up with $1,000 at the next hourly check; top-ups are shown separately and excluded from balances</td></tr>'
    '</tbody></table></div><p class="mut small">Back above $400 the next entry returns to normal size and slots. Not applied to live accounts.</p></section>'
    '<div class="grid2"><section class="card"><div class="card-h"><h2>Size cuts active now</h2><span class="mut small"><span data-b="cut">—</span> engines · <span data-b="upd">—</span></span></div><div id="cutl"></div>'
    '<p class="mut small">4-step cut: 3/4/5/6 stops within 12 h → entries at 80/60/40/20%, back to full 6 h after the last counted stop.</p></section>'
    '<section class="card"><div class="card-h"><h2>Engines on the $400 floor</h2><span class="mut small"><span data-b="floor">—</span> engines</span></div><div id="floorl"></div></section></div>'
    '<section class="card"><div class="card-h"><h2>Stop and brake settings</h2><span class="mut small">as of 12/15 · changes are dated in each engine\'s changelog</span></div>'
    '<div class="tw"><table class="t cards"><thead><tr><th>Engine</th><th>Hard stop</th><th>Exit owner</th><th>Size brake</th><th>Flips</th><th>Evidence</th></tr></thead><tbody>'
    '<tr><td class="first">hunter</td><td data-l="Hard stop">ROE −250% · wick</td><td data-l="Exit">1-min exit manager</td><td data-l="Brake">Soft (1.5% / 1.0%)</td><td data-l="Flips">—</td><td data-l="Evidence">−250% vs −125% re-sim (12/07)</td></tr>'
    '<tr><td class="first">winfollow_long4</td><td data-l="Hard stop">ROE −125% · wick</td><td data-l="Exit">1-min exit manager</td><td data-l="Brake">Soft (1.5% / 1.0%)</td><td data-l="Flips">—</td><td data-l="Evidence">No re-sim of the stop yet</td></tr>'
    '<tr><td class="first">duet ×5</td><td data-l="Hard stop">1R = 2× 1h ATR</td><td data-l="Exit">Own (harvest + trail)</td><td data-l="Brake">None</td><td data-l="Flips">—</td><td data-l="Evidence">4-step cut tested: worse 5/5</td></tr>'
    '<tr><td class="first">hunter_early</td><td data-l="Hard stop">ROE −100% · wick</td><td data-l="Exit">3R manager (12/14)</td><td data-l="Brake">4-step</td><td data-l="Flips">—</td><td data-l="Evidence">3R re-sim on its entries</td></tr>'
    '<tr><td class="first">adaptive_gravity · gemini_h3 · qwen_eg · adaptive_follow</td><td data-l="Hard stop">ROE −125%</td><td data-l="Exit">3R manager (12/14)</td><td data-l="Brake">4-step</td><td data-l="Flips">On (not follow), flip stop −250%</td><td data-l="Evidence">3R re-sim on their entries</td></tr>'
    '<tr><td class="first">qwen</td><td data-l="Hard stop">ROE −125% (was −250%)</td><td data-l="Exit">5-min alignment</td><td data-l="Brake">4-step</td><td data-l="Flips">On, flip stop −250%</td><td data-l="Evidence">Changed on request; no re-sim yet</td></tr>'
    '<tr><td class="first">gemini_mr</td><td data-l="Hard stop">ROE −125%</td><td data-l="Exit">5-min alignment</td><td data-l="Brake">4-step</td><td data-l="Flips">New flips off (12/14)</td><td data-l="Evidence">Flips −$629, win 21%</td></tr>'
    '<tr><td class="first">rev4_srx</td><td data-l="Hard stop">Price stop</td><td data-l="Exit">Own exits</td><td data-l="Brake">4-step</td><td data-l="Flips">New flips off (12/14)</td><td data-l="Evidence">Flips −$333; coin block tested: worse</td></tr>'
    '</tbody></table></div></section>'
    '<section class="card"><h2>Portfolio limits for live (planned)</h2><p class="mut small">Not enforced yet. Values are proposals to settle before a live account follows the portfolio.</p>'
    '<ul class="mut"><li>Combined drawdown that pauses new entries: −20%</li><li>Same coin, same side: at most 2 accounts</li><li>Stale feed or API: pause new entries after 60 s</li><li>Every live position has a resting exchange stop</li></ul></section>')

# ------------------------------------------------------------------ methodology (new)
PAGES["methodology"] = console("methodology", "Methodology", "How SignalQuant counts positions, ROE, balances, big wins and re-simulations.",
    h("Methodology", "How every number on this site is counted, and what it leaves out.", "definitions · updated 12/31") +
    '<section class="card" id="numbers"><h2>Numbers</h2><div class="tw"><table class="t"><tbody>'
    '<tr><td><b>Position</b></td><td>One entry of one coin and side. Partial closes of that entry (a half taken early, the rest trailed) are summed into one position and count as one win or one loss.</td></tr>'
    '<tr><td><b>ROE</b></td><td>Position P&amp;L ÷ the margin it used, in %. Leverage is therefore included: a 2% move at 25× is 50% ROE.</td></tr>'
    '<tr><td><b>Big win</b></td><td>A position closed at +500% ROE or more. One card on the intro uses +1,000% and says so.</td></tr>'
    '<tr><td><b>Balance</b></td><td>Equity minus automatic top-ups. Every paper engine starts at $1,000; when it falls below $100 it is topped up with $1,000 and the top-up is excluded from its balance.</td></tr>'
    '<tr><td><b>Costs</b></td><td>Taker fees are booked on entry and exit. Stops fill with realistic overshoot taken from 1-minute wicks. Funding is booked when a position closes, since 12/18.</td></tr>'
    '<tr><td><b>Entries / day</b></td><td>Positions opened over the last 7 days ÷ 7 (or ÷ days running if younger).</td></tr>'
    '<tr><td><b>Days and times</b></td><td>UTC. A day on the tables is a UTC date (00:00–24:00 UTC).</td></tr>'
    '<tr><td><b>Engine counts</b></td><td>The dataset behind the long/short findings has 36 engines that ran in Oct–Dec. The console counts every paper engine that has a ledger, including stopped originals and copies, and says how many are running.</td></tr>'
    '</tbody></table></div></section>'
    '<section class="card"><h2>Exit families</h2><div class="tw"><table class="t"><tbody>'
    '<tr><td><b>A</b></td><td>Exit when the 1-minute 4-EMA alignment breaks (a shared 1-minute exit manager), plus the hard stop.</td></tr>'
    '<tr><td><b>B</b></td><td>Exit when the 5-minute 4-EMA alignment ends, plus the hard stop.</td></tr>'
    '<tr><td><b>B+</b></td><td>As B, and a stopped position may flip into the opposite side.</td></tr>'
    '<tr><td><b>C</b></td><td>Partial take-profit, then a trailing stop and a time limit.</td></tr>'
    '<tr><td><b>D</b></td><td>rev4\'s own exits: price stop, 1-hour EMA20/50, 48-hour and range end, trail, flip.</td></tr>'
    '<tr><td><b>E</b></td><td>3R trail (since 12/14): R = 2× the 1-hour ATR; stop 1R, half off at +1.5R, runner trails 3R on longs and 1R on shorts; hard stop kept.</td></tr>'
    '<tr><td><b>F</b></td><td>Big-win model (since 12/22): eight papers and their variants that trade only the signals a weekly-refit model rates most likely to reach +500% ROE. Each has its own exit (5-minute 4-EMA, EMA20, EMA50, 48-hour hold or an 8% pullback) and a stop at −125% or −250% ROE; see each engine\'s page. </td></tr>'
    '<tr><td><b>G</b></td><td>Chart-pattern match (since 12/27): compares a coin\'s recent chart with past charts. Most exit at a fixed target, a −300% ROE stop or after 24 hours; the EMA versions exit with the 5-minute alignment, and one follows the exits of the engine it copies.</td></tr>'
    '<tr><td><b>H</b></td><td>A fixed stop plus a fixed target, a trail or a time limit of 24 to 48 hours. Most of these take their signals from another engine or from the trend list.</td></tr>'
    '</tbody></table></div><p class="mut small">The family list is kept by hand: it was set on 12/15 from each engine\'s last 7 days of exit reasons and is updated when an engine\'s exit rule changes. '
    'A new engine is not published until it has a family and a description. Records include results earned under earlier exits.</p></section>'
    '<section class="card"><h2>Brakes, floor and top-up</h2><div class="tw"><table class="t"><thead><tr><th>Rule</th><th>Trigger</th><th>Effect</th><th>Ends</th></tr></thead><tbody>'
    '<tr><td><b>4-step size cut</b></td><td>3 / 4 / 5 / 6 stops within 12 hours</td><td>New entries at 80 / 60 / 40 / 20% of normal size; slots stay open</td><td>6 hours after the stop that set the step</td></tr>'
    '<tr><td><b>Soft cut</b> (hunter, winfollow and a few others)</td><td>Stop cluster</td><td>Entry share 2.5% → 1.5% → 1.0%</td><td>Hours after the trigger</td></tr>'
    '<tr><td><b>$400 floor</b></td><td>Balance below $400</td><td>$20 per entry, at most 3 slots</td><td>Next entry after the balance is back at $400</td></tr>'
    '<tr><td><b>Top-up</b></td><td>Balance below $100 at the hourly check</td><td>+$1,000, recorded and excluded from the balance</td><td>Returned $1,000 at a time when the settled balance, top-ups included, is above $2,000 at the daily close</td></tr>'
    '<tr><td><b>Hard stop</b></td><td>Per engine (ROE −100% to −250%, or a price stop)</td><td>Closes the position on a 1-minute wick</td><td>—</td></tr>'
    '</tbody></table></div><p class="mut small">Brakes are switched on per engine only where a re-sim showed they help; current state per engine is on <a href="risk.html">Risk &amp; Brakes</a>.</p></section>'
    '<section class="card"><h2>Re-simulation, not replay</h2><p class="mut">A ledger replay deletes trades a new rule would have blocked, but keeps every other trade as it was. That ignores the slot each blocked trade frees and the later entries that slot would have taken. '
    'SignalQuant re-runs the engine\'s own code on historical bars, so every change cascades. A run must reproduce the real ledger as-is before its result is used.</p></section>'
    '<section class="card"><h2>Portfolio forward test</h2><p class="mut">Five compositions were fixed on 12/15 04:21 UTC and are never re-picked from results. Each account is $1,000 following one paper engine (optionally one side of it). '
    'Only positions entered after the start count; an engine\'s dollars are scaled by $1,000 ÷ its equity at the start so engines of different balances weigh the same. The first review is 01/11.</p></section>')

# ------------------------------------------------------------------ sitemap
PAGES["sitemap"] = console("sitemap", "Sitemap", "All pages.",
    h("Sitemap", "All pages of the public preview.") + '<section class="card"><ul>' +
    '<li><a href="index.html">Intro</a></li>' + "".join(f'<li><a href="{k}.html">{n}</a></li>' for _, it in NAV for k, n in it) + "</ul></section>")

FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 26"><rect width="26" height="26" rx="6" fill="#0A0F1C"/>'
           '<path d="M3 21 L9 9 L14 16 L19 5 L23 12" fill="none" stroke="#5B9DFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')

if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    for f in ("nexus.css", "nexus.js"):
        shutil.copy(os.path.join(HERE, "assets", f), os.path.join(OUT, "assets", f))
    open(os.path.join(OUT, "favicon.svg"), "w").write(FAVICON)
    og = os.path.join(HERE, "assets", "og.png")
    if os.path.exists(og):
        shutil.copy(og, os.path.join(OUT, "og.png"))
    open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nAllow: /\n")
    # extensionless aliases (reviewers guessed /portfolio, /engines, /methodology, /console ...): folder/index.html that redirects
    for alias, target in {"overview": "overview", "portfolio": "portfolio", "engines": "engines", "engine": "engine", "market": "market",
                          "methodology": "methodology", "research": "research", "risk": "risk", "console": "overview", "sitemap": "sitemap"}.items():
        os.makedirs(os.path.join(OUT, alias), exist_ok=True)
        open(os.path.join(OUT, alias, "index.html"), "w").write(
            f'<!doctype html><meta charset="utf-8"><title>SignalQuant</title><meta http-equiv="refresh" content="0; url=/{target}.html">'
            f'<script>location.replace("/{target}.html"+location.search)</script><a href="/{target}.html">SignalQuant {target}</a>')
    for name, target in (("radar.html", "market.html"),):
        open(os.path.join(OUT, name), "w").write(
            f'<!doctype html><meta charset="utf-8"><title>SignalQuant</title><meta http-equiv="refresh" content="0; url=/{target}">'
            f'<script>location.replace("/{target}"+location.search+location.hash)</script><a href="/{target}">SignalQuant</a>')
    import re
    IDS = ["expo", "topsum", "bigs", "attn", "port", "crowd", "brk", "pwarn", "overlap", "daily", "tb", "trend", "start", "dropped", "cutl", "floorl", "acc", "ledg", "gap", "fam", "exitd", "tabc", "pchart", "breadth", "curve"]
    os.makedirs(os.path.join(HERE, "tpl"), exist_ok=True)
    for name, html in PAGES.items():
        if name == "live-vs-paper":
            continue  # hidden 2026-12-17
        for i in IDS:
            html = re.sub(r'(id="%s"[^>]*>)(<div class="empty">Loading…</div>|<tr><td colspan="\d+"><div class="empty">Loading…</div></td></tr>|)' % i,
                          lambda m, i=i: m.group(1) + "<!--pre:%s-->" % i + m.group(2) + "<!--/pre:%s-->" % i, html, count=1)
        open(os.path.join(HERE, "tpl", name + ".html"), "w", encoding="utf-8").write(html)
        open(os.path.join(OUT, name + ".html"), "w", encoding="utf-8").write(html)
        print("built", name + ".html")
    # re-apply the latest numbers right away (otherwise the pages show "—" until the next 5-minute export)
    try:
        import json, prerender
        J = lambda n: json.load(open(os.path.join(OUT, "data", n)))
        L = J("live.json")
        prerender.run(J("status.json"), J("engines.json"), J("portfolio.json"), J("market.json"), dict(accounts=L["accounts"], live_engines=L.get("live_engines") or []))
        print("prerendered from site/data")
    except Exception as ex:
        print("prerender skipped:", ex)
