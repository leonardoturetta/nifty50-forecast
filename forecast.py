"""Forecast the March 2027 Nifty 50 change from NSE's public files, and score the method on past reviews.

    python forecast.py            # needs data/, which fetch.py fills
"""
import csv, json, pathlib
import numpy as np, pandas as pd
from rule import nifty100_changes, select

D = pathlib.Path(__file__).parent / "data"
RENAMED = {"ZOMATO": "ETERNAL", "LTIM": "LTM", "TATAMOTORS": "TMPV"}
# These join F&O on 27 Jan 2027 per NSE (subject to its final eligibility check), before the review is decided.
FO_FROM_27_JAN = {"TMCV"}
# Under 10% free float, so NSE keeps them out of the Nifty 100 however large they are.
FLOAT_TOO_SMALL = {"LICI", "ICICIAMC", "SBIFUNDS"}
# Free-float share of big stocks outside the Nifty 100, worked out from index weights in NSE's Midcap 150 factsheet
# (30 Nov 2026), scaled by Indian Hotels, whose share NSE publishes. "Below 1.46% weight" stocks get their upper limit.
MIDCAP_FACTOR = {"LAURUSLABS": .720, "BHEL": .419, "GROWW": .444, "LENSKART": .489, "INDIANB": .483, "LODHA": .484, "INDHOTEL": .615}
MONTH = lambda day: pd.Timestamp(day).strftime("%b%y").lower()

# Spin-offs sit in the index for a few days as an extra 51st stock; NSE then drops them. Not a real slot.
SPIN_OFF_PLACEHOLDERS = {"ITCHOTELS", "DUMMYHDLVR"}

REVIEWS = {  # name: (first day, last day, F&O list used, actual swaps, averages NSE published in Rs crore)
    "Mar 2025": ("2024-08-01", "2025-01-31", "20250220", {"in": {"ETERNAL", "JIOFIN"}, "out": {"BPCL", "BRITANNIA"}},
        dict(ETERNAL=169837, JIOFIN=104387, BPCL=60928, BRITANNIA=64151, INDIGO=86688, HAL=82993, HEROMOTOCO=64181, EICHERMOT=66764)),
    "Sep 2025": ("2025-02-01", "2025-07-31", "20250821", {"in": {"INDIGO", "MAXHEALTH"}, "out": {"HEROMOTOCO", "INDUSINDBK"}},
        dict(HEROMOTOCO=52336, INDUSINDBK=55270, INDIGO=113908, MAXHEALTH=84555, HAL=82531, DIVISLAB=78577, ADANIENT=62665, APOLLOHOSP=69203)),
    "Mar 2026": ("2025-08-01", "2026-01-31", "20260220", {"in": set(), "out": set()}, {}),
    "Sep 2026": ("2026-02-01", "2026-07-31", "20260807", {"in": {"BSE"}, "out": {"WIPRO"}},
        dict(BSE=140879, WIPRO=55930, TVSMOTOR=84566, DIVISLAB=82930, HDFCLIFE=65666, TATACONSUM=73054)),
}


def full_caps(a, b):
    """Full market cap (Rs crore), one column per trading day."""
    cols = {}
    for f in sorted((D / "daily").glob("*.csv")):
        if a <= f.stem <= b:
            s = pd.read_csv(f)
            s["symbol"] = s.symbol.replace(RENAMED)
            cols[f.stem] = pd.to_numeric(s.drop_duplicates("symbol").set_index("symbol").mcap, errors="coerce")
    return pd.DataFrame(cols) / 1e7


def index_caps(month):
    """NSE's own month-end free-float caps for the Nifty 50 and the Nifty Next 50."""
    out = {}
    for name in ("nifty50", "niftynext50"):
        with open(D / "monthly" / f"x_{month}" / f"{name}_mcwb.csv", errors="replace") as h:
            for r in csv.reader(h):
                if len(r) > 6 and r[0].strip().isdigit():
                    out[RENAMED.get(r[1].strip(), r[1].strip())] = (float(r[5].replace(",", "")), name)
    return out


def free_float(a, b):
    """Daily free-float cap = daily full cap x (NSE month-end free-float cap / full cap that day)."""
    full, factor = full_caps(a, b), {}
    for m in sorted({c[:7] for c in full}):
        path = D / "monthly" / f"x_{MONTH(m)}"
        if path.exists():
            last = [c for c in full if c.startswith(m)][-1]
            factor[m] = pd.Series({s: v / full.at[s, last] for s, (v, _) in index_caps(MONTH(m)).items() if s in full.index})
        else:
            factor[m] = pd.Series(dtype=float)  # month not published yet: carry the last one forward
    w = pd.DataFrame(factor).ffill(axis=1).bfill(axis=1)
    return full, pd.DataFrame({c: full[c].reindex(w.index) * w[c[:7]] for c in full})


