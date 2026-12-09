"""Desk-side replay: what a lender earns and loses on fixed-date ZEC pawns, on hourly ZEC.

Run:  python3 -I scripts/replay/desk_replay.py [prices.json.gz]
Default input: zec_1h_2026-11-11.json.gz next to this file, made by fetch_prices.py.
Standard library only. Prints the grid; the line marked * is the one the grant thread quotes.

For every start hour t0 with a full window ahead, at loan to value L and term D days:
  The desk lends P = L x S0 and is owed K = P x (1 + rate x D / 30).
  The borrower repays when the close at t0 + D is at least K, and the desk earns K - P.
  Otherwise the borrower forfeits and the desk keeps the ZEC, worth S at t0 + D.
  The desk loses principal when S is below P, that is, when ZEC fell by more than 1 - L.
The rate is the mainnet ZEC desk rate from packages/config/rates.ts: fair 250 bps a month plus
the 25 bps desk margin. Kept ZEC is valued at the close, with no quote slippage.
Windows overlap (one start per hour), so a share is an average over every start date.
"""
import gzip
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "zec_1h_2026-11-11.json.gz")
TERMS_DAYS = (30, 60, 90)
LTVS = (0.40, 0.50)
DESK_MONTHLY_RATE = 0.0275
QUOTED = (90, 0.50)


def load(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        return json.load(f)["rows"]


def replay(close, days, ltv):
    hours = days * 24
    windows = forfeited = lost = 0
    returns, recoveries = [], []
    for i in range(len(close) - hours):
        s0, s_t = close[i], close[i + hours]
        principal = ltv * s0
        owed = principal * (1 + DESK_MONTHLY_RATE * days / 30)
        windows += 1
        if s_t >= owed:
            returns.append(owed / principal - 1)
            continue
        forfeited += 1
        recoveries.append(s_t / principal)
        returns.append(s_t / principal - 1)
        lost += s_t < principal
    return {
        "windows": windows,
        "forfeit": 100 * forfeited / windows,
        "lost": 100 * lost / windows,
        "median_recovery": statistics.median(recoveries) if recoveries else None,
        "worst_recovery": min(recoveries) if recoveries else None,
        "mean_return": 100 * statistics.fmean(returns),
    }


def main(path):
    close = [row[4] for row in load(path)]
    print(f"desk rate {DESK_MONTHLY_RATE:.2%} a month; kept ZEC valued at the close on the due date\n")
    print("  term  LTV   windows   forfeited   principal lost   median kept/lent   worst kept/lent   mean return")
    for days in TERMS_DAYS:
        for ltv in LTVS:
            r = replay(close, days, ltv)
            mark = "*" if (days, ltv) == QUOTED else " "
            print(
                f"{mark} {days:3d}d  {ltv:.0%}  {r['windows']:8d}   {r['forfeit']:8.1f}%   {r['lost']:13.1f}%"
                f"   {r['median_recovery']:15.2f}x   {r['worst_recovery']:14.2f}x   {r['mean_return']:10.2f}%"
            )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
