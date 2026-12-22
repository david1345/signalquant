"""NEXUS data export (2026-12-15 user: website reviews → "로그인은 버튼만 만들어 놓고 처음은 그냥 다 공개야").
Every 5 minutes: read the 8089 dashboard API (same numbers as 8089), the hourly trend scan, the regime history and the feed,
and write static JSON into site/data/ for the pages to render. Read-only: it never writes to an engine or a ledger.
usage: python export.py [--loop]      (screen nexus-export runs --loop)"""
from __future__ import annotations
import json, os, sys, time, glob, datetime as dt, urllib.request, traceback
from en_text import public, stripped

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site", "data")
# Data sources come from the environment; the defaults match the operator's setup.
#   NEXUS_EMA_DIR   trading stack directory (ledgers, regime history, portfolio_compare)
#   NEXUS_SCAN_DIR  hourly trend-scan output (default: <NEXUS_EMA_DIR>/research/claude_work/full_1014/trend_scan/out)
#   NEXUS_API       dashboard API base URL
#   NEXUS_FEED      price-feed snapshot URL
EMA = os.path.expanduser(os.environ.get("NEXUS_EMA_DIR", "~/clawd/crypto_reversal_bot/ema_anti"))
SCAN = os.path.expanduser(os.environ.get("NEXUS_SCAN_DIR", os.path.join(EMA, "research/claude_work/full_1014/trend_scan/out")))
API = os.environ.get("NEXUS_API", "http://127.0.0.1:8089").rstrip("/")
FEED = os.environ.get("NEXUS_FEED", "http://127.0.0.1:8088/snapshot")
# All displayed times are UTC (2026-12-17). Daily P&L buckets are UTC dates.
# JSON keys keep their legacy *_wpg names; the values are UTC strings.
UTC = dt.timezone.utc
BIG = 500.0           # big win = position closed at +500 % ROE or more (one threshold everywhere on the site)

# Exit family = how the engine exits now (classified 12/15 09:04 UTC from each engine's last-7-day exit reasons).
FAMILY_NAMES = {"A": "1-min 4-EMA break", "B": "5-min 4-EMA break", "B+": "5-min break + flip",
                "C": "Partial TP + trail + timer", "D": "rev4 own exits", "E": "3R trail (since 12/14)", "F": "Big-win model, own exits", "-": "Unclassified"}
FAMILY = {}
for f, names in {
    "A": "winfollow_long4 hunter winfollow_ls6 adaptive_regime claude_atr_f grok_srx claude_srx hunter_ls hunter_jev winfollow_jev "
         "winfollow_long4_flip winfollow_ls6_flip winfollow_ls6_dx winfollow_short6 winfollow_long4_sl30 m5m1_al20 rev4_short_filt "
         "rev4_short_align grok_atr",
    "C": "hunter_v2_eg hunter_v2 duet duet_pre15 duet_pre25 duet_pre25s5 duet_pre25t3 combo_c2_hunt combo_c3_wins combo_c4_reg "
         "combo_c5_rev4 combo_c6_ignfan cursor3 cursor3_sl30 cursor3_h3 cursor3_mr cursor3_or cursor_nolong",
    "B": "m5m1_glc10 m5m1_gs0 m5m1_gs150 m5m1_gs20 m5m1_gl20 m5m1_gl150 m5m1_al150 m5m1_almax m5m1_gsmax ai5_sentinel ai5_tiered "
         "ai5_apex ai5_pulseguard ai5_newmom combo_c1_winls follow_eg cursor2 cursor adaptive_auto ladder ladder_rev",
    "B+": "gemini gemini_or gemini_mr gemini_sl30 chatgpt chatgpt_or chatgpt_eg qwen deepseek_eg",
    "D": "rev4_long_f rev4_srx rev4_night rev4_short rev4_short_or",
    "E": "hunter_early adaptive_follow adaptive_gravity gemini_h3 qwen_eg hunter_v2_r3",
    "F": "roi8_h3 roi8_hunter roi8_thrust roi8_reclaim roi8_retest roi8_fan roi8_stack roi8_turn",   # 2026-12-22
}.items():
    for n in names.split():
        FAMILY[n] = f