def next_factor(symbol, after):
    """Free-float share from the first NSE file after `after` that lists the symbol (for stocks that had just joined)."""
    for m in pd.date_range(after, periods=4, freq="MS"):
        if (D / "monthly" / f"x_{MONTH(m)}").exists() and symbol in index_caps(MONTH(m)):
            full = full_caps(f"{m:%Y-%m}-01", f"{m:%Y-%m}-31")
            return index_caps(MONTH(m))[symbol][0] / full.at[symbol, full.columns[-1]]


def review(full, ff, members, next50, fo, end):
    """Step 1: Nifty 100 changes. Step 2: Nifty 50 changes from the updated pool."""
    full_avg, avg = full.mean(axis=1), ff.mean(axis=1)
    rank = full_avg.rank(ascending=False)
    pool = [s for s in rank.index if s not in members and s not in next50 and s not in FLOAT_TOO_SMALL]
    leaving, joining = nifty100_changes(rank, members + next50, pool)
    outside = {}
    for s in [x for x in next50 if x not in leaving] + joining:
        if s not in fo: continue
        # One share for the whole window: NSE caps some Next 50 weights, which distorts individual months.
        share = (ff.loc[s] / full.loc[s]).dropna().iloc[-1] if s in ff.index else MIDCAP_FACTOR.get(s) or next_factor(s, end)
        if share is None: print("  no free float for", s); continue
        outside[s] = full_avg[s] * share
    return select({s: avg[s] for s in members}, outside, [m for m in members if m in leaving]), leaving, joining, outside


def read_fo(tag):
    return {RENAMED.get(s.strip(), s.strip()) for s in (D / "fo" / f"{tag}.txt").read_text().split("\n") if s.strip()}


def backtest():
    rows, errs = [], []
    for name, (a, b, tag, actual, published) in REVIEWS.items():
        full, ff = free_float(a, b)
        listed = index_caps(MONTH(b))
        members = [s for s, (_, i) in listed.items() if i == "nifty50" and s not in SPIN_OFF_PLACEHOLDERS]
        assert len(members) == 50, (name, len(members))
        next50 = [s for s, (_, i) in listed.items() if i == "niftynext50" and s in full.index]
        swaps, leaving, joining, outside = review(full, ff, members, next50, read_fo(tag), b)
        got = {"in": {x for x, _ in swaps}, "out": {y for _, y in swaps}}
        rows.append((name, full.shape[1], got, actual, got == actual, leaving, joining))
        mine = {**ff.mean(axis=1)[members].to_dict(), **outside}
        errs += [(name, s, v, mine.get(s, np.nan), mine.get(s, np.nan) / v - 1) for s, v in published.items()]
    return rows, pd.DataFrame(errs, columns=["review", "symbol", "nse", "mine", "error"])


def simulate(full, ff, members, next50, fo, end, days_left, n=4000, seed=7):
    """Replay random past days for the days left. Whole days are drawn, so stocks still move together."""
    rng = np.random.default_rng(seed)
    top = full.mean(axis=1).nlargest(300).index.union(members + next50)
    full, ff = full.loc[top], ff.reindex(top)
    r = np.log(full).diff(axis=1).iloc[:, 1:].fillna(0).clip(-.2, .2).to_numpy()
    paths = np.exp(np.cumsum(r[:, rng.integers(0, r.shape[1], (n, days_left))], axis=2)).sum(axis=2)
    count = full.notna().sum(axis=1).to_numpy()[:, None]
    grow = (full.sum(axis=1).to_numpy()[:, None] + full.ffill(axis=1).iloc[:, -1].to_numpy()[:, None] * paths) / (count + days_left)
    share = (ff / full).ffill(axis=1).iloc[:, -1]
    share = share.fillna(pd.Series(MIDCAP_FACTOR)).fillna(0).to_numpy()[:, None]
    past = ff.sum(axis=1).to_numpy()[:, None]
    flo = np.where(past > 0, (past + ff.iloc[:, -1].fillna(0).to_numpy()[:, None] * paths) / (count + days_left), grow * share)
    order = (-grow).argsort(axis=0).argsort(axis=0) + 1
    pool = [s for s in top if s not in members and s not in next50 and s not in FLOAT_TOO_SMALL]
    ins, outs, exact, joined = {}, {}, {}, {}
    for k in range(n):
        rank, v = dict(zip(top, order[:, k])), dict(zip(top, flo[:, k]))
        leaving, joining = nifty100_changes(rank, members + next50, pool)
        cand = {s: v[s] for s in [x for x in next50 if x not in leaving] + joining if s in fo}
        s = select({m: v[m] for m in members}, cand, [m for m in members if m in leaving])
        for x, y in s:
            ins[x] = ins.get(x, 0) + 1; outs[y] = outs.get(y, 0) + 1
        for j in joining: joined[j] = joined.get(j, 0) + 1
        key = "in " + ", ".join(sorted(x for x, _ in s)) + " / out " + ", ".join(sorted(y for _, y in s))
        exact[key] = exact.get(key, 0) + 1
    order_ = lambda d: {k: round(v / n, 3) for k, v in sorted(d.items(), key=lambda t: -t[1])}
    return order_(ins), order_(outs), order_(exact), order_(joined)


