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
                "C": "Partial TP + trail + timer", "D": "rev4 own exits", "E": "3R trail (since 12/14)", "F": "Big-win model, own exits",
                "G": "Chart-pattern match", "H": "Fixed stop, target or time limit", "-": "Unclassified"}
FAMILY = {}
for f, names in {
    "A": "grok claude claude_atr claude_pt75 claude_srx_late grok_late hunter_full1 hunter_re sf_hunter_cap25 winfollow_jev_pt75 "
         "winfollow_long4 hunter winfollow_ls6 adaptive_regime claude_atr_f grok_srx claude_srx hunter_ls hunter_jev winfollow_jev "
         "winfollow_long4_flip winfollow_ls6_flip winfollow_ls6_dx winfollow_short6 winfollow_long4_sl30 m5m1_al20 rev4_short_filt "
         "rev4_short_align grok_atr",
    "C": "hunter_ls_lb hunter_v2_eg_open combo_c5_rev4_20m cursor3_or_rng sf_cursor3_p72 hunter_v2_eg hunter_v2 duet duet_pre15 duet_pre25 duet_pre25s5 duet_pre25t3 combo_c2_hunt combo_c3_wins combo_c4_reg "
         "combo_c5_rev4 combo_c6_ignfan cursor3 cursor3_sl30 cursor3_h3 cursor3_mr cursor3_or cursor_nolong",
    "B": "m5m1_gs3f m5m1_gs3x m5m1_gs3s m5m1_glc10_late m5m1_al20_x50 winfollow_long4_m5 follow_lb muse cursor2_x50 cursor2_rng "
         "sf_cursor_p72 ai5_sentinel_vol ai5_pulseguard_vol m5m1_glc10 m5m1_gs0 m5m1_gs150 m5m1_gs20 m5m1_gl20 m5m1_gl150 m5m1_al150 m5m1_almax m5m1_gsmax ai5_sentinel ai5_tiered "
         "ai5_apex ai5_pulseguard ai5_newmom combo_c1_winls follow_eg cursor2 cursor adaptive_auto ladder ladder_rev",
    "B+": "deepseek deepseek_pb deepseek_eg_short gemini_lb gemini_mr_pt75 gemini_or_rng sf_gemini_p36 chatgpt_lb chatgpt_pt75 qwen_lb qwen_pt75 "
          "gemini gemini_or gemini_mr gemini_sl30 chatgpt chatgpt_or chatgpt_eg qwen deepseek_eg",
    "D": "rev4_long rev4_srx_rng sf_rev4_long_f_cap25 sf_rev4_short_p36 rev4_long_f rev4_srx rev4_night rev4_short rev4_short_or",
    "E": "gravity_pt75 qwen_eg_x50 sf_follow_p72 hunter_early adaptive_follow adaptive_gravity gemini_h3 qwen_eg hunter_v2_r3",
    "F": "roi8_h3 roi8_hunter roi8_thrust roi8_reclaim roi8_retest roi8_fan roi8_stack roi8_turn "
         "roi8_h3_vol roi8_hunter_vol roi8_turn_vol roi8_turn_six roi8_h3_plus roi8_hunter_plus roi8_reclaim_plus roi8_thrust_plus roi8_turn_plus",
    "G": "sf_fractal_free6 sf_fractal_long6 sf_fractal_short6 sf_fractal_short6b sf_fractal_short6b_tp500 sf_fractal_short6b_up100 "
         "sf_fractal_long3short3 sf_fractal_long3short3_tp500 sf_fractal_ema20m sf_fractal_ema20m_c175 sf_fractal_ema20m_p175 sf_fractal_own6",
    "H": "sf_m5m1_al20 sf_cursor3_or sf_rev4_short_filt sf_follow_eg sf_trend_persist sf_trend_rebound sf_trend_rebound_vol sf_trend_rebound_six sf_popshort",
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
    "ai5_pulseguard_vol": 'Copy of ai5_pulseguard · looser volume condition, so it trades more',
    "ai5_sentinel_vol": 'Copy of ai5_sentinel · looser volume condition, so it trades more',
    "chatgpt_lb": 'Copy of chatgpt · no new longs in a down or flat market',
    "chatgpt_pt75": 'Copy of chatgpt · tighter stop at −75% ROE, and a profit lock once ROE has passed +200%',
    "claude": "Original engine · runs alongside claude_srx, the copy that took its place on 12/07",
    "claude_atr": "Original engine with ATR-based leverage · runs alongside claude_atr_f, the copy that took its place on 12/07",
    "claude_pt75": 'Copy of claude · tighter stop at −75% ROE, and a profit lock once ROE has passed +200%',
    "claude_srx_late": 'Copy of claude_srx · skips late chases: a coin that already ran and whose extreme is over an hour old',
    "combo_c5_rev4_20m": 'Copy of combo_c5_rev4 · minimum 24-hour turnover lowered to $20M',
    "cursor2_rng": 'Copy of cursor2 · new entries only on coins with a wide 24-hour range',
    "cursor2_x50": 'Copy of cursor2 · closes a position that was up 50% ROE and fell back to −50%',
    "cursor3_or_rng": 'Copy of cursor3_or · new entries only on coins with a wide 24-hour range',
    "deepseek": "Original engine · runs alongside deepseek_eg, the copy that took its place on 12/07",
    "deepseek_eg_short": 'Copy of deepseek_eg · only the short side trades',
    "deepseek_pb": 'Copy of deepseek · waits for a 4% pullback before entering · leverage at most 10×',
    "follow_lb": 'Copy of adaptive_follow · no new longs in a down market',
    "gemini_lb": 'Copy of gemini · no new longs in a down market',
    "gemini_mr_pt75": 'Copy of gemini_mr · tighter stop at −75% ROE, and a profit lock once ROE has passed +200%',
    "gemini_or_rng": 'Copy of gemini_or · new entries only on coins with a wide 24-hour range',
    "gravity_pt75": 'Copy of adaptive_gravity · tighter stop at −75% ROE, and a profit lock once ROE has passed +200%',
    "grok": "Original engine · stopped on 12/31; grok_srx carries on its rules",
    "grok_late": 'Copy of grok · skips late chases: a coin that already ran and whose extreme is over an hour old',
    "hunter_full1": 'Copy of hunter · one full entry of 1% of balance instead of two halves · 3 slots',
    "hunter_ls_lb": 'Copy of hunter_ls · no new longs in a down or flat market',
    "hunter_re": 'Copy of hunter · re-enters when the 1-minute alignment returns while the 5-minute one still holds',
    "hunter_v2_eg_open": 'Copy of hunter_v2_eg · without the open-interest and funding conditions · 4 slots',
    "m5m1_al20_x50": 'Copy of m5m1_al20 · closes a position that was up 50% ROE and fell back to −50%',
    "m5m1_glc10_late": 'Copy of m5m1_glc10 · skips late chases: a coin that already ran and whose extreme is over an hour old',
    "m5m1_gs3f": 'Copy of the G short engine (150M) · enters on a 5-minute 20/50/100 EMA alignment',
    "m5m1_gs3s": 'Copy of the G short engine (150M) · enters and exits on the 5-minute 50/100/200 EMA alignment',
    "m5m1_gs3x": 'Copy of the G short engine (150M) · enters on the 20/50/100 EMA alignment, exits on 50/100/200',
    "muse": 'Own hourly scan, short only · enters after a pullback to the 5-minute EMA20 · stop −125% ROE · $25 × 6 slots',
    "qwen_eg_x50": 'Copy of qwen_eg · closes a position that was up 50% ROE and fell back to −50%',
    "qwen_lb": 'Copy of qwen · no new longs in a down market',
    "qwen_pt75": 'Copy of qwen · tighter stop at −75% ROE, and a profit lock once ROE has passed +200%',
    "rev4_long": "Original engine · runs alongside rev4_long_f, the copy that took its place on 12/07",
    "rev4_srx_rng": 'Copy of rev4_srx · new entries only on coins with a wide 24-hour range · no adds',
    "roi8_h3_plus": 'Copy of roi8_h3 · also enters when the 4-EMA alignment re-forms after a pullback',
    "roi8_h3_vol": 'Copy of roi8_h3 · more trades a day · stop −75% ROE and a profit lock after +200%',
    "roi8_hunter_plus": 'Copy of roi8_hunter · also enters when the 4-EMA alignment re-forms after a pullback',
    "roi8_hunter_vol": 'Copy of roi8_hunter · more trades a day · stop −75% ROE and a profit lock after +200%',
    "roi8_reclaim_plus": 'Copy of roi8_reclaim · also enters when the 4-EMA alignment re-forms after a pullback',
    "roi8_thrust_plus": 'Copy of roi8_thrust · also enters when the 4-EMA alignment re-forms after a pullback',
    "roi8_turn_plus": 'Copy of roi8_turn · trades both sides · a coin stopped twice in a row is blocked for 12 hours',
    "roi8_turn_six": 'Copy of roi8_turn · 6 slots; a stronger signal may replace the weakest position · no trail, 48 hours at most',
    "roi8_turn_vol": 'Copy of roi8_turn · 1.25% of balance × 12 slots',
    "sf_cursor3_or": 'Takes the opposite side of cursor3 signals that agree with the 1-hour trend · stop −125%, target +150% ROE · 24 hours at most',
    "sf_cursor3_p72": 'Copy of cursor3 · pauses new entries for 72 hours after a 15% drop from the balance peak',
    "sf_cursor_p72": 'Copy of cursor · pauses new entries for 72 hours after a 15% drop from the balance peak',
    "sf_follow_eg": 'Enters follow_eg signals on a pullback limit order · stop −125%, target +150% ROE · 48 hours at most',
    "sf_follow_p72": 'Copy of adaptive_follow · pauses new entries for 72 hours after a 15% drop from the balance peak',
    "sf_fractal_ema20m": 'Long when the 5-minute 4-EMA alignment completes and the chart resembles past big wins · stop −125% ROE, break-even lock, then alignment exit · $25 × 6 slots',
    "sf_fractal_ema20m_c175": 'Copy of sf_fractal_ema20m · adds a swing-high exit and a giveback exit after a 15-minute spike',
    "sf_fractal_ema20m_p175": 'Copy of sf_fractal_ema20m · adds a prior-high exit tuned for this engine and a giveback exit after a 15-minute spike',
    "sf_fractal_free6": "Compares each coin's recent chart with past charts and enters the way the closest matches moved · long or short, any mix · target +300% · $25 per entry × 6 slots · stop −300% ROE · out after 24 hours",
    "sf_fractal_long3short3": "Compares each coin's recent chart with past charts and enters the way the closest matches moved · 3 long and 3 short slots · target +300% · $25 per entry × 6 slots · stop −300% ROE · out after 24 hours",
    "sf_fractal_long3short3_tp500": 'Copy of sf_fractal_long3short3 · target raised to +500% ROE',
    "sf_fractal_long6": "Compares each coin's recent chart with past charts and enters the way the closest matches moved · long only · target +300% · $25 per entry × 6 slots · stop −300% ROE · out after 24 hours",
    "sf_fractal_own6": "Follows another paper engine's entry when the chart resembles that engine's own past big wins · exits with that engine · $25 × 6 slots",
    "sf_fractal_short6": "Compares each coin's recent chart with past charts and enters the way the closest matches moved · short only · target +300% · $25 per entry × 6 slots · stop −300% ROE · out after 24 hours",
    "sf_fractal_short6b": "Compares each coin's recent chart with past charts and enters the way the closest matches moved · short only, looser vote, most traded coins first · target +300% · $25 per entry × 6 slots · stop −300% ROE · out after 24 hours",
    "sf_fractal_short6b_tp500": 'Copy of sf_fractal_short6b · target raised to +500% ROE',
    "sf_fractal_short6b_up100": 'Copy of sf_fractal_short6b · never shorts a coin that is up more than 100% in 24 hours',
    "sf_gemini_p36": 'Copy of gemini · pauses new entries for 36 hours after a 15% drop from the balance peak',
    "sf_hunter_cap25": 'Copy of hunter · at most $25 per entry',
    "sf_m5m1_al20": 'Shorts 30 minutes after an m5m1_al20 long when volume has faded · stop −125% ROE, break-even after +100% · 24 hours at most',
    "sf_popshort": 'Shorts a coin that spiked and then broke down · stop −250% ROE · 8% trail after a 20% move · 48 hours at most · 2.5% of balance × 6 slots',
    "sf_rev4_long_f_cap25": 'Copy of rev4_long_f · at most $25 per entry',
    "sf_rev4_short_filt": 'Enters rev4_short_filt signals on a pullback limit order · stop −125%, target +150% ROE · 48 hours at most',
    "sf_rev4_short_p36": 'Copy of rev4_short · pauses new entries for 36 hours after a 15% drop from the balance peak',
    "sf_trend_persist": 'Follows coins that stay on the trend list, long and short · stop −125% ROE · 24-hour hold · 2.5% of balance × 6 slots',
    "sf_trend_rebound": 'Shorts the first hourly bounce of a falling coin on the trend list · stop −125% ROE · 24-hour hold · 2.5% of balance × 6 slots',
    "sf_trend_rebound_six": 'Copy of sf_trend_rebound · 6 slots; a stronger signal may replace the weakest position',
    "sf_trend_rebound_vol": 'Copy of sf_trend_rebound · 1.5% of balance × 10 slots',
    "winfollow_jev_pt75": 'Copy of winfollow_jev · tighter stop at −75% ROE, and a profit lock once ROE has passed +200%',
    "winfollow_long4_m5": 'Copy of winfollow_long4 · exits on the 5-minute alignment instead of the 1-minute one',
}


