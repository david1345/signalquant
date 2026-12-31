/* SignalQuant pages (2026-12-15 rebuild): every number on the page comes from /data/*.json written by export.py every 5 minutes. */
(function () {
  "use strict";
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = (x) => (x == null || isNaN(x) ? null : Number(x));
  const usd = (x, sign) => {
    x = num(x); if (x == null) return "—";
    const s = Math.abs(x) >= 100 ? Math.round(Math.abs(x)).toLocaleString("en-US") : Math.abs(x).toFixed(2);
    return (x < 0 ? "−" : sign && x > 0 ? "+" : "") + "$" + s;
  };
  const pct = (x, d, sign) => { x = num(x); if (x == null) return "—"; return (x < 0 ? "−" : sign && x > 0 ? "+" : "") + Math.abs(x).toFixed(d == null ? 1 : d) + "%"; };
  const cls = (x) => (num(x) > 0 ? "up" : num(x) < 0 ? "dn" : "");
  const sideTxt = (s) => (String(s).toUpperCase().startsWith("L") ? "Long" : "Short");
  const fam = { A: "1-min 4-EMA", B: "5-min 4-EMA", "B+": "5-min + flip", C: "Partial TP + trail + timer", D: "rev4 own exits", E: "3R trail", F: "Big-win model, own exits", G: "Chart-pattern match", H: "Fixed stop, target or time limit", "-": "Unclassified" };
  const gloss = {
    hunter: "Wide stop, holds the trend to the end. Lives on a few large runs. Long only.",
    winfollow_long4: "Same long-ride shape as hunter, from a different signal, so the big days do not overlap.",
    duet_pre25s5: "duet enters the hourly trend list, stops at one ATR, takes half at +1.5R and trails the rest. pre25 allows a long only after that coin is up 25% or more in 3 hours; shorts are unchanged. s5 blocks a new short when the market median is −5% or lower. This portfolio account follows the short side only.",
    duet_pre25t3: "Same duet and pre25 rules. t3 widens the long trail from 1R to 3R; the short still banks at 1R.",
    roi8_h3: "Big-win model paper (since 12/22). Long only. Exits when the 5-minute 4-EMA alignment breaks; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_hunter: "Big-win model paper (since 12/22). Long only. Exits when the 5-minute 4-EMA alignment breaks; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_thrust: "Big-win model paper (since 12/22). Long and short. Exits when price closes across the EMA50; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_reclaim: "Big-win model paper (since 12/22). Long only. Exits after two closes below the EMA20; stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_retest: "Big-win model paper (since 12/22). Short only. Holds for 48 hours; stop at −250% ROE. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_fan: "Big-win model paper (since 12/22). Short only. Once price has moved 20% in its favor, it exits on an 8% pullback from the best close. Stop at −125% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_stack: "Big-win model paper (since 12/22). Short only. Once price has moved 20% in its favor, it exits on an 8% pullback from the best close. Stop at −250% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
    roi8_turn: "Big-win model paper (since 12/22). Short only. Once price has moved 20% in its favor, it exits on an 8% pullback from the best close. Stop at −250% ROE. Any position still open after 48 hours is closed. A model refit every week on the last 56 days scores each entry signal by its chance of reaching +500% ROE; only the highest scores are traded.",
  };
  const COLORS = ["#5B9DFF", "#4ADE9B", "#F5B46A", "#C084FC", "#F87171", "#22D3EE"];
  const cache = {};
  function load(name) {
    if (!cache[name]) cache[name] = fetch("data/" + name + "?t=" + Math.floor(Date.now() / 60000)).then((r) => { if (!r.ok) throw new Error(name + " " + r.status); return r.json(); });
    return cache[name];
  }
  function fail(el, err) { if (el) el.innerHTML = '<div class="note bad">Data could not be loaded (' + esc(err.message || err) + "). The export runs every 5 minutes; try again shortly.</div>"; }
  function bind(map) { Object.entries(map).forEach(([k, v]) => $$('[data-b="' + k + '"]').forEach((el) => (el.innerHTML = v))); }
  const hm = (s) => (s ? String(s).slice(5, 16).replace("-", "/") : "—");

  /* ---------- header: status pills + login ---------- */
  function header() {
    const dlg = $("#login-dlg");
    $$("[data-login]").forEach((b) => b.addEventListener("click", () => { if (dlg && dlg.showModal) dlg.showModal(); else alert("Sign-in is coming soon. The console is public for now."); }));
    load("status.json").then((s) => {
      const f = s.feed || {};
      const feed = f.state === "ok" ? ["ok", "Feed OK"] : f.state === "stale" ? ["wn", "Feed stale " + (f.age_s || 0) + "s"] : ["bad", "Feed down"];
      const age = Math.round((Date.now() / 1000 - s.generated_at) / 60);
      const data = age > 15 ? ["wn", "Data " + age + " min old"] : ["", "Updated " + hm(s.generated_wpg).slice(6) + " UTC"];
      bind({ asof: hm(s.generated_wpg), basis: "paper " + s.paper_running + " of " + s.paper_total + " engines running · live " + s.live_running + " of " + s.live_total });
      const el = $("#pills"); if (!el) return;
      el.innerHTML =
        '<span class="pill hide-m">Paper · ' + s.paper_running + " of " + s.paper_total + " running</span>" +
        '<span class="pill ' + (s.live_running ? "ok" : "wn") + '">Live · ' + s.live_running + " of " + s.live_total + " running</span>" +
        '<span class="pill ' + feed[0] + ' hide-m">' + feed[1] + "</span>" +
        '<span class="pill ' + data[0] + '">' + data[1] + "</span>";
    }).catch(() => { const el = $("#pills"); if (el) el.innerHTML = '<span class="pill bad">Data unavailable</span>'; });
  }

  /* ---------- tiny SVG charts ---------- */
  function lineChart(series, o) {
    o = Object.assign({ w: 900, h: 260, pad: 44, zero: null, ylab: (v) => usd(v), xlab: (t) => new Date(t * 1000).toLocaleDateString("en-CA", { month: "2-digit", day: "2-digit", timeZone: "UTC" }) }, o || {});
    const pts = series.flatMap((s) => s.pts); if (!pts.length) return '<div class="empty">No data yet</div>';
    let x0 = Math.min(...pts.map((p) => p[0])), x1 = Math.max(...pts.map((p) => p[0])), y0 = Math.min(...pts.map((p) => p[1])), y1 = Math.max(...pts.map((p) => p[1]));
    if (o.zero != null) { y0 = Math.min(y0, o.zero); y1 = Math.max(y1, o.zero); }
    if (x1 === x0) x1 = x0 + 1; if (y1 === y0) { y1 += 1; y0 -= 1; }
    const yr = (y1 - y0) * 0.08; y0 -= yr; y1 += yr;
    const W = o.w, H = o.h, P = o.pad, X = (x) => P + ((x - x0) / (x1 - x0)) * (W - P - 12), Y = (y) => 12 + (1 - (y - y0) / (y1 - y0)) * (H - 12 - 28);
    let g = "";
    for (let i = 0; i <= 4; i++) { const v = y0 + ((y1 - y0) * i) / 4, y = Y(v); g += '<line x1="' + P + '" x2="' + (W - 12) + '" y1="' + y + '" y2="' + y + '" stroke="#1E2940"/><text x="' + (P - 6) + '" y="' + (y + 4) + '" text-anchor="end" fill="#9AA8BF" font-size="11" font-family="JetBrains Mono">' + esc(o.ylab(v)) + "</text>"; }
    for (let i = 0; i <= 5; i++) { const t = x0 + ((x1 - x0) * i) / 5; g += '<text x="' + X(t) + '" y="' + (H - 8) + '" text-anchor="middle" fill="#9AA8BF" font-size="11" font-family="JetBrains Mono">' + esc(o.xlab(t)) + "</text>"; }
    if (o.zero != null) g += '<line x1="' + P + '" x2="' + (W - 12) + '" y1="' + Y(o.zero) + '" y2="' + Y(o.zero) + '" stroke="#475569" stroke-dasharray="4 4"/>';
    series.forEach((s) => { if (!s.pts.length) return; g += '<polyline fill="none" stroke="' + s.color + '" stroke-width="2" points="' + s.pts.map((p) => X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join(" ") + '"/>'; });
    return '<svg class="chart" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(o.label || "chart") + '">' + g + "</svg>";
  }
  function barChart(rows, o) {
    /* rows: [label, value, overlay]; bars = value (left axis %), dots/line = overlay ($, right axis) */
    o = Object.assign({ w: 1100, h: 300 }, o || {});
    if (!rows.length) return '<div class="empty">No data yet</div>';
    const W = o.w, H = o.h, P = 56, R = 76, n = rows.length, bw = (W - P - R) / n;
    const vs = rows.map((r) => r[1]).filter((v) => v != null), m = Math.max(0.02, ...vs.map((v) => Math.abs(v)));
    const ov = rows.map((r) => r[2]).filter((v) => v != null), om = Math.max(1, ...ov.map((v) => Math.abs(v)));
    const mid = 12 + (H - 40) / 2, Yb = (v) => mid - (v / m) * ((H - 40) / 2), Yo = (v) => mid - (v / om) * ((H - 40) / 2);
    let g = '<line x1="' + P + '" x2="' + (W - R) + '" y1="' + mid + '" y2="' + mid + '" stroke="#334155"/>';
    [m, -m].forEach((v) => { g += '<text x="' + (P - 6) + '" y="' + (Yb(v) + 4) + '" text-anchor="end" fill="#9AA8BF" font-size="13" font-family="JetBrains Mono">' + pct(v * 100, 0, true) + '</text><text x="' + (W - R + 6) + '" y="' + (Yo(v / m * om) + 4) + '" fill="#F5B46A" font-size="13" font-family="JetBrains Mono">' + usd(v / m * om, true) + "</text>"; });
    [0.01, -0.01].forEach((v) => { if (v < m) g += '<line x1="' + P + '" x2="' + (W - R) + '" y1="' + Yb(v) + '" y2="' + Yb(v) + '" stroke="#1E2940" stroke-dasharray="3 4"/>'; });
    let line = [];
    rows.forEach((r, i) => {
      const x = P + i * bw;
      if (r[1] != null) { const y = Yb(r[1]); const c = r[1] > 0.01 ? "#4ADE9B" : r[1] < -0.01 ? "#F87171" : "#64748B"; g += '<rect x="' + (x + bw * 0.15) + '" y="' + Math.min(y, mid) + '" width="' + bw * 0.7 + '" height="' + Math.max(1, Math.abs(y - mid)) + '" fill="' + c + '" opacity=".75"><title>' + esc(r[0]) + " · median " + pct(r[1] * 100, 1, true) + (r[2] != null ? " · paper P&L " + usd(r[2], true) : "") + "</title></rect>"; }
      if (r[2] != null) line.push((x + bw / 2).toFixed(1) + "," + Yo(r[2]).toFixed(1));
      if (i % Math.ceil(n / 8) === 0) g += '<text x="' + (x + bw / 2) + '" y="' + (H - 6) + '" text-anchor="middle" fill="#9AA8BF" font-size="13" font-family="JetBrains Mono">' + esc(String(r[0]).slice(5).replace("-", "/")) + "</text>";
    });
    if (line.length) g += '<polyline fill="none" stroke="#F5B46A" stroke-width="2" points="' + line.join(" ") + '"/>';
    return '<svg class="chart" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(o.label || "chart") + '">' + g + "</svg>";
  }

  /* ---------- shared bits ---------- */
  const statusTag = (e) => (e.live ? '<span class="tag acc">live</span>' : e.running ? '<span class="tag ok">running</span>' : '<span class="tag bad">stopped</span>');
  const sizeTag = (e) => !e.running ? "" : e.floor ? '<span class="tag wn" title="balance below $400">floor $20 · 3 slots</span>' : e.size_state === "cut" ? '<span class="tag wn" title="' + esc(e.size_text) + '">size cut</span>' : "";
  const engLink = (n, alive = true) => '<a class="eng-link' + (alive ? "" : " dead") + '" title="' + (alive ? "running" : "stopped") + '" href="engine-' + encodeURIComponent(n) + '.html">' + esc(n) + "</a>";
  const daysTxt = (e) => (e.days == null ? "—" : e.days < 1 ? "&lt;1" : String(Math.round(e.days)));
  const wrTxt = (e) => (e.positions < 10 ? '<span class="mut" title="fewer than 10 closed positions">— (' + e.positions + ")</span>" : pct(e.win_rate, 0));
  const newTag = (e) => (e.days != null && e.days < 3 ? '<span class="tag acc" title="running less than 3 days">new</span>' : "");
  const healthTag = (e) => (e.health === "negative" ? '<span class="tag bad" title="balance net of top-ups is below zero">negative balance</span>' : "");
  const topTag = (e) => (e.deposit_n ? '<span class="tag" title="' + usd(e.deposits) + ' of top-ups">topped up ×' + e.deposit_n + "</span>" : "");
  const crowdTag = (n) => (n >= 10 ? '<span class="tag bad">very crowded</span>' : n >= 5 ? '<span class="tag wn">crowded</span>' : "");
  function crowdTable(rows, lim) {
    if (!rows || !rows.length) return '<div class="empty">No open paper positions</div>';
    return '<div class="tw"><table class="t cards"><thead><tr><th>Coin</th><th>Side</th><th class="n">Engines</th><th class="n">Margin</th><th class="n">Notional</th><th>Portfolio engines in it</th></tr></thead><tbody>' +
      rows.slice(0, lim || 12).map((c) => '<tr><td class="first">' + esc(c[0].replace("USDT", "")) + " " + crowdTag(c[2]) + '</td><td data-l="Side">' + sideTxt(c[1]) + '</td><td class="n" data-l="Engines">' + c[2] +
        '</td><td class="n" data-l="Margin">' + (c.length > 5 ? usd(c[5]) : "—") + '</td><td class="n" data-l="Notional">' + (c.length > 6 ? usd(c[6]) : "—") +
        '</td><td data-l="Portfolio engines" class="small">' + ((c[4] || []).length ? (c[4] || []).map(engLink).join(", ") : '<span class="mut">none</span>') + "</td></tr>").join("") +
      '</tbody></table></div><p class="mut small">5 or more engines on the same coin and side = crowded; 10 or more = very crowded. Margin is the posted margin of those open positions. Notional is margin × leverage. One move against it hits all of them at once.</p>';
  }
  function famTable(engs, el) {
    const order = ["A", "C", "B", "B+", "D", "E", "F", "G", "H"], big = {}, rows = order.map((f) => {
      const g = engs.filter((e) => e.family === f && !e.live); const b = g.reduce((a, e) => a + e.big_wins, 0); big[f] = b;
      return [f, g.length, g.filter((e) => e.net >= 1000).length, g.filter((e) => e.net >= 500 && e.net < 1000).length, g.filter((e) => e.net < 500).length, b, g.filter((e) => e.running).length];
    });
    el.innerHTML = '<div class="tw"><table class="t cards"><thead><tr><th>Exit family</th><th class="n">Engines</th><th class="n">Running</th><th class="n">$1,000+</th><th class="n">$500–1,000</th><th class="n">&lt; $500</th><th class="n">Big wins</th></tr></thead><tbody>' +
      rows.map((r) => { const href = "engines.html?fam=" + encodeURIComponent(r[0]); return '<tr data-href="' + href + '"><td class="first"><a href="' + href + '">' + esc(r[0] + " · " + fam[r[0]]) + '</a></td><td class="n" data-l="Engines">' + r[1] + '</td><td class="n" data-l="Running">' + r[6] + '</td><td class="n" data-l="$1,000+">' + r[2] + '</td><td class="n" data-l="$500–1,000">' + r[3] + '</td><td class="n" data-l="< $500">' + r[4] + '</td><td class="n" data-l="Big wins">' + r[5] + "</td></tr>"; }).join("") + "</tbody></table></div>";
  }

  /* ---------- pages ---------- */
  const pages = {};

  pages.intro = function () {
    Promise.all([load("status.json"), load("engines.json"), load("portfolio.json")]).then(([s, E, P]) => {
      const paper = E.engines.filter((e) => !e.live);
      const days = Math.max(0, (P.days || []).length - 1);
      const Aport = (P.ports || [])[0];
      bind({
        "paper-run": s.paper_running + " of " + s.paper_total, "live-run": s.live_running + " of " + s.live_total,
        "updated": hm(s.generated_wpg), "fwd-start": hm(P.start_wpg), "fam-n": paper.filter((e) => e.family !== "-").length,
        "port-a": Aport ? usd(Aport.value) : "—", "day-n": String(days),
        /* 2026-12-21 intro redesign: hero button count + entry cards (same numbers as prerender.py) */
        "eng-n": String(s.paper_total), "port-n": String((P.ports || []).length || "—"),
        "big-n": paper.reduce((a, e) => a + (e.big_wins || 0), 0).toLocaleString("en-US"), "big-eng": String(paper.filter((e) => e.big_wins > 0).length),
        "brk-n": String(s.brakes), "floor-n": String(s.floor),
        /* 2026-12-21: Composition A vs its start (start = value - realized - unrealized), same as prerender.py */
        "port-a-pct": (function () { if (!Aport) return "—"; const st = Aport.value - Aport.realized - Aport.unreal; if (!(st > 0)) return "—";
          const p = (Aport.value / st - 1) * 100; return '<span class="' + cls(p) + '">' + (p >= 0 ? "+" : "") + p.toFixed(1) + "%</span>"; })(),
        "port-a-start": Aport ? usd(Aport.value - Aport.realized - Aport.unreal) : "—",
      });
      famTable(E.engines, $("#fam"));
      const A = (P.ports || [])[0];
      if (A) A.accounts.forEach((a, i) => {
        const e = paper.find((x) => x.engine === a.engine) || {}; const el = $('[data-b="acc' + i + '"]');
        if (el) el.innerHTML = '<span class="' + cls(a.realized + a.unreal) + '">' + usd(a.realized + a.unreal, true) + "</span> realized + unrealized on $1,000 since " + hm(P.start_wpg) + " · " + (e.running ? '<span class="tag ok">engine running</span>' : '<span class="tag bad">engine stopped</span>');
      });
    }).catch((e) => fail($("#fam"), e));
  };

  pages.overview = function () {
    Promise.all([load("status.json"), load("engines.json"), load("portfolio.json"), load("live.json"), load("market.json")]).then(([s, E, P, L, M]) => {
      const paper = E.engines.filter((e) => !e.live), run = paper.filter((e) => e.running);
      const p24 = paper.reduce((a, e) => a + (e.pnl_24h || 0), 0), op = run.reduce((a, e) => a + (e.open_pnl || 0), 0), on = run.reduce((a, e) => a + e.open_n, 0);
      bind({
        "k-run": run.length + " / " + paper.length, "k-live": s.live_running + " / " + s.live_total,
        "k-24": '<span class="' + cls(p24) + '">' + usd(p24, true) + "</span>", "k-open": '<span class="' + cls(op) + '">' + usd(op, true) + "</span>", "k-open-n": on + " open positions",
        "k-brake": s.brakes, "k-floor": s.floor, "k-feed": s.feed.state === "ok" ? '<span class="up">OK</span>' : '<span class="dn">' + esc(s.feed.state) + "</span>",
        "k-med": M.meta ? '<span class="' + cls(M.meta.market_med_r24) + '">' + pct(M.meta.market_med_r24 * 100, 1, true) + "</span>" : "—",
      });
      // attention list
      const al = [], inPort = new Set((P.ports || []).flatMap((p) => p.accounts.map((a) => a.engine)));
      if (s.feed.state !== "ok") al.push(["bad", "Price feed is " + s.feed.state + ": engines that read it cannot enter or manage positions."]);
      const stoppedPort = [...inPort].filter((n) => { const e = paper.find((x) => x.engine === n); return e && !e.running; });
      if (stoppedPort.length) al.push(["bad", "Stopped engines inside the portfolio forward test: " + stoppedPort.map(engLink).join(", ") + ". Their compositions earn nothing while they are off."]);
      if (!s.live_running) al.push(["wn", 'No live account is running. The four-account portfolio is a paper forward test for now.']);
      const stopOpen = paper.filter((e) => !e.running && e.open_n > 0);
      if (stopOpen.length) { const npos = stopOpen.reduce((a, e) => a + e.open_n, 0); al.push(["wn", stopOpen.length + " stopped " + (stopOpen.length === 1 ? "engine" : "engines") + " · " + npos + " unmanaged " + (npos === 1 ? "position" : "positions") + ": " + stopOpen.slice(0, 8).map((e) => engLink(e.engine, false) + " (" + e.open_n + ")").join(", ") + (stopOpen.length > 8 ? " …" : "") + '. <a href="engines.html?status=stopped">Stopped engines</a>']); }
      if (M.regime_last && Date.now() / 1000 - Date.parse(M.regime_last.replace(" ", "T") + ":00-06:00") / 1000 > 7200) al.push(["wn", "Breadth (regime) history stopped updating at " + hm(M.regime_last) + "."]);
      $("#attn").innerHTML = al.length ? al.map((a) => '<div class="note ' + (a[0] === "bad" ? "bad" : "") + '">' + a[1] + "</div>").join("") : '<div class="note info">Nothing needs attention.</div>';
      // portfolio table
      portTable(P, $("#port"));
      // crowd
      $("#crowd").innerHTML = crowdTable(M.crowd, 8);
      // brakes now
      const cuts = run.filter((e) => e.size_state === "cut");
      const floors = run.filter((e) => e.floor).sort((a, b) => a.equity - b.equity);
      const shown = floors.slice(0, 8);
      $("#brk").innerHTML = '<p class="mut small">Size cuts: ' + cuts.length + '. <a href="risk.html#cutl">Size cuts → Risk &amp; Brakes</a></p>' +
        (floors.length ? '<div class="tw"><table class="t"><thead><tr><th>Engine on the floor</th><th>State</th><th class="n">Equity</th></tr></thead><tbody>' + shown.map((e) => "<tr><td>" + engLink(e.engine, e.running) + "</td><td>" + sizeTag(e) + '</td><td class="n">' + usd(e.equity) + "</td></tr>").join("") + "</tbody></table></div>" + (floors.length > 8 ? '<p class="mut small"><a href="risk.html#floorl">All ' + floors.length + " floors → Risk &amp; Brakes</a></p>" : "") : '<div class="empty">No engine on the floor</div>');
    }).catch((e) => fail($("#attn"), e));
  };

  function portTable(P, el) {
    if (!P || !P.ports) return fail(el, new Error("portfolio"));
    const days = Math.max(0, (P.days || []).length - 1);
    el.innerHTML = '<div class="tw"><table class="t cards"><thead><tr><th>Composition</th><th>Accounts</th><th class="n">Value</th><th class="n">Realized</th><th class="n">Unrealized</th><th class="n">Return</th><th class="n">Max DD</th></tr></thead><tbody>' +
      P.ports.map((p) => { const ret = (p.value - 4000) / 4000 * 100; return '<tr><td class="first">' + esc(p.label) + '</td><td data-l="Accounts" class="small">' + p.accounts.map((a) => engLink(a.engine) + (a.side ? " " + a.side[0] : "")).join(" · ") + '</td><td class="n" data-l="Value">' + usd(p.value) + '</td><td class="n ' + cls(p.realized) + '" data-l="Realized">' + usd(p.realized, true) + '</td><td class="n ' + cls(p.unreal) + '" data-l="Unrealized">' + usd(p.unreal, true) + '</td><td class="n ' + cls(ret) + '" data-l="Return">' + pct(ret, 1, true) + '</td><td class="n" data-l="Max DD">' + pct(p.mdd) + "</td></tr>"; }).join("") +
      '</tbody></table></div><p class="mut small">Day ' + days + " of the forward test (started " + hm(P.start_wpg) + " UTC). $1,000 per account; each engine's dollars are scaled by $1,000 ÷ its equity at the start; only entries after the start count. Return is value versus the $4,000 start and includes unrealized P&amp;L. Max DD is the peak-to-valley of cumulative realized P&amp;L. Value is not a ranking. Funding is booked when a position closes, since 12/18.</p>";
  }

  pages.portfolio = function () {
    Promise.all([load("portfolio.json"), load("engines.json")]).then(([P, E]) => {
      portTable(P, $("#port"));
      bind({ "fwd-start": hm(P.start_wpg), "day-n": String(Math.max(0, (P.days || []).length - 1)) });
      const series = P.ports.map((p, i) => { let c = 4000; const pts = p.daily.map((d) => { c += d[1]; return [Date.parse(d[0] + "T23:59:00Z") / 1000, c]; }); pts.unshift([P.start, 4000]); pts.push([P.now, p.value]); return { name: p.label, color: COLORS[i], pts }; });
      $("#pchart").innerHTML = lineChart(series, { zero: 4000, label: "Composition value" }) + '<div class="legend">' + series.map((s) => '<span><i style="background:' + s.color + '"></i>' + esc(s.name.split(" ")[0]) + "</span>").join("") + "</div>";
      const stopped = new Set(E.engines.filter((e) => !e.running && !e.live).map((e) => e.engine));
      const bad = P.ports.filter((p) => p.accounts.some((a) => stopped.has(a.engine)));
      $("#pwarn").innerHTML = bad.length ? '<div class="note bad">' + bad.length + " of " + P.ports.length + " compositions contain a stopped engine (" + [...new Set(bad.flatMap((p) => p.accounts.filter((a) => stopped.has(a.engine)).map((a) => a.engine)))].map(engLink).join(", ") + "). Those accounts add no new trades until the engine runs again.</div>" : "";
      const xr = (P.ports || []).filter((p) => p.exposure);
      if ($("#expo")) $("#expo").innerHTML = xr.length ? '<div class="tw"><table class="t cards"><thead><tr><th>Composition</th><th class="n">Open</th><th class="n">Margin</th><th class="n">Margin used</th><th class="n">Long notional</th><th class="n">Short notional</th><th class="n">Net</th><th>Margin by account</th></tr></thead><tbody>' +
        xr.map((p) => { const x = p.exposure; return '<tr><td class="first">' + esc(p.label.split(" ")[0]) + '</td><td class="n" data-l="Open">' + x.n + '</td><td class="n" data-l="Margin">' + usd(x.margin) + '</td><td class="n" data-l="Margin used">' + pct(x.util) +
          '</td><td class="n up" data-l="Long notional">' + usd(x.long) + '</td><td class="n dn" data-l="Short notional">' + usd(x.short) + '</td><td class="n ' + cls(x.net) + '" data-l="Net">' + usd(x.net, true) + '</td><td data-l="By account" class="small">' +
          p.accounts.map((a) => esc(a.engine) + " " + usd((a.exposure || {}).margin || 0)).join(" · ") + "</td></tr>"; }).join("") + "</tbody></table></div>"
        : '<div class="empty">No exposure data</div>';
      const ov = P.ports.filter((p) => (p.overlap || []).length);
      $("#overlap").innerHTML = ov.length ? '<div class="tw"><table class="t cards"><thead><tr><th>Composition</th><th>Coin</th><th>Side</th><th class="n">Margin</th><th class="n">Notional</th><th>Accounts holding it</th></tr></thead><tbody>' + ov.flatMap((p) => p.overlap.map((o) => '<tr><td class="first">' + esc(p.label.split(" ")[0]) + " " + (o[2].length >= 3 ? '<span class="tag bad">' : '<span class="tag wn">') + o[2].length + ' accounts</span></td><td data-l="Coin">' + esc(o[0].replace("USDT", "")) + '</td><td data-l="Side">' + sideTxt(o[1]) + '</td><td class="n" data-l="Margin">' + usd(o[3]) + '</td><td class="n" data-l="Notional">' + usd(o[4]) + '</td><td data-l="Accounts" class="small">' + o[2].map(engLink).join(", ") + "</td></tr>")).join("") + "</tbody></table></div>" : '<div class="empty">No coin is held by two accounts of the same composition right now</div>';
      $("#daily").innerHTML = '<div class="tw"><table class="t"><thead><tr><th>UTC day</th>' + P.ports.map((p) => '<th class="n">' + esc(p.label.split(" ")[0]) + "</th>").join("") + "</tr></thead><tbody>" + (P.days || []).map((d, i) => "<tr><td>" + esc(d) + "</td>" + P.ports.map((p) => '<td class="n ' + cls(p.daily[i][1]) + '">' + usd(p.daily[i][1], true) + "</td>").join("") + "</tr>").join("") + '</tbody></table></div><p class="mut small">Days are UTC dates (00:00–24:00 UTC).</p>';
    }).catch((e) => fail($("#port"), e));
  };

  pages.engines = function () {
    load("engines.json").then((E) => {
      const qs = new URLSearchParams(location.search);
      const qfam = qs.get("fam") || "";
      const qstatus = qs.get("status") || "";
      const st = { q: "", fam: Object.prototype.hasOwnProperty.call(fam, qfam) ? qfam : "", side: "", status: (qstatus === "stopped" || qstatus === "all") ? qstatus : "running", sort: "net", dir: -1 };
      const f = $("#f-fam"); Object.entries(fam).forEach(([k, v]) => f.insertAdjacentHTML("beforeend", '<option value="' + esc(k) + '">' + esc(k + " · " + v) + "</option>"));
      if (st.fam) f.value = st.fam;
      $$("#f-status button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === st.status));
      const draw = () => {
        let rows = E.engines.filter((e) => !e.live && (!st.q || e.engine.toLowerCase().includes(st.q)) && (!st.fam || e.family === st.fam) && (!st.side || e.side === st.side) && (st.status === "all" || (st.status === "running") === e.running));
        rows.sort((a, b) => { const x = a[st.sort], y = b[st.sort]; if (typeof x === "string") return st.dir * String(x).localeCompare(String(y)); return st.dir * ((x == null ? -1e12 : x) - (y == null ? -1e12 : y)); });
        $("#cnt").textContent = rows.length + " of " + E.engines.filter((e) => !e.live).length + " paper engines";
        $("#tb").innerHTML = rows.map((e, i) =>
          '<tr><td class="first">' + engLink(e.engine, e.live || e.running) + " " + newTag(e) + " " + healthTag(e) + " " + sizeTag(e) + " " + topTag(e) + '</td><td data-l="Exit">' + esc(e.family) + '</td><td data-l="Side">' + esc(e.side) +
          '</td><td class="n" data-l="Balance"><span>' + usd(e.net) + (e.deposit_n ? ' <span class="mut small" title="top-ups excluded: ' + usd(e.deposits) + '">*</span>' : "") + "</span>" +
          '</td><td class="n" data-l="Capital in">' + usd(e.capital) + '</td><td class="n ' + cls(e.roc) + '" data-l="Return on capital">' + pct(e.roc, 0, true) +
          '</td><td class="n" data-l="Entries / day">' + (e.entries_day == null ? "—" : e.entries_day.toFixed(1)) + '</td><td class="n" data-l="Win rate">' + wrTxt(e) +
          '</td><td class="n" data-l="Big wins">' + e.big_wins + '</td><td class="n" data-l="Days">' + daysTxt(e) +
          '</td><td class="n ' + cls(e.pnl_7d) + '" data-l="7 days">' + usd(e.pnl_7d, true) + "</td></tr>").join("") || '<tr><td colspan="11"><div class="empty">No engine matches</div></td></tr>';
        $$("th.sort").forEach((th) => th.setAttribute("aria-sort", th.dataset.k === st.sort ? (st.dir < 0 ? "descending" : "ascending") : "none"));
      };
      $("#f-q").addEventListener("input", (ev) => { st.q = ev.target.value.trim().toLowerCase(); draw(); });
      f.addEventListener("change", (ev) => { st.fam = ev.target.value; draw(); });
      $("#f-side").addEventListener("change", (ev) => { st.side = ev.target.value; draw(); });
      $$("#f-status button").forEach((b) => b.addEventListener("click", () => { st.status = b.dataset.v; $$("#f-status button").forEach((x) => x.setAttribute("aria-pressed", x === b)); draw(); }));
      $("#f-sort").addEventListener("change", (ev) => { st.sort = ev.target.value; st.dir = st.sort === "engine" ? 1 : -1; draw(); });
      $$("th.sort").forEach((th) => th.addEventListener("click", () => { st.dir = st.sort === th.dataset.k ? -st.dir : th.dataset.k === "engine" ? 1 : -1; st.sort = th.dataset.k; $("#f-sort").value = st.sort; draw(); }));
      $("#gen").textContent = hm(E.generated_wpg);
      const pe = E.engines.filter((e) => !e.live), tu = pe.filter((e) => e.deposit_n), ng = pe.filter((e) => e.health === "negative");
      const ts = $("#topsum"); if (ts) ts.innerHTML = tu.length + " of " + pe.length + " engines have been topped up · " + usd(tu.reduce((a, e) => a + e.deposits, 0)) + " in " + tu.reduce((a, e) => a + e.deposit_n, 0) +
        " top-ups in total · " + ng.length + " with a negative balance (losses larger than the first $1,000; they keep trading on top-ups)";
      draw();
    }).catch((e) => fail($("#tb"), e));
  };

  pages.engine = function () {
    const name = new URLSearchParams(location.search).get("e") || document.body.dataset.engine || "hunter";
    load("engine/" + encodeURIComponent(name) + ".json").then((d) => {
      document.title = "SignalQuant — " + d.engine;
      bind({
        name: esc(d.engine), label: esc(d.label), status: statusTag(d) + " " + newTag(d) + " " + healthTag(d) + " " + sizeTag(d) + " " + topTag(d), fam: esc(d.family + " · " + (fam[d.family] || "")),
        side: esc(d.side), start: hm(d.start), net: usd(d.net), eq: usd(d.equity), dep: d.deposit_n ? usd(d.deposits) + " in " + d.deposit_n + " top-ups" : "none",
        wr: wrTxt(d), pos: d.positions, bigusd: usd(d.big_usd, true), epd: d.entries_day == null ? "—" : d.entries_day.toFixed(1), big: d.big_wins + " (" + d.big_long + " long)",
        p7: '<span class="' + cls(d.pnl_7d) + '">' + usd(d.pnl_7d, true) + "</span>", p24: '<span class="' + cls(d.pnl_24h) + '">' + usd(d.pnl_24h, true) + "</span>",
        peak: usd(d.peak), size: esc(d.size_text || "—"), exit: esc((d.exit_mode || {}).label || "—"),
      });
      const gEl = $('[data-b="gloss"]'); if (gEl) gEl.textContent = gloss[d.engine] || "";
      const bl = d.big_list || [];
      const pill = (t, label, openPos) => { const q = new URLSearchParams(openPos
        ? {engine: d.engine, symbol: t.symbol, side: t.side, open: 1, entry_ts: t.entry_ts || "", entry_price: t.entry_price ?? "", pnl: t.pnl, roi: t.roi, lev: t.lev ?? "", kind: t.kind || "", entry_reason: t.entry_reason || "", hold_h: t.hold_h ?? "", margin: t.margin ?? "", stake_pct: t.stake_pct ?? ""}
        : {engine: d.engine, symbol: t.symbol, side: t.side, entry_ts: t.entry_ts || "", exit_ts: t.exit_ts || "", entry_price: t.entry_price ?? "", exit_price: t.exit_price ?? "", pnl: t.pnl, roi: t.roi, lev: t.lev ?? "", reason: t.reason || "", kind: t.kind || "", entry_reason: t.entry_reason || "", hold_h: t.hold_h ?? "", margin: t.margin ?? "", stake_pct: t.stake_pct ?? "", no: t.no ?? ""});
        return '<a href="chart.html?' + q + '" style="display:inline-block;padding:2px 8px;border:1px solid ' + (String(t.side).toUpperCase().startsWith("L") ? "rgba(91,157,255,.55);background:rgba(91,157,255,.12);color:#5B9DFF" : "rgba(229,72,77,.55);background:rgba(229,72,77,.12);color:#ff7a7e") + ';border-radius:6px;font-weight:600;text-decoration:none">' + esc(label) + "</a>"; };
      const bigRow = (t) => '<tr><td class="first">' + pill(t, t.symbol.replace("USDT", "")) + '</td><td data-l="Side">' + sideTxt(t.side) + '</td><td data-l="Entered">' + hm(t.entry) + '</td><td data-l="Closed">' + hm(t.exit) +
        '</td><td class="n" data-l="Hold">' + t.hold_h + 'h</td><td class="n up" data-l="P&L">' + usd(t.pnl, true) + '</td><td class="n up" data-l="ROE">' + pct(t.roi, 0, true) + "</td></tr>";
      const bigHead = '<div class="tw"><table class="t cards"><thead><tr><th>Coin</th><th>Side</th><th>Entered</th><th>Closed</th><th class="n">Hold</th><th class="n">P&amp;L</th><th class="n">ROE</th></tr></thead><tbody>';
      if ($("#bigs")) {
        if (!bl.length) $("#bigs").innerHTML = '<div class="empty">No position has closed at +500% ROE yet</div>';
        else {
          const sum = '<p class="small mut">' + bl.length + " positions closed at +500% ROE or more · " + usd(bl.reduce((a, b) => a + b.pnl, 0), true) + " in total · held " +
            (bl.reduce((a, b) => a + b.hold_h, 0) / bl.length).toFixed(1) + " h on average · " + new Set(bl.map((b) => b.symbol)).size + " different coins</p>";
          const paint = (rows) => { $("#bigs").innerHTML = sum + bigHead + rows.map(bigRow).join("") + "</tbody></table></div>" + (bl.length > 8 && rows.length < bl.length ? '<p class="mut small"><button class="btn sm" type="button" id="big-more">Show all ' + bl.length + "</button></p>" : ""); const more = $("#big-more"); if (more) more.addEventListener("click", () => paint(bl)); };
          paint(bl.slice(0, 8));
        }
      }
      $("#exitd").innerHTML = ((d.exit_mode || {}).detail || []).concat((d.entry_size || {}).detail || []).map((x) => "<li>" + esc(x) + "</li>").join("") || "<li class='mut'>No detail</li>";
      $("#curve").innerHTML = lineChart([{ color: "#5B9DFF", pts: d.curve }], { zero: d.start_equity || 1000, label: "Equity" });
      const tabs = { open: () => d.open.length ? '<div class="tw"><table class="t cards"><thead><tr><th>Coin</th><th>Side</th><th>Entered</th><th class="n">Lev</th><th class="n">Margin</th><th class="n">Entry</th><th class="n">Now</th><th class="n">Stop</th><th class="n">P&amp;L</th><th class="n">ROE</th></tr></thead><tbody>' + d.open.map((o) => '<tr><td class="first">' + pill(o, o.symbol, true) + '</td><td data-l="Side">' + sideTxt(o.side) + '</td><td data-l="Entered">' + hm(o.entry) + '</td><td class="n" data-l="Lev">' + (o.lev || "—") + 'x</td><td class="n" data-l="Margin">' + usd(o.margin) + '</td><td class="n" data-l="Entry">' + (+o.entry_price).toPrecision(5) + '</td><td class="n" data-l="Now">' + (+o.price).toPrecision(5) + '</td><td class="n" data-l="Stop">' + (o.stop ? (+o.stop).toPrecision(5) : "—") + '</td><td class="n ' + cls(o.pnl) + '" data-l="P&L">' + usd(o.pnl, true) + '</td><td class="n ' + cls(o.roi) + '" data-l="ROE">' + pct(o.roi, 0, true) + "</td></tr>").join("") + '</tbody></table></div><p class="mut small">Click a coin to see the open position on a chart (entry only, no exit yet).</p>' : '<div class="empty">No open positions</div>',
        trades: () => '<div class="tw"><table class="t cards"><thead><tr><th>#</th><th>Coin</th><th>Side</th><th class="n">Stake</th><th class="n">Lev</th><th>Entered (UTC)</th><th>Closed (UTC)</th><th class="n">Hold</th><th class="n">Entry</th><th class="n">Exit</th><th class="n">P&amp;L (ROI)</th><th>Exit reason</th></tr></thead><tbody>' + d.trades.slice(0, 150).map((t) => {
          const q = new URLSearchParams({engine: d.engine, symbol: t.symbol, side: t.side, entry_ts: t.entry_ts || "", exit_ts: t.exit_ts || "", entry_price: t.entry_price ?? "", exit_price: t.exit_price ?? "", pnl: t.pnl, roi: t.roi, lev: t.lev ?? "", reason: t.reason || "", kind: t.kind || "", entry_reason: t.entry_reason || "", hold_h: t.hold_h ?? "", margin: t.margin ?? "", stake_pct: t.stake_pct ?? "", no: t.no ?? ""});
          const px = (v) => v == null ? "—" : "$" + (+v).toPrecision(4);
          return '<tr><td data-l="#">' + (t.no ?? "") + '</td><td class="first"><a href="chart.html?' + q + '" style="display:inline-block;padding:2px 8px;border:1px solid ' + (String(t.side).toUpperCase().startsWith("L") ? "rgba(91,157,255,.55);background:rgba(91,157,255,.12);color:#5B9DFF" : "rgba(229,72,77,.55);background:rgba(229,72,77,.12);color:#ff7a7e") + ';border-radius:6px;font-weight:600;text-decoration:none">' + esc(t.symbol) + '</a>' + (t.parts > 1 ? ' <span class="mut small">' + t.parts + " parts</span>" : "") + '</td><td data-l="Side">' + sideTxt(t.side) + '</td><td class="n" data-l="Stake">' + (t.stake_pct == null ? "—" : t.stake_pct + '%<br><span class="mut small">(' + usd(t.margin) + ")</span>") + '</td><td class="n" data-l="Lev">' + (t.lev == null ? "—" : t.lev + "x") + '</td><td data-l="Entered">' + hm(t.entry) + '</td><td data-l="Closed">' + hm(t.exit) + '</td><td class="n" data-l="Hold">' + t.hold_h + 'h</td><td class="n" data-l="Entry">' + px(t.entry_price) + '</td><td class="n" data-l="Exit">' + px(t.exit_price) + '</td><td class="n ' + cls(t.pnl) + '" data-l="P&L">' + usd(t.pnl, true) + '<br><span class="small">(' + pct(t.roi, 0, true) + ')</span></td><td data-l="Exit" class="small">' + esc(t.reason) + "</td></tr>";
        }).join("") + "</tbody></table></div>" + '<p class="mut small">Latest 150 positions. Partial closes of one entry are merged into one position. Click a coin to see the trade on a chart.</p>',
        changes: () => d.changes.length ? '<div class="tw"><table class="t"><thead><tr><th>When</th><th>Kind</th><th>Change</th></tr></thead><tbody>' + d.changes.map((c) => '<tr><td class="mono small" style="white-space:nowrap">' + esc(c.date) + "</td><td>" + esc(c.tag) + '</td><td class="small">' + esc(c.text) + "</td></tr>").join("") + "</tbody></table></div>" : '<div class="empty">No recorded changes</div>',
        topups: () => d.deposits_list.length ? '<div class="tw"><table class="t"><thead><tr><th>When</th><th class="n">Amount</th><th>Note</th></tr></thead><tbody>' + d.deposits_list.map((x) => '<tr><td class="mono small">' + esc(x.at) + '</td><td class="n">' + usd(x.amount) + '</td><td class="small">' + esc(x.note) + "</td></tr>").join("") + "</tbody></table></div>" : '<div class="empty">No top-ups</div>',
      };
      const show = (k) => { $$("#tabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.t === k)); $("#tabc").innerHTML = tabs[k](); };
      $$("#tabs button").forEach((b) => b.addEventListener("click", () => show(b.dataset.t)));
      show(d.open.length ? "open" : "trades");
    }).catch((e) => fail($("#eng"), new Error("engine '" + name + "' not found")));
  };

  pages.live = function () {
    load("live.json").then((L) => {
      const runN = L.accounts.filter((a) => a.running).length;
      if (!runN) {
        $("#acc").innerHTML = '<div class="note info">Live is off: 0 of ' + L.accounts.length + ' accounts running. The portfolio is in a paper forward test.</div>';
      } else {
        $("#acc").innerHTML = L.accounts.map((a) => '<div class="card"><div class="card-h"><h3>' + esc(a.account) + "</h3>" + (a.running ? '<span class="tag ok">running</span>' : '<span class="tag bad">stopped</span>') + '</div><p class="small mut">' + (a.stop_file ? "Stopped on purpose (stop file present)." : a.running ? "Running (no stop file)." : "Not running; no stop file.") + '</p><p class="small" style="color:#C4CEDD">' + esc(a.label) + (a.label.length >= 220 ? "…" : "") + "</p></div>").join("");
      }
      const le = L.live_engines || [];
      $("#ledg").innerHTML = le.length ? '<div class="tw"><table class="t cards"><thead><tr><th>Live ledger</th><th>Started</th><th class="n">Capital in</th><th class="n">Top-ups</th><th class="n">Equity</th><th class="n">Equity − capital</th><th class="n">Positions</th><th class="n">Win rate</th><th class="n">7 days</th><th class="n">Open</th></tr></thead><tbody>' + le.map((e) => { const vs = e.equity - e.capital; return '<tr><td class="first">' + engLink(e.engine) + '</td><td data-l="Started">' + hm(e.start) + '</td><td class="n" data-l="Capital in">' + usd(e.capital) + '</td><td class="n" data-l="Top-ups">' + usd(e.deposits) + '</td><td class="n" data-l="Equity">' + usd(e.equity) + '</td><td class="n ' + cls(vs) + '" data-l="Equity − capital">' + usd(vs, true) + '</td><td class="n" data-l="Positions">' + e.positions + '</td><td class="n" data-l="Win rate">' + pct(e.win_rate, 0) + '</td><td class="n ' + cls(e.pnl_7d) + '" data-l="7 days">' + usd(e.pnl_7d, true) + '</td><td class="n" data-l="Open">' + e.open_n + "</td></tr>"; }).join("") + "</tbody></table></div>" : '<div class="empty">No earlier live ledgers</div>';
      $("#gap").innerHTML = runN
        ? '<div class="empty">A live account is running. This page still does not record differences. The five checks below are the rules for that list, not a result.</div>'
        : '<div class="empty">Not active. No live account is mirroring a paper engine, and this page does not yet record differences. The five checks below are the rules, not a result.</div>';
    }).catch((e) => fail($("#acc"), e));
  };

  pages.market = function () {
    load("market.json").then((M) => {
      const m = M.meta || {};
      bind({
        med: m.market_med_r24 == null ? "—" : '<span class="' + cls(m.market_med_r24) + '">' + pct(m.market_med_r24 * 100, 1, true) + "</span>",
        liq: (m.liquid || "—") + ' <span class="mut small">of ' + (m.universe || "—") + "</span>", n: (M.trend || []).length + " + " + (M.start || []).length,
        scan: hm(m.bar_close_wpg), regime: hm(M.regime_last),
      });
      const tbl = (rows, k) => rows.length ? '<div class="tw"><table class="t cards"><thead><tr><th># · Coin</th><th>Direction</th><th class="n">Score</th><th class="n">1h</th><th class="n">4h</th><th class="n">24h</th><th class="n">72h</th><th class="n">Vol ×</th><th class="n">Turnover 24h</th><th>Listed since</th><th>Held by</th></tr></thead><tbody>' +
        rows.map((r) => '<tr data-dir="' + r.dir + '"><td class="first">' + r.rank + " · " + esc(r.sym.replace("USDT", "")) + (r.full ? "" : ' <span class="mut small" title="relaxed criteria">△</span>') + '</td><td data-l="Direction" class="' + (r.dir === "LONG" ? "up" : "dn") + '">' + sideTxt(r.dir) + '</td><td class="n" data-l="Score">' + (+r.score).toFixed(2) + '</td><td class="n ' + cls(r.r1) + '" data-l="1h">' + pct(r.r1 * 100, 1, true) + '</td><td class="n ' + cls(r.r4) + '" data-l="4h">' + pct(r.r4 * 100, 1, true) + '</td><td class="n ' + cls(r.r24) + '" data-l="24h">' + pct(r.r24 * 100, 1, true) + '</td><td class="n ' + cls(r.r72) + '" data-l="72h">' + pct(r.r72 * 100, 1, true) + '</td><td class="n" data-l="Vol ×">' + (+r.vr).toFixed(1) + '</td><td class="n" data-l="Turnover">$' + (r.turn24 / 1e6).toFixed(1) + 'M</td><td data-l="Listed since" class="mono small">' + hm(r.since_wpg) + '</td><td data-l="Held by" class="small">' + (r.held_by.length ? r.held_by.length + " · " + r.held_by.slice(0, 4).map(engLink).join(", ") + (r.held_by.length > 4 ? " …" : "") : '<span class="mut">none</span>') + "</td></tr>").join("") + "</tbody></table></div>" : '<div class="empty">No coin meets the ' + k + " criteria this hour</div>";
      const fs = { dir: "", turn: 0, held: "", full: "" };
      const draw = () => {
        const f = (r) => (!fs.dir || r.dir === fs.dir) && r.turn24 >= fs.turn && (!fs.held || (fs.held === "held") === r.held_by.length > 0) && (!fs.full || r.full);
        $("#trend").innerHTML = tbl((M.trend || []).filter(f), "trend"); $("#start").innerHTML = tbl((M.start || []).filter(f), "start");
      };
      $$("#dir button").forEach((b) => b.addEventListener("click", () => { $$("#dir button").forEach((x) => x.setAttribute("aria-pressed", x === b)); fs.dir = b.dataset.v; draw(); }));
      [["#f-turn", "turn", Number], ["#f-held", "held", String], ["#f-full", "full", String]].forEach(([id, k, cv]) => { const el = $(id); if (el) el.addEventListener("change", () => { fs[k] = cv(el.value); draw(); }); });
      draw();
      const dr = [].concat((m.dropped || {}).trend || [], (m.dropped || {}).start || []);
      $("#dropped").innerHTML = dr.length ? dr.map((d) => '<span class="tag" title="' + esc(d.why) + '">' + esc(d.sym.replace("USDT", "")) + " " + (d.dir === "LONG" ? "L" : "S") + (d.roi != null ? " · " + pct(d.roi * 100, 0, true) + " at " + d.lev + "x" : "") + "</span>").join(" ") : '<span class="mut">none this hour</span>';
      $("#breadth").innerHTML = barChart(M.breadth || [], { label: "Daily breadth and paper P&L" });
      $("#crowd").innerHTML = crowdTable(M.crowd, 12);
    }).catch((e) => fail($("#trend"), e));
  };

  pages.risk = function () {
    load("engines.json").then((E) => {
      const run = E.engines.filter((e) => !e.live && e.running);
      const cut = run.filter((e) => e.size_state === "cut"), fl = run.filter((e) => e.floor);
      bind({ cut: cut.length, floor: fl.length, upd: hm(E.generated_wpg) });
      const t = (rows, empty) => rows.length ? '<div class="tw"><table class="t cards"><thead><tr><th>Engine</th><th class="n">Equity</th><th>Entry size now</th></tr></thead><tbody>' + rows.map((e) => '<tr><td class="first">' + engLink(e.engine) + '</td><td class="n" data-l="Equity">' + usd(e.equity) + '</td><td data-l="Entry size" class="small">' + esc(e.size_text) + "</td></tr>").join("") + "</tbody></table></div>" : '<div class="empty">' + empty + "</div>";
      $("#cutl").innerHTML = t(cut, "No size cut active");
      $("#floorl").innerHTML = t(fl, "No engine below $400");
    }).catch((e) => fail($("#cutl"), e));
  };

  document.addEventListener("click", (ev) => {
    const tr = ev.target.closest && ev.target.closest("tr[data-href]");
    if (!tr || ev.target.closest("a")) return;
    location.href = tr.getAttribute("data-href");
  });
  document.addEventListener("DOMContentLoaded", () => { header(); const p = document.body.dataset.page; if (pages[p]) pages[p](); });
})();
