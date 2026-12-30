# Guessing the next Nifty 50 change

By Leonardo Turetta

Index funds must buy what joins the Nifty 50 and sell what leaves. The rules and the data are public, so the change can be worked out before NSE announces it. The guess is in [FORECAST.md](FORECAST.md).

![Outsiders against the 1.5 times test](chart.png)

## How it works

1. **Free-float value.** NSE's daily market cap for each stock, times the share of it that trades freely (from NSE's monthly index files), averaged over six months.
2. **Nifty 100 check.** Members ranked past 110 by full market cap can leave and outsiders at 90 or better can join, at most five. A Nifty 50 stock that leaves the Nifty 100 leaves the Nifty 50 too.
3. **The 1.5 times test.** The biggest outsider with futures and options is paired with the smallest member, then the next pair, until one falls short of 1.5 times.

Source: NSE Indices, *Methodology Document for Equity Indices*, November 2026.

## Does it work on the past?

| Review | Real change | This method |
|---|---|---|
| Mar 2025 | Zomato, Jio Financial in; BPCL, Britannia out | same |
| Sep 2025 | IndiGo, Max Healthcare in; Hero MotoCorp, IndusInd out | same |
| Mar 2026 | none | same |
| Sep 2026 | BSE in; Wipro out | same |

NSE printed 22 averages in those notices. Mine are within 0.7% on 21 of them. IndiGo in 2025 was 10% too low.

**Read that score with care.** My first version got three of the four wrong. I then added the Nifty 100 step and fixed distorted free-float values, using these same four reviews. Two free-float shares (BSE, Max Healthcare) came from files published just after the review. March 2027 is the first fair test.

## Do the prices move?

Average return against the Nifty 50, for the 8 stocks added and 8 removed from 2024 to 2026:

| | Announcement to change | 20 trading days after |
|---|---|---|
| Added | -4.9% | +3.5% |
| Removed | +0.3% | +8.6% |

The textbook story is that added stocks rise before the change. These did not. Sixteen stocks is far too few to prove anything.

## What could break the guess

- **Free float changes.** A big shareholder selling can move the average, as with IndiGo. HAL has the least room.
- **January prices.** Replaying random past days for January gives the same three swaps 99% of the time. That covers price moves only, so it overstates the real certainty.
- **Estimated free float** for stocks outside the Nifty 100, from factsheet weights. The largest, Laurus Labs, is about 10% behind HAL.
- **NSE's committee** can make fewer changes, or act early on a merger or spin-off.

## Run it

```bash
pip install -r requirements.txt
python fetch.py      # NSE and Yahoo data, a few minutes the first time
python forecast.py
python -m pytest     # optional, needs pytest
```

The raw NSE and Yahoo files are not in this repo; `fetch.py` downloads them. The exact output behind the guess is saved in [data/output.txt](data/output.txt).