# Only engines listed in FAMILY are published, so a new engine never appears with an unreviewed description (2026-12-31).
# An engine named here stays off the site even when it is listed.
HOLD = set()

# Copies started on another engine's rules: change notes dated before the copy's own start belong to the original.
COPIES = set("""
gemini_mr_pt75 chatgpt_pt75 qwen_pt75 claude_pt75 gravity_pt75 winfollow_jev_pt75 deepseek_eg_short cursor2_x50 qwen_eg_x50 m5m1_al20_x50
claude_srx_late m5m1_glc10_late grok_late cursor2_rng gemini_or_rng cursor3_or_rng rev4_srx_rng hunter_re hunter_v2_eg_open hunter_full1
combo_c5_rev4_20m ai5_sentinel_vol ai5_pulseguard_vol winfollow_long4_m5 m5m1_gs3f m5m1_gs3x m5m1_gs3s
""".split())

# Entry notes of the chart-pattern papers are model scores; the site shows what triggered the entry instead.
ENTRY_PUBLIC = {"sf_fractal_own6": "chart matches this engine's own past big wins"}


def entry_public(engine, text):
    if engine in ENTRY_PUBLIC:
        return ENTRY_PUBLIC[engine]
    return "chart-pattern match" if engine.startswith("sf_fractal") else text


