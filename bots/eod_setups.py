"""EOD setup scanner, built from Titi's own EOD trades and lessons (Dec 10 2026). SPY 5m bars, 13:30 to 15:55 ET.

  SWEEP  (Dec 9 SPX 7240C +1,861%, Nov 30 SPX 7360P, Dec 9 "PDL was swept EOD then we ripped"):
         a 5m candle takes out the low of day (or high of day) with a wick at least 2x its body. Entry on a later
         5m close back above that candle's 0.5 (calls) / below it (puts), within 30 minutes. Stop past the wick.
         Stronger when the sweep also takes a level (PDL / PDH, weekly open, the 10:00 4H candle low / high).
  FLAG   (Dec 9 SPX 7160P +700%): a 5m pole (1.00+ SPY in 4 candles or less), then 3 to 6 tight candles that hold
         (flag range under 60% of the pole, no new extreme), then a 5m close through the flag: trade with the pole.
         Must be on the right side of the 50 EMA (puts under it, calls over it). Stop past the flag.
         Target: the 1H CE (the middle of the last finished 1H candle) when it is ahead, then the shared levels.
  NEWS   (Dec 9 FOMC): after a red news candle, a sweep that makes a new low (high) of day trades back toward the
         news candle: its middle is added as a target.
  CHOP   (EOD cleanup, 31 of 49 losing Belle EOD alerts were flips): a FLAG that flips the afternoon's direction is
         noted in the post, never skipped (Titi, Dec 10: no EOD skips).
  TARGET Every setup needs a target at least 0.30 SPY ahead or it is not a trade.
"""

WICK_X = 2.0
POLE_MIN = 1.00
MIN_GAP = 0.30


def ema(vals, n):
    k, e, out = 2 / (n + 1), None, []
    for v in vals:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out


def hour_ce(B, m_now):
    """Middle of the last finished 1H candle (09:30, 10:30, ... ET hourly candles)."""
    starts = [570 + 60 * i for i in range(7)]
    done = [s for s in starts if s + 60 <= m_now]
    if not done:
        return None
    g = [b for b in B if done[-1] <= b["m"] < done[-1] + 60]
    return (max(b["h"] for b in g) + min(b["l"] for b in g)) / 2 if g else None


def scan(B, hist_closes, lv, news_m=None, taken=()):
    """B: today's finished SPY 5m bars. hist_closes: earlier days' 5m closes (for the EMAs). lv: shared levels dict.
    taken: directions already traded this afternoon. Returns a setup dict for the LAST bar, or None."""
    if len(B) < 20:
        return None
    last = B[-1]
    if not (810 <= last["m"] <= 950):
        return None
    closes = list(hist_closes) + [b["c"] for b in B]
    e50 = ema(closes, 50)[-1]
    e14 = ema(closes, 14)[-1]
    lv = dict(lv)
    four = [b for b in B if 600 <= b["m"] < 840]
    if four and last["m"] >= 840:
        lv["4H low (10:00)"] = min(b["l"] for b in four)
        lv["4H high (10:00)"] = max(b["h"] for b in four)
    news = next((b for b in B if news_m is not None and b["m"] == news_m), None)
    out = None

    # SWEEP: look back up to 6 candles for the sweep candle, the last candle is the confirming close
    for i in range(len(B) - 2, max(len(B) - 8, 0), -1):
        s = B[i]
        if s["m"] < 800:
            break
        before = B[:i]
        body = max(abs(s["c"] - s["o"]), 0.02)
        lo_wick = min(s["o"], s["c"]) - s["l"]
        hi_wick = s["h"] - max(s["o"], s["c"])
        mid = (s["h"] + s["l"]) / 2
        later = B[i + 1:-1]
        if s["l"] < min(b["l"] for b in before) and lo_wick >= WICK_X * body and last["c"] > mid \
                and all(b["c"] <= mid for b in later) and min(b["l"] for b in B[i:]) >= s["l"]:
            took = [k for k, v in lv.items() if s["l"] < v <= min(b["l"] for b in before) + 0.5 and "high" not in k and k != "PDH"]
            out = {"type": "SWEEP", "dir": 1, "stop": s["l"] - 0.05, "sig": s,
                   "why": f"Low of day sweep at {s['m'] // 60:02d}:{s['m'] % 60:02d} ET (wick {lo_wick / body:.1f}x the body"
                          + (f", took the {', '.join(took)}" if took else "") + "), 5m close back above its 0.5"}
            break
        if s["h"] > max(b["h"] for b in before) and hi_wick >= WICK_X * body and last["c"] < mid \
                and all(b["c"] >= mid for b in later) and max(b["h"] for b in B[i:]) <= s["h"]:
            took = [k for k, v in lv.items() if s["h"] > v >= max(b["h"] for b in before) - 0.5 and "low" not in k and k != "PDL"]
            out = {"type": "SWEEP", "dir": -1, "stop": s["h"] + 0.05, "sig": s,
                   "why": f"High of day sweep at {s['m'] // 60:02d}:{s['m'] % 60:02d} ET (wick {hi_wick / body:.1f}x the body"
                          + (f", took the {', '.join(took)}" if took else "") + "), 5m close back under its 0.5"}
            break

    # FLAG: pole, then 3 to 6 tight candles, then the break on the last candle
    if not out:
        for fl in range(3, 7):
            flag = B[-1 - fl:-1]
            pole = B[-1 - fl - 4:-1 - fl]
            if len(pole) < 2 or len(flag) < fl:
                continue
            fh, flo = max(b["h"] for b in flag), min(b["l"] for b in flag)
            down = pole[0]["h"] - min(b["l"] for b in pole)
            up = max(b["h"] for b in pole) - pole[0]["l"]
            if down >= POLE_MIN and fh - flo <= 0.6 * down and flo >= min(b["l"] for b in pole) - 0.05 \
                    and last["c"] < flo and last["c"] < e50:
                out = {"type": "FLAG", "dir": -1, "stop": fh + 0.05, "sig": flag,
                       "why": f"5m bear flag break: {down:.2f} pole, {fl} candle flag {flo:.2f} to {fh:.2f}, closed under it, under the 50 EMA"}
                break
            if up >= POLE_MIN and fh - flo <= 0.6 * up and fh <= max(b["h"] for b in pole) + 0.05 \
                    and last["c"] > fh and last["c"] > e50:
                out = {"type": "FLAG", "dir": 1, "stop": flo - 0.05, "sig": flag,
                       "why": f"5m bull flag break: {up:.2f} pole, {fl} candle flag {flo:.2f} to {fh:.2f}, closed over it, over the 50 EMA"}
                break
        if out and taken and out["dir"] not in taken:   # Dec 10 (Titi): no EOD skips, the flip is only noted
            out["why"] += " (flips the afternoon's earlier direction)"
    if not out:
        return None

    d, px = out["dir"], last["c"]
    tg = dict(lv)
    ce = hour_ce(B, last["m"] + 5)
    if ce is not None:
        tg["1H CE"] = ce
    if news and out["type"] == "SWEEP":
        tg["News candle 0.5"] = (news["h"] + news["l"]) / 2
        out["why"] += "; back toward the news candle"
    ahead = sorted([(v, k) for k, v in tg.items() if (v - px) * d >= MIN_GAP], key=lambda x: abs(x[0] - px))
    if not ahead:
        print("no target ahead, not a trade:", out["why"])
        return None
    out["targets"] = ahead[:2]
    out["ema"] = (round(e14, 2), round(e50, 2))
    return out


