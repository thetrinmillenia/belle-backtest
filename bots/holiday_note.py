"""Holiday reminder for Belle's morning read (Titi, Dec 29 2026: "a reminder during the morning reads for next year").
Heads-up only, starts Jan 2027, blocks nothing. Dates: data/holidays.csv. Stats: SPY on Trump in office days since 2017,
results/holiday_study_2026-12-29.md. Holidays with under 20 days of data show no stats."""
import csv
import datetime as dt

START = dt.date(2027, 1, 1)
CLOSED = {   # NYSE full closures
    dt.date(2027, 1, 1): "New Year's", dt.date(2027, 1, 18): "MLK", dt.date(2027, 2, 15): "Presidents Day", dt.date(2027, 3, 26): "Good Friday",
    dt.date(2027, 5, 31): "Memorial Day", dt.date(2027, 6, 18): "Juneteenth", dt.date(2027, 7, 5): "July 4", dt.date(2027, 9, 6): "Labor Day",
    dt.date(2027, 11, 25): "Thanksgiving", dt.date(2027, 12, 24): "Christmas"}
EARLY = {dt.date(2027, 11, 26)}   # 13:00 ET close
STATS = {   # (% up days, range vs normal)
    "MLK": (68, "about normal"), "Presidents": (58, "a little smaller than normal"), "Good Friday": (58, "about normal"),
    "Memorial": (54, "about normal"), "July 4": (75, "about normal"), "Labor": (38, "about normal"),
    "Thanksgiving": (67, "smaller than normal"), "Christmas": (63, "much smaller than normal"), "New Year's": (65, "a little bigger than normal"),
    "between Rosh Hashanah and Yom Kippur": (60, "bigger than normal"), "Passover": (59, "a little smaller than normal"), "Hanukkah": (48, "about normal")}


def holiday_note(d, path="data/holidays.csv"):
    if d < START:
        return ""
    with open(path) as fh:
        r = next((x for x in csv.DictReader(fh) if x["date"] == str(d)), None) or {}
    us, jw = r.get("us_holiday_week", ""), r.get("jewish_holiday", "")
    stat = lambda k: f"Past ones since 2017 (Trump in office): {STATS[k][0]}% up days, range {STATS[k][1]}" if k in STATS else ""
    out = []
    if us:
        out.append("\n".join(x for x in (f"🗓️ **HOLIDAY WEEK: {us.upper()}**", stat(us)) if x))
    if jw:
        name = jw[0].upper() + jw[1:]
        out.append("\n".join(x for x in (f"🗓️ **JEWISH HOLIDAY: {name}**" if "between" not in jw else f"🗓️ **{name}**", stat(jw)) if x))
    nxt = d + dt.timedelta(days=1)
    while nxt.weekday() > 4:
        nxt += dt.timedelta(days=1)
    if d in EARLY:
        out.append("⏰ **EARLY CLOSE TODAY** 13:00 ET (12:00 CT)")
    if nxt in CLOSED:
        out.append(f"🗓️ **MARKET CLOSED {nxt:%a} {nxt.month}/{nxt.day}** ({CLOSED[nxt]})")
    return "\n\n".join(out)