_OFF = ("Ledger correction: a position left open while the engine was offline (11/09 – 12/18) had been closed at the 12/18 price. "
        "It is now booked where the engine's own exit rule would have closed it. Later entry sizes were not recomputed.")
_DELIST = "A position in a delisted coin was settled at the last traded price. Paper positions in delisted coins are now settled by an hourly check."
NOTES = {e: [dict(date="2026-12-31", tag="ledger", text=_OFF)] for e in ("qwen_lb", "follow_lb", "hunter_ls_lb", "deepseek_pb")}
NOTES.update({e: [dict(date="2026-12-31", tag="ledger", text=_DELIST)] for e in ("gemini_h3", "roi8_fan")})


def changes_of(engine, items, start):
    day = (wpg(start) or "")[:10]
    own = [c for c in items if engine not in COPIES or str(c.get("date") or "")[:10] >= day]
    return (NOTES.get(engine, []) + own)[:40]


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
    total = get("/api/total?all=1")
    rows = total.get("rows") or []
    engines, all_open, daily, held = [], [], {}, []
    for r in rows:
        e = r["engine"]
        if not r.get("live") and (e in HOLD or e not in FAMILY):
            held.append(e)
            continue
        try:
            d = get("/api/trades?engine=" + urllib.request.quote(e))
        except Exception as ex:
            print("skip", e, ex, flush=True); continue
        opens = d.get("open_positions") or []
        ps = positions(d.get("closed_trades"), opens)
        deps = d.get("deposits") or []
        dep_sum = sum(float(x.get("amount") or 0) for x in deps) if isinstance(deps, list) else float(r.get("deposits") or 0)
        eq = float(d.get("equity") or r.get("equity") or 0)  # live /api/trades equity; /api/total summary is up to 10 min stale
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
                   equity=round(eq, 2), deposits=round(dep_sum, 2), deposit_n=max(0, sum(1 if float(x.get("amount") or 0) > 0 else -1 for x in deps)) if isinstance(deps, list) else int(r.get("deposit_n") or 0),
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
                   exit_label=(d.get("exit_mode") or {}).get("label", ""), label=LABEL_EN.get(e) or r.get("name") or d.get("engine_label") or e)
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
                        roi=round(p["roi"], 1), parts=p["n"], reason=p["reason"], kind=p["kind"], entry_reason=entry_public(e, p.get("entry_reason", "")),
                        entry_price=p.get("entry_price"), exit_price=p.get("exit_price"),
                        margin=round(p["margin"], 2),
                        stake_pct=stake_pct(p["margin"], p["entry_ts"]))
        pos_no = {id(p): i + 1 for i, p in enumerate(ps)}
        detail = dict(row, label=LABEL_EN.get(e) or d.get("engine_label") or e, peak=d.get("peak"), start_equity=d.get("start_equity"),
                      exit_mode=d.get("exit_mode"), entry_size=es, changes=changes_of(e, (d.get("changes") or {}).get("items", []), start),
                      deposits_list=deps if isinstance(deps, list) else [], curve=curve,
                      big_list=[trade_dict(p, pos_no[id(p)]) for p in sorted(big, key=lambda p: -p["exit_ts"])],
                      open=[dict(symbol=o.get("symbol"), side=o.get("side"), entry=wpg(o.get("entry_ts")),
                                 entry_ts=int(float(o.get("entry_ts") or 0)), lev=o.get("leverage"),
                                 margin=o.get("margin"), entry_price=o.get("entry_price"), price=o.get("current_price"),
                                 stop=o.get("stop_price"), pnl=o.get("unrealized_pnl"), roi=o.get("unrealized_roi"),
                                 kind=o.get("entry_kind"), entry_reason=entry_public(e, entry_reason_of(o)),
                                 hold_h=round((now - float(o.get("entry_ts") or now)) / 3600, 1),
                                 stake_pct=stake_pct(float(o.get("margin") or 0), int(float(o.get("entry_ts") or 0))))
                            for o in opens],
                      trades=[trade_dict(p, pos_no[id(p)]) for p in reversed(ps[-300:])])
        json.dump(public(detail), open(os.path.join(OUT, "engine", e + ".json.tmp"), "w"), ensure_ascii=False)
        os.replace(os.path.join(OUT, "engine", e + ".json.tmp"), os.path.join(OUT, "engine", e + ".json"))

    if held:
        print("not published (no FAMILY entry):", " ".join(sorted(held)), flush=True)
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
    def prev():
        # 2026-12-22: a cycle where the 8089 API is unreachable makes compute() swallow the
        # per-engine errors and return all-zero ports; never overwrite good data with that.
        try:
            old = json.load(open(os.path.join(OUT, "portfolio.json")))
            return old if old.get("ports") else None
        except Exception:
            return None
    try:
        r = pc.compute(int(now))
    except Exception as ex:
        return prev() or dict(error=str(ex))
    accs = [a for p in r.get("ports", []) for a in p.get("accounts", [])]
    if accs and (any(a.get("err") for a in accs)
                 or all(not a.get("n") and not a.get("realized") and not a.get("unreal") for a in accs)):
        old = prev()
        if old and old.get("start") == r.get("start"):
            print("portfolio: empty/error response, keeping previous portfolio.json", flush=True)
            return old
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