EVENTS = [  # notice date, last close before the change, in, out (from NSE notices)
    ("2024-02-28", "2024-03-27", ["SHRIRAMFIN"], ["UPL"]), ("2024-08-23", "2024-09-27", ["TRENT", "BEL"], ["LTM", "DIVISLAB"]),
    ("2025-02-21", "2025-03-27", ["ETERNAL", "JIOFIN"], ["BPCL", "BRITANNIA"]),
    ("2025-08-22", "2025-09-29", ["INDIGO", "MAXHEALTH"], ["HEROMOTOCO", "INDUSINDBK"]), ("2026-08-10", "2026-09-29", ["BSE"], ["WIPRO"])]


def price_effect():
    def px(s):
        r = json.loads((D / "prices" / f"{s}.json").read_text())["chart"]["result"][0]
        idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Kolkata").strftime("%Y-%m-%d")
        s = pd.Series(r["indicators"]["quote"][0]["close"], index=idx).dropna()
        return s[~s.index.duplicated()]
    mkt, rows = px("NSEI"), []
    for told, last, ins, outs in EVENTS:
        for side, names in (("added", ins), ("removed", outs)):
            for s in names:
                p = px(s); p = p[p.index.isin(mkt.index)]
                i, j = p.index.searchsorted(told, "right") - 1, p.index.searchsorted(last, "right") - 1
                ex = lambda x, y: (p.iloc[y] / p.iloc[x]) / (mkt[p.index[y]] / mkt[p.index[x]]) - 1
                rows.append((side, s, told, ex(max(i - 60, 0), i), ex(i, j), ex(j, min(j + 20, len(p) - 1))))
    return pd.DataFrame(rows, columns=["side", "symbol", "notice", "60 days before notice", "notice to change", "20 days after"])


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    rows, errs = backtest()
    print("PAST REVIEWS")
    for n, d, g, x, ok, lv, jn in rows: print(f"  {n}: {'MATCH' if ok else 'MISS'} ({d} days)\n    got {g}\n    actual {x}\n    Nifty 100 out {lv} in {jn}")
    print(errs.assign(error=(errs.error * 100).round(2), mine=errs.mine.round(0)).to_string(index=False))
    print(f"  average gap to NSE's figures {errs.error.abs().mean():.2%}, worst {errs.error.abs().max():.2%}")

    full, ff = free_float("2026-08-01", "2027-01-31")
    members = sorted(pd.read_csv(D / "lists" / "ind_nifty50list.csv").Symbol)
    next50 = [s for s, (_, i) in index_caps("nov26").items() if i == "niftynext50"]
    fo = {l.split(",")[1].strip() for l in open(D / "lists" / "fo_mktlots.csv") if l.count(",") > 3} | FO_FROM_27_JAN
    swaps, leaving, joining, outside = review(full, ff, members, next50, fo, "2027-01-31")
    avg, rank = ff.mean(axis=1), full.mean(axis=1).rank(ascending=False)
    print(f"\nFORECAST from {full.shape[1]} days to {full.columns[-1]}:", swaps)
    print("  Nifty 100 out", {s: int(rank[s]) for s in leaving}, "in", {s: int(rank[s]) for s in joining})
    print("  other Nifty 50 members past rank 105:", {s: int(rank[s]) for s in members if rank[s] > 105 and s not in leaving})
    low = avg[[m for m in members if m not in leaving]].sort_values().head(4)
    high = pd.Series(outside).sort_values(ascending=False)
    print("  biggest outsiders:", high.head(8).round(0).to_dict()); print("  smallest members:", avg[members].sort_values().head(8).round(0).to_dict())
    forced = [m for m in members if m in leaving]
    for x, y in zip(high.index[len(forced):], low.index): print(f"    {x} vs {y}: {high[x] / low[y]:.2f}x")
    left = pd.bdate_range(pd.Timestamp(full.columns[-1]) + pd.Timedelta(days=1), "2027-01-31")
    days_left = len(left.difference([pd.Timestamp("2027-01-26")]))  # Republic Day
    ins, outs, exact, joined = simulate(full, ff, members, next50, fo, "2027-01-31", days_left)
    print("days left", days_left, "\n in:", ins, "\n out:", outs, "\n exact:", dict(list(exact.items())[:6]), "\n joins Nifty 100:", joined)
    pe = price_effect(); print("\nPRICE vs NIFTY 50 (%)"); print(pe.assign(**{c: (pe[c] * 100).round(1) for c in pe.columns[3:]}).to_string(index=False))
    print((pe.groupby("side")[list(pe.columns[3:])].agg(["mean", "median"]) * 100).round(1).to_string())
    (D / "result.json").write_text(json.dumps({"data_to": full.columns[-1], "swaps": swaps, "members": avg[members].round(0).to_dict(), "outsiders": high.round(0).to_dict(),
        "rank": {s: int(rank[s]) for s in members + next50 + joining}, "nifty100_out": leaving, "nifty100_in": joining, "in": ins, "out": outs, "exact": exact}, indent=1))
    ff.round(1).to_csv(D / "free_float_daily.csv")
