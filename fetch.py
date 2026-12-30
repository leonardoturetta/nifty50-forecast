"""Download everything forecast.py needs from NSE and Yahoo. Safe to rerun: past files are kept, current lists refreshed.

    python fetch.py               # up to yesterday
"""
import concurrent.futures as cf, csv, datetime as dt, io, pathlib, time, urllib.error, urllib.request, zipfile

D = pathlib.Path(__file__).parent / "data"
ARCH, NI = "https://nsearchives.nseindia.com", "https://niftyindices.com"
WEEKEND_SESSIONS = {dt.date(2025, 2, 1), dt.date(2026, 2, 1), dt.date(2026, 11, 8)}  # Budget days and Diwali, if NSE traded
PRICES = "SHRIRAMFIN UPL TRENT BEL LTM DIVISLAB ETERNAL JIOFIN BPCL BRITANNIA INDIGO MAXHEALTH HEROMOTOCO INDUSINDBK BSE WIPRO".split()


def get(url):
    for wait in (1, 3, None):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None  # holiday, or not published yet
            if wait is None: raise
        except OSError:
            if wait is None: raise
        time.sleep(wait)


def daily(day):
    f = D / "daily" / f"{day}.csv"
    if f.exists(): return
    raw = get(f"{ARCH}/archives/equities/bhavcopy/pr/PR{day:%d%m%y}.zip")
    if not raw: return
    z = zipfile.ZipFile(io.BytesIO(raw))
    name = next((n for n in z.namelist() if n.lower().startswith("mcap")), None)
    if not name: return
    rows = list(csv.reader(io.TextIOWrapper(z.open(name), errors="replace")))[1:]
    with open(f, "w", newline="") as h:
        w = csv.writer(h); w.writerow(["symbol", "shares", "close", "mcap"])
        w.writerows([r[1].strip(), r[7].strip(), r[8].strip(), r[9].strip()] for r in rows if len(r) >= 10 and r[2].strip() == "EQ")


def monthly(first):
    tag = first.strftime("%b%y").lower(); out = D / "monthly" / f"x_{tag}"
    if out.exists(): return
    raw = get(f"{NI}/Market_Capitalisation_Weightage_Beta_for_NIFTY_50_And_NIFTY_Next_50/mcwb_{tag}.zip")
    if not raw or raw[:2] != b"PK": return
    out.mkdir(parents=True)
    z = zipfile.ZipFile(io.BytesIO(raw))
    for n in ("nifty50_mcwb.csv", "niftynext50_mcwb.csv"): (out / n).write_bytes(z.read(n))


def fo_list(tag):
    f = D / "fo" / f"{tag}.txt"
    if f.exists(): return
    z = zipfile.ZipFile(io.BytesIO(get(f"{ARCH}/content/fo/BhavCopy_NSE_FO_0_0_0_{tag}_F_0000.csv.zip")))
    rows = csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))
    f.write_text("\n".join(sorted({r["TckrSymb"] for r in rows})))


def price(s):
    end = int(time.time()) // 86400 * 86400
    t = "%5ENSEI" if s == "NSEI" else s + ".NS"
    (D / "prices" / f"{s}.json").write_bytes(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1704067200&period2={end}&interval=1d"))


if __name__ == "__main__":
    for d in ("daily", "monthly", "fo", "prices", "lists"): (D / d).mkdir(parents=True, exist_ok=True)
    start, end = dt.date(2024, 8, 1), dt.date.today() - dt.timedelta(1)
    days = [start + dt.timedelta(i) for i in range((end - start).days + 1)]
    with cf.ThreadPoolExecutor(6) as p:  # six at a time keeps this polite to NSE
        jobs = [p.submit(daily, d) for d in days if d.weekday() < 5 or d in WEEKEND_SESSIONS]
        jobs += [p.submit(monthly, d) for d in days if d.day == 1]
        jobs += [p.submit(fo_list, t) for t in ("20250220", "20250821", "20260220", "20260807")]
        jobs += [p.submit(price, s) for s in PRICES + ["NSEI"]]
        for j in jobs: j.result()
    (D / "lists" / "ind_nifty50list.csv").write_bytes(get(f"{NI}/IndexConstituent/ind_nifty50list.csv"))
    (D / "lists" / "fo_mktlots.csv").write_bytes(get(f"{ARCH}/content/fo/fo_mktlots.csv"))
    print(len(list((D / "daily").glob("*.csv"))), "trading days,", len(list((D / "monthly").iterdir())), "monthly files")