# Hand-written English subtitles where the phrase list garbles the operator's Korean label.
LABEL_EN = {
    "roi8_h3": "H3 signals, long only · 5-minute 4-EMA exit · stop −125% ROE · 2.5% of balance × 6 slots",
    "roi8_hunter": "Hunter signals, long only · 5-minute 4-EMA exit · stop −125% ROE · 2.5% of balance × 6 slots",
    "roi8_thrust": "Thrust signals, long and short · EMA50 exit · stop −125% ROE · 2.5% of balance × 6 slots",
    "roi8_reclaim": "Reclaim signals, long only · EMA20 two-close exit · stop −125% ROE · 2.5% of balance × 6 slots",
    "roi8_retest": "Retest signals, short only · 48-hour hold · stop −250% ROE · 2.5% of balance × 6 slots",
    "roi8_fan": "Fan signals, short only · 8% pullback exit · stop −125% ROE · 2.5% of balance × 6 slots",
    "roi8_stack": "Stack signals, short only · 8% pullback exit · stop −250% ROE · 2.5% of balance × 6 slots",
    "roi8_turn": "Turn signals, short only · 8% pullback exit · stop −250% ROE · 2.5% of balance × 6 slots",
}


def get(path, timeout=120):
    with urllib.request.urlopen(API + path, timeout=timeout) as r:
        return json.load(r)


def wpg(ts):
    return dt.datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%d %H:%M") if ts else None


# Detailed entry reason: the 8089 ledger row may carry it under one of these keys
# (the local chart shows e.g. "모멘텀 지속 · 3h +17.7% · 72h +94.9%(BTC 대비 ...)").
# Translate known Korean phrases here, before en_text.public() strips Hangul.
_ENTRY_KO = [
    ("모멘텀 지속", "momentum continuation"), ("모멘텀", "momentum"),
    ("신규 진입", "new entry"), ("재진입", "re-entry"), ("불타기", "add"),
    ("플립", "flip"), ("역추세", "counter-trend"), ("추세", "trend"),
    ("돌파", "breakout"), ("눌림", "pullback"), ("반등", "bounce"),
    ("과매도", "oversold"), ("과매수", "overbought"),
    ("거래량 급증", "volume surge"), ("거래량", "volume"),
    ("완전배열", "full alignment"), ("정배열", "up alignment"),
    ("역배열", "down alignment"), ("배열", "alignment"),
    ("대비", "vs"), ("상승", "up"), ("하락", "down"),
    ("강세", "strong"), ("약세", "weak"), ("횡보", "sideways"),
    ("박스", "box"), ("지지", "support"), ("저항", "resistance"),
    ("스퀴즈", "squeeze"), ("변동성", "volatility"),
    ("진입", "entry"), ("지속", "continuation"),
]

def entry_reason_of(t):
    raw = ""
    for k in ("entry_reason", "entry_note", "entry_detail", "entry_why", "reason_entry"):
        if t.get(k):
            raw = str(t[k]); break
    if not raw:
        return ""
    for ko, en in _ENTRY_KO:
        raw = raw.replace(ko, en)
    return " ".join(raw.split())[:220]


def positions(closed, opens):
    """Ledger rows → positions (8089 rule: same coin, side and entry time = one position; partial closes summed)."""
    ok = {(o.get("symbol"), o.get("side"), o.get("entry_ts")) for o in opens or []}
    g = {}
    for t in closed or []:
        k = (t.get("symbol"), t.get("side"), t.get("entry_ts"))
        if k in ok:
            continue
        p = g.setdefault(k, dict(symbol=k[0], side=k[1], entry_ts=int(k[2] or 0), exit_ts=0, pnl=0.0, margin=0.0, n=0,
                                 reason="", lev=t.get("leverage"), entry_price=t.get("entry_price"), kind=t.get("entry_kind", ""), entry_reason=entry_reason_of(t)))
        p["pnl"] += float(t.get("pnl") or 0); p["margin"] += float(t.get("margin") or 0); p["n"] += 1
        if int(t.get("exit_ts") or 0) >= p["exit_ts"]:
            p["exit_ts"] = int(t.get("exit_ts") or 0); p["reason"] = t.get("reason") or ""; p["exit_price"] = t.get("exit_price")
    for p in g.values():
        p["roi"] = p["pnl"] / p["margin"] * 100 if p["margin"] else 0.0
    return sorted(g.values(), key=lambda p: p["exit_ts"])


