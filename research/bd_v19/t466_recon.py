"""docs/prereg/research_t466.md: tester (v19e_base) vs live BD2/5/6 (magic 5555) daily % P&L and crash days, 15.4-16.12.2026.
Usage: py -3.12 research/bd_v19/t466_recon.py"""
import glob, html, re
import numpy as np, pandas as pd

LO, HI, THR = pd.Timestamp("2026-04-15"), pd.Timestamp("2026-12-17"), -5.0


def live(n):
    p = sorted(glob.glob(f"data/raw/black_dragon_{n}/20261222T14*Z/deals.csv"))[-1]
    D = pd.read_csv(p).sort_values("time_msc")
    D["d"] = pd.to_datetime(D.time, unit="s").dt.normalize()
    D["pnl"] = D.profit + D.swap + D.commission + D.fee
    opener = D[(D.entry == 0) & (D.type.isin([0, 1]))].groupby("position_id").magic.first()
    D["pmagic"] = D.position_id.map(opener).fillna(D.magic)
    bal = D.pnl.cumsum()                                   # all deals incl. deposits (type 2) -> account balance
    D["bal_before"] = bal - D.pnl
    sod = D.groupby("d").bal_before.first()                # balance at the start of each day with deals
    trade = D[D.type.isin([0, 1]) & (D.pmagic == 5555)].groupby("d").pnl.sum()
    pct = (100 * trade / sod.reindex(trade.index)).loc[LO:HI - pd.Timedelta("1D")]
    return pct


def tester():
    t = open("C:/MT5_JEV_TEST/v19e_base.htm", encoding="utf-16", errors="ignore").read(); out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
            out.append((pd.Timestamp(c[0][:10].replace(".", "-")), float(c[11].replace(" ", "").replace(",", ""))))
    b = pd.DataFrame(out, columns=["d", "b"]).groupby("d").b.last()
    prev = b.shift(1).fillna(120000)
    return (100 * (b - prev) / prev).loc[LO:HI - pd.Timedelta("1D")]


L = pd.DataFrame({f"BD{n}": live(n) for n in (2, 5, 6)}).fillna(0)
T = tester()
crash_live = sorted(L.index[(L <= THR).any(axis=1)])
crash_tst = sorted(T.index[T <= THR])
near = lambda d, S: any(x in S for x in (d, d + pd.Timedelta("1D")))
hit = [d for d in crash_live if near(d, set(crash_tst))]
tp = [d for d in crash_tst if near(d, set(crash_live)) or near(d - pd.Timedelta("1D"), set(crash_live))]
idx = L.index.union(T.index)
corr = np.corrcoef(L.reindex(idx).fillna(0).mean(axis=1), T.reindex(idx).fillna(0))[0, 1]
print(f"live crash dates ({len(crash_live)}): " + ", ".join(f"{d:%d.%m} [{' '.join(f'{L.loc[d, c]:+.0f}' for c in L.columns)} | T {T.get(d, 0):+.1f}]" for d in crash_live))
print(f"tester crash dates ({len(crash_tst)}): " + ", ".join(f"{d:%d.%m} {T[d]:+.1f}" for d in crash_tst))
print(f"recall {len(hit)}/{len(crash_live)} = {len(hit) / max(1, len(crash_live)):.0%}   tester crash days that are live crashes {len(tp)}/{len(crash_tst)}   daily corr {corr:.2f}")
print("sum % 15.4-16.12: live " + " ".join(f"{c} {L[c].sum():+.0f}" for c in L.columns) + f" | tester {T.sum():+.0f}")