# ---- Dec 10 (Titi): liquidity and premium / discount, the direction for the EOD bots ----
# Backtest 58 days (tools/eod_dir_bt.py): 14:00 and 15:00 premium/discount of the last swing range 55% (old rule 45% / 52%);
# 15:50 last liquidity sweep 65%, sweep else premium/discount 62% every day (NQ first candle 46%).
def pivots(B):
    """5m swing highs / lows (2 candles each side): internal structure."""
    hi, lo = [], []
    for i in range(2, len(B) - 2):
        if B[i]["h"] >= max(B[j]["h"] for j in (i - 2, i - 1, i + 1, i + 2)):
            hi.append((B[i]["m"], B[i]["h"]))
        if B[i]["l"] <= min(B[j]["l"] for j in (i - 2, i - 1, i + 1, i + 2)):
            lo.append((B[i]["m"], B[i]["l"]))
    return hi, lo


def last_sweep(B, pdh, pdl):
    """Most recent liquidity sweep: +1 sell side swept (go for buy side, calls), -1 buy side swept (puts), 0 none.
    Sell side = an untaken swing low, the low of day or PDL; buy side = an untaken swing high, the high of day or PDH.
    A sweep = the wick takes it and the candle closes back."""
    hi, lo = pivots(B)
    ev, what = 0, ""
    for i, b in enumerate(B):
        prior = B[:i]
        ph = max(x["h"] for x in prior) if prior else None
        pl = min(x["l"] for x in prior) if prior else None
        hs = [(v, "swing high") for (m, v) in hi if m < b["m"] - 10] + [(pdh, "PDH")]
        ls = [(v, "swing low") for (m, v) in lo if m < b["m"] - 10] + [(pdl, "PDL")]
        hs = [(v, n) for v, n in hs if v is not None and (ph is None or ph <= v)]
        ls = [(v, n) for v, n in ls if v is not None and (pl is None or pl >= v)]
        for v, n in hs:
            if b["h"] > v and b["c"] < v:
                ev, what = -1, f"buy side ({n} {v:.2f}) swept at {b['m'] // 60:02d}:{b['m'] % 60:02d}"
        for v, n in ls:
            if b["l"] < v and b["c"] > v:
                ev, what = 1, f"sell side ({n} {v:.2f}) swept at {b['m'] // 60:02d}:{b['m'] % 60:02d}"
    return ev, what


def premium_discount(B, swing=True):
    """+1 in discount (calls), -1 in premium (puts). swing=True: the last swing high / low range, else the day's range."""
    px = B[-1]["c"]
    if swing:
        hi, lo = pivots(B)
        if hi and lo:
            top, bot = max(hi[-1][1], lo[-1][1]), min(hi[-1][1], lo[-1][1])
            eq = (top + bot) / 2
            return (1 if px < eq else -1), f"{'discount' if px < eq else 'premium'} of the last swing range {bot:.2f} to {top:.2f} (EQ {eq:.2f})"
    top, bot = max(b["h"] for b in B), min(b["l"] for b in B)
    eq = (top + bot) / 2
    return (1 if px < eq else -1), f"{'discount' if px < eq else 'premium'} of the day's range {bot:.2f} to {top:.2f} (EQ {eq:.2f})"
