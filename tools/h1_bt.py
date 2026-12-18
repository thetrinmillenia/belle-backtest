"""Titi, Dec 18: does the 1H structure shift give the move before the 4H? ES, 1H bars (2 years), same MSS rule as the morning read. Test only."""
import statistics as S, pandas as pd, yfinance as yf
ET = "America/New_York"
df = yf.download("ES=F", interval="1h", period="730d", progress=False, auto_adjust=False)
df.columns = [c[0].lower() if isinstance(c, tuple) else c.lower() for c in df.columns]
df.index = pd.to_datetime(df.index, utc=True).tz_convert(ET)
df = df[["open", "high", "low", "close"]].dropna()
b = (df.index - pd.Timedelta(hours=18)).floor("4h") + pd.Timedelta(hours=18)
g4 = df.groupby(b).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
def flips(g, hrs):
    hs, ls, cl = g.high.values, g.low.values, g.close.values; sh = sl = tr = None; out = []
    for j in range(len(g)):
        i = j - 2
        if i >= 2:
            if hs[i] > max(hs[i-2], hs[i-1], hs[i+1], hs[i+2]): sh = hs[i]
            if ls[i] < min(ls[i-2], ls[i-1], ls[i+1], ls[i+2]): sl = ls[i]
        if sl is not None and cl[j] < sl and tr != "bearish": tr = "bearish"; out.append((g.index[j] + pd.Timedelta(hours=hrs), tr, cl[j]))
        elif sh is not None and cl[j] > sh and tr != "bullish": tr = "bullish"; out.append((g.index[j] + pd.Timedelta(hours=hrs), tr, cl[j]))
    return out[1:]
F1, F4 = flips(df, 1), flips(g4, 4)   # time = when the candle CLOSED (when you could know it)
print("START", df.index[0].date(), "to", df.index[-1].date(), "| 1H shifts", len(F1), "| 4H shifts", len(F4))
def px(t, h):
    x = df[df.index >= t + pd.Timedelta(hours=h - 1)]
    return x.close.iloc[0] if len(x) else None
lead, first = [], 0
for t4, tr, c4 in F4:
    prev = [f for f in F1 if f[0] <= t4]
    if prev and prev[-1][1] == tr:
        first += 1; lead.append((t4 - prev[-1][0]).total_seconds() / 3600)
print(f"A) 4H shifts where the 1H already pointed that way: {first} of {len(F4)} ({first/len(F4)*100:.0f}%)")
print(f"   1H came first by a median {S.median(lead):.0f} hours (middle half {S.quantiles(lead, n=4)[0]:.0f} to {S.quantiles(lead, n=4)[2]:.0f} h)")
fol = 0
for t1, tr, c in F1:
    nxt = [f for f in F4 if t1 < f[0] <= t1 + pd.Timedelta(hours=24)]
    cur4 = [f for f in F4 if f[0] <= t1]
    if (cur4 and cur4[-1][1] == tr) or any(f[1] == tr for f in nxt): fol += 1
print(f"B) 1H shifts where the 4H was already that way or turned that way within 24h: {fol} of {len(F1)} ({fol/len(F1)*100:.0f}%)")
def move(F, name):
    for h in (4, 8, 24):
        v = [(px(t, h) - c) * (1 if tr == "bullish" else -1) for t, tr, c in F if px(t, h) is not None]
        print(f"   {name} shift, ES {h}h later: right way {sum(x > 0 for x in v)/len(v)*100:.0f}% · avg {S.mean(v):+.1f} pts ({len(v)})")
print("C) Does the move follow? (ES points in the shift's direction)")
move(F1, "1H"); move(F4, "4H")
with4 = [f for f in F1 if [g for g in F4 if g[0] <= f[0]] and [g for g in F4 if g[0] <= f[0]][-1][1] == f[1]]
against4 = [f for f in F1 if f not in with4]
print("D) 1H shift WITH the 4H trend vs AGAINST it"); move(with4, "1H with 4H"); move(against4, "1H against 4H")