def side_of(ps):
    s = {str(p["side"]).upper()[:1] for p in ps}
    return "L/S" if s >= {"L", "S"} else ("L" if "L" in s else ("S" if "S" in s else "-"))


def feed_status():
    try:
        with urllib.request.urlopen(FEED, timeout=10) as r:
            d = json.load(r)
        age = time.time() - float(d.get("generated_at") or 0)
        return dict(ok=age < 120, age_s=round(age), state="ok" if age < 120 else "stale")
    except Exception as ex:
        return dict(ok=False, age_s=None, state="down", error=str(ex)[:120])


def export():
    now = time.time()
    os.makedirs(os.path.join(OUT, "engine"), exist_ok=True)
    total = get("/api/total")
    rows = total.get("rows") or []
    engines, all_open, daily = [], [], {}
    for r in rows:
        e = r["engine"]
        try:
            d = get("/api/trades?engine=" + urllib.request.quote(e))
        except Exception as ex:
            print("skip", e, ex, flush=True); continue
        opens = d.get("open_positions") or []
        ps = positions(d.get("closed_trades"), opens)
        deps = d.get("deposits") or []
        dep_sum = sum(float(x.get("amount") or 0) for x in deps) if isinstance(deps, list) else float(r.get("deposits") or 0)
        eq = float(r.get("equity") or d.get("equity") or 0)
        es = d.get("entry_size") or {}
        running = es.get("state") != "stopped"
        start = int(d.get("started_at_ts") or r.get("started_ts") or 0)
        days = max((now - start) / 86400, 0.01) if start else None
        p7 = [p for p in ps if p["exit_ts"] >= now - 7 * 86400]
        p1 = [p for p in ps if p["exit_ts"] >= now - 86400]
        e7 = {(p["symbol"], p["side"], p["entry_ts"]) for p in ps if p["entry_ts"] >= now - 7 * 86400}
        e7 |= {(o.get("symbol"), o.get("side"), o.get("entry_ts")) for o in opens if float(o.get("entry_ts") or 0) >= now - 7 * 86400}
        span7 = min(7.0, days or 7.0)
        wins = sum(1 for p in ps if p["pnl"] > 0)
        big = [p for p in ps if p["roi"] >= BIG]
        live = bool(r.get("live"))
        row = dict(engine=e, live=live, running=running, family=FAMILY.get(e, "-"),
                   side=side_of([p for p in ps if p["exit_ts"] >= now - 30 * 86400] or ps),
                   equity=round(eq, 2), deposits=round(dep_sum, 2), deposit_n=len(deps) if isinstance(deps, list) else int(r.get("deposit_n") or 0),
                   net=round(eq - dep_sum, 2), capital=round(float(d.get("start_equity") or 1000.0) + dep_sum, 2),
                   roc=round((eq - float(d.get("start_equity") or 1000.0) - dep_sum) / (float(d.get("start_equity") or 1000.0) + dep_sum) * 100, 1),
                   start=wpg(start), days=round(days, 1) if days else None,
                   positions=len(ps), win_rate=round(wins / len(ps) * 100, 1) if ps else None,
                   entries_day=round(len(e7) / span7, 1) if span7 else None,
                   big_wins=len(big), big_long=sum(1 for p in big if str(p["side"]).upper().startswith("L")),
                   big_usd=round(sum(p["pnl"] for p in big), 2),
                   health="negative" if eq - dep_sum < 0 else "floor" if 0 < eq < 400 else "ok",
                   pnl_7d=round(sum(p["pnl"] for p in p7), 2), pnl_24h=round(sum(p["pnl"] for p in p1), 2),
                   open_n=len(opens), open_pnl=round(sum(float(o.get("unrealized_pnl") or 0) for o in opens), 2),
                   size_state=es.get("state"), size_text=es.get("text"), floor=(0 < eq < 400) and not live,
                   exit_label=(d.get("exit_mode") or {}).get("label", ""), label=r.get("name") or d.get("engine_label") or e)
        engines.append(row)
        if not live:
            for p in ps:
                day = dt.datetime.fromtimestamp(p["exit_ts"], UTC).strftime("%Y-%m-%d")
                daily[day] = daily.get(day, 0.0) + p["pnl"]
            for o in opens:
                all_open.append(dict(engine=e, symbol=o.get("symbol"), side=o.get("side"), entry_ts=float(o.get("entry_ts") or 0),
                                     margin=float(o.get("margin") or 0), lev=float(o.get("leverage") or 0)))
        # equity curve: start + deposits + realized, sampled at each position close (max 400 points)
        evs = [(start, 0.0)] + [(int(x.get("ts") or 0), float(x.get("amount") or 0)) for x in (deps if isinstance(deps, list) else [])]
        evs += [(p["exit_ts"], p["pnl"]) for p in ps]
        evs.sort(); v = float(d.get("start_equity") or 1000.0); curve = []
        for ts, x in evs:
            v += x; curve.append([ts, round(v, 2)])
        if len(curve) > 400:
            k = len(curve) / 400; curve = [curve[int(i * k)] for i in range(400)] + [curve[-1]]
        curve.append([int(now), round(eq, 2)])
        def stake_pct(margin, entry_ts):
            return round(margin / max(float(d.get("start_equity") or 1000.0)
                + sum(float(x.get("amount") or 0) for x in (deps if isinstance(deps, list) else []) if int(x.get("ts") or 0) <= entry_ts)
                + sum(q["pnl"] for q in ps if q["exit_ts"] <= entry_ts), 1.0) * 100, 2)
        def trade_dict(p, no):
            return dict(no=no, symbol=p["symbol"], side=p["side"], entry=wpg(p["entry_ts"]), exit=wpg(p["exit_ts"]),
                        entry_ts=p["entry_ts"], exit_ts=p["exit_ts"],
                        hold_h=round((p["exit_ts"] - p["entry_ts"]) / 3600, 1), lev=p["lev"], pnl=round(p["pnl"], 2),
                        roi=round(p["roi"], 1), parts=p["n"], reason=p["reason"], kind=p["kind"], entry_reason=p.get("entry_reason", ""),
                        entry_price=p.get("entry_price"), exit_price=p.get("exit_price"),
                        margin=round(p["margin"], 2),
                        stake_pct=stake_pct(p["margin"], p["entry_ts"]))
        pos_no = {id(p): i + 1 for i, p in enumerate(ps)}
        detail = dict(row, label=LABEL_EN.get(e) or d.get("engine_label") or e, peak=d.get("peak"), start_equity=d.get("start_equity"),
                      exit_mode=d.get("exit_mode"), entry_size=es, changes=(d.get("changes") or {}).get("items", [])[:40],
                      deposits_list=deps if isinstance(deps, list) else [], curve=curve,
                      big_list=[trade_dict(p, pos_no[id(p)]) for p in sorted(big, key=lambda p: -p["exit_ts"])],
                      open=[dict(symbol=o.get("symbol"), side=o.get("side"), entry=wpg(o.get("entry_ts")),
                                 entry_ts=int(float(o.get("entry_ts") or 0)), lev=o.get("leverage"),
                                 margin=o.get("margin"), entry_price=o.get("entry_price"), price=o.get("current_price"),
                                 stop=o.get("stop_price"), pnl=o.get("unrealized_pnl"), roi=o.get("unrealized_roi"),
                                 kind=o.get("entry_kind"), entry_reason=entry_reason_of(o),
                                 hold_h=round((now - float(o.get("entry_ts") or now)) / 3600, 1),
                                 stake_pct=stake_pct(float(o.get("margin") or 0), int(float(o.get("entry_ts") or 0))))
                            for o in opens],
                      trades=[trade_dict(p, pos_no[id(p)]) for p in reversed(ps[-300:])])
        json.dump(public(detail), open(os.path.join(OUT, "engine", e + ".json.tmp"), "w"), ensure_ascii=False)
        os.replace(os.path.join(OUT, "engine", e + ".json.tmp"), os.path.join(OUT, "engine", e + ".json"))

    feed = feed_status()
    paper = [x for x in engines if not x["live"]]
    try:
        la = get("/api/live_accounts").get("accounts") or {}
    except Exception:
        la = {}
    live = [dict(account=k, running=bool(v.get("running")), stop_file=bool(v.get("stop_file")), tab=v.get("tab"),
                 label=(v.get("label") or "")[:220]) for k, v in sorted(la.items())]
    status = dict(generated_at=int(now), generated_wpg=wpg(now), feed=feed,
                  paper_total=len(paper), paper_running=sum(1 for x in paper if x["running"]),
                  live_total=len(live), live_running=sum(1 for x in live if x["running"]),
                  brakes=sum(1 for x in paper if x["running"] and x["size_state"] == "cut"),
                  floor=sum(1 for x in paper if x["running"] and x["floor"]))
    dump("status.json", status)
    dump("engines.json", dict(generated_at=int(now), generated_wpg=wpg(now), big_threshold=BIG, families=FAMILY_NAMES, engines=engines))
    dump("live.json", dict(generated_at=int(now), accounts=live, live_engines=[x for x in engines if x["live"]]))
    P = portfolio(now, all_open)
    M = market(now, all_open, daily, P)
    dump("portfolio.json", P)
    dump("market.json", M)
    try:                                   # 2026-12-15: write the numbers into the HTML too, so readers without JavaScript see them
        import prerender
        prerender.run(status, public(dict(engines=engines, generated_wpg=wpg(now))), public(P), public(M),
                      public(dict(accounts=live, live_engines=[x for x in engines if x["live"]])))
    except Exception:
        print("prerender failed\n" + traceback.format_exc(), flush=True)
    return status


def dump(name, obj):
    p = os.path.join(OUT, name)
    json.dump(public(obj), open(p + ".tmp", "w"), ensure_ascii=False)
    os.replace(p + ".tmp", p)


def portfolio(now, all_open=()):
    sys.path.insert(0, os.path.join(EMA, "scripts"))
    import portfolio_compare as pc
    def api(e):                          # compute() reads ledger rows; take them over HTTP instead of importing server_8089
        d = get("/api/trades?engine=" + e)
        return dict(closed_trades=d.get("closed_trades") or [], open_positions=d.get("open_positions") or [])
    pc._api = api
    try:
        r = pc.compute(int(now))
    except Exception as ex:
        return dict(error=str(ex))
    st = pc.load_state()
    r["start_wpg"] = wpg(st["start_ts"]); r["base"] = st["base"]
    en = ["A · Payoff shapes (proposed)", "B · 12/7 proposal 2-1-1", "C · 12/7 cross-family", "D · Long ×4", "E · Long/short ×4"]
    r["ports"] = [dict(p, label=en[i] if i < len(en) else p["label"], label_ko=p["label"], daily=[[d, round(x, 2)] for d, x in p["daily"]])
                  for i, p in enumerate(r["ports"])]
    # exposure + overlap (2026-12-15 review): open positions of each account entered after the start, scaled like the P&L
    # ($1,000 / the engine's equity at the start). margin = posted margin; notional = margin x leverage.
    start = r.get("start") or 0
    for p in r["ports"]:
        hold = {}; tot = dict(margin=0.0, long=0.0, short=0.0, n=0)
        for a in p["accounts"]:
            k = 1000.0 / (st["base"].get(a["engine"]) or 1000.0)
            ex = dict(margin=0.0, long=0.0, short=0.0, n=0)
            for o in all_open:
                if o["engine"] != a["engine"] or o.get("entry_ts", 0) < start:
                    continue
                sd = str(o["side"]).upper()[:1]
                if a.get("side") and sd != a["side"][0]:
                    continue
                m = o["margin"] * k; nt = m * (o["lev"] or 1)
                ex["margin"] += m; ex["n"] += 1; ex["long" if sd == "L" else "short"] += nt
                h = hold.setdefault((o["symbol"], sd), dict(eng=set(), margin=0.0, notional=0.0))
                h["eng"].add(a["engine"]); h["margin"] += m; h["notional"] += nt
            a["exposure"] = {x: round(v, 2) for x, v in ex.items()}
            for x in tot:
                tot[x] += ex[x]
        tot["net"] = tot["long"] - tot["short"]; tot["util"] = tot["margin"] / 4000.0 * 100
        p["exposure"] = {x: round(v, 2) for x, v in tot.items()}
        p["overlap"] = sorted(([k[0], k[1], sorted(v["eng"]), round(v["margin"], 2), round(v["notional"], 2)] for k, v in hold.items() if len(v["eng"]) >= 2),
                              key=lambda x: (-len(x[2]), -x[3]))
    return r


def market(now, all_open, daily, P=None):
    files = sorted(glob.glob(os.path.join(SCAN, "history", "*.json")))
    scan = json.load(open(files[-1])) if files else {}
    held, expo = {}, {}
    for o in all_open:
        key = (o["symbol"], str(o["side"]).upper()[:1])
        held.setdefault(key, []).append(o["engine"])
        m = float(o.get("margin") or 0)
        slot = expo.setdefault(key, [0.0, 0.0])
        slot[0] += m
        slot[1] += m * (float(o.get("lev") or 0) or 1)
    for k in ("trend", "start"):
        for x in scan.get(k, []):
            x["held_by"] = sorted(held.get((x["sym"], x["dir"][:1]), []))
            try:                                         # the scan stores UTC; the site shows UTC
                x["since_wpg"] = wpg(dt.datetime.strptime(x["since"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp())
            except Exception:
                x["since_wpg"] = None
    breadth = {}
    try:
        for line in open(os.path.join(EMA, "logs/regime/history.jsonl")):
            j = json.loads(line)
            day = dt.datetime.fromtimestamp(j["close_ms"] / 1000, UTC).strftime("%Y-%m-%d")
            breadth[day] = j.get("med24")            # last hour of the UTC day = that day's 24h median
        last_ms = j["close_ms"]
    except Exception:
        last_ms = None
    days = sorted(set(list(breadth) + list(daily)))[-30:]
    hours = []
    for f in files[-72:]:
        try:
            m = json.load(open(f))["meta"]; hours.append([m["bar_close_wpg"], m.get("market_med_r24")])
        except Exception:
            pass
    inport = {a["engine"] for p in (P or {}).get("ports", []) for a in p["accounts"]}
    # [symbol, side, engine rows, engines, portfolio engines, posted margin, notional = margin × leverage]
    crowd = sorted(([s, d, len(v), sorted(v), sorted(set(v) & inport), round(expo[(s, d)][0], 2), round(expo[(s, d)][1], 2)]
                    for (s, d), v in held.items()), key=lambda x: -x[2])[:12]
    meta = scan.get("meta")
    if meta and meta.get("bar_close_utc"):
        try:  # bar_close_utc is already UTC; format it as UTC
            meta["bar_close_wpg"] = wpg(dt.datetime.strptime(meta["bar_close_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp())
        except Exception:
            pass
    return dict(generated_at=int(now), meta=meta, trend=scan.get("trend", []), start=scan.get("start", []),
                breadth=[[d, breadth.get(d), round(daily.get(d, 0.0), 2)] for d in days],
                regime_last=wpg(last_ms / 1000) if last_ms else None, scan_hours=hours, crowd=crowd)


if __name__ == "__main__":
    loop = "--loop" in sys.argv
    while True:
        t = time.time()
        try:
            s = export(); print(dt.datetime.now(UTC).strftime("%m-%d %H:%M:%S"), "export ok", f"{time.time()-t:.1f}s", s["feed"]["state"], "ko-stripped", stripped(), flush=True)
        except Exception:
            print(dt.datetime.now(UTC).strftime("%m-%d %H:%M:%S"), "export failed\n" + traceback.format_exc(), flush=True)
        if not loop:
            break
        time.sleep(max(30, 300 - (time.time() - t)))
