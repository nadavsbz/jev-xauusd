"""LV1 forward paper shadow: VIXY long only when VIX/VIX3M >= 1.0 (docs/prereg/lv1_vixy_shadow.md).

Paper only. No broker, no account, no orders. Reads Yahoo's public chart API.
Appends ONLY new completed trading days (>= START) to data/derived/lv1/lv1_ledger.csv and never
rewrites an existing row; if Yahoo revised a close already logged, it prints a warning and keeps the original.
Trading-day axis = union of the dates of ^VIX, ^VIX3M and VIXY, so a day with a missing value is still a row.
Position for day d (close d-1 -> close d) = S of the trading day two rows earlier (signal at close t, executed at close t+1).
Daily return uses two VIXY prices from the SAME fetch (same adjustment basis); logged prices are a record only.
Cumulative P&L and drawdown are on a fixed notional of 1 (sum of daily returns, no reinvestment).
Usage: py -3.12 research/stable/lv1_shadow.py
"""
import csv, hashlib, json, os, sys, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

START = "2026-12-31"            # first signal close counted (prereg)
COST = 0.0005                   # 5 bp per side, per unit of position change
OUT = "data/derived/lv1/lv1_ledger.csv"
COLS = ["date", "vix", "vix3m", "ratio", "S", "vixy_adj", "vixy_close", "pos", "ret_gross", "cost", "ret_net", "fetched_utc"]
NY = ZoneInfo("America/New_York")
RAW = {}


def fetch(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=3mo&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})
    r = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]["close"]
    adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose", q)
    out = {}
    for t, c, a in zip(r["timestamp"], q, adj):
        d = datetime.fromtimestamp(t, NY).strftime("%Y-%m-%d")
        v = a if sym == "VIXY" else c
        if v is not None:
            out[d] = float(v)
        if sym == "VIXY" and c is not None:
            RAW[d] = float(c)  # unadjusted close, record only (reverse-split audit)
    return out


def completed_cutoff():
    """Last date whose US close is final: today counts only after 16:30 New York."""
    now = datetime.now(NY)
    today = now.strftime("%Y-%m-%d")
    return today if (now.hour, now.minute) >= (16, 30) else None, today


def main():
    vix, v3, vixy = fetch("%5EVIX"), fetch("%5EVIX3M"), fetch("VIXY")
    done_today, today = completed_cutoff()
    rows = []
    if os.path.exists(OUT):
        with open(OUT, newline="") as f:
            rows = list(csv.DictReader(f))
    # revision check on rows already logged
    for r in rows:
        for key, src in (("vix", vix), ("vix3m", v3), ("vixy_adj", vixy)):
            if r[key] and r["date"] in src and abs(src[r["date"]] - float(r[key])) > 1e-6 * max(1.0, abs(float(r[key]))):
                print(f"WARNING revision {r['date']} {key}: logged {r[key]} now {src[r['date']]:.6f} (kept original)")
    last = rows[-1]["date"] if rows else None
    axis = set(vix) | set(v3) | set(vixy)
    new_dates = sorted(d for d in axis if d >= START and (last is None or d > last) and (d < today or d == done_today))
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for d in new_dates:
        a, b = vix.get(d), v3.get(d)
        ratio = a / b if a is not None and b else None
        S = "" if ratio is None else int(ratio >= 1.0)
        # position = S two trading rows back; missing S keeps the previous position
        prev_pos = int(rows[-1]["pos"]) if rows else 0
        if len(rows) >= 2:
            s2 = rows[-2]["S"]
            pos = int(s2) if s2 != "" else prev_pos
        else:
            pos = 0
        if rows and rows[-1]["vixy_adj"] == "":
            pos = prev_pos  # no VIXY price at close d-1: no trade possible there, position held
        px = vixy.get(d)
        if px is None:
            print(f"NOTE {d}: VIXY missing, return deferred to the next priced day")
        # previous priced row, priced again from THIS fetch (same adjustment basis)
        prev_priced = next((r["date"] for r in reversed(rows) if r["vixy_adj"] != ""), None)
        if px is not None and prev_priced is not None:
            if prev_priced not in vixy:
                sys.exit(f"STOP {d}: previous priced day {prev_priced} not in this fetch; no return computed (run more often)")
            # rows after a missing price hold the same position, so one ratio covers the interval
            gross = pos * (px / vixy[prev_priced] - 1.0) + 0.0  # +0.0 avoids "-0.000000"
        else:
            gross = 0.0
        cost = COST * abs(pos - prev_pos)
        rows.append({"date": d, "vix": "" if a is None else f"{a:.4f}", "vix3m": "" if b is None else f"{b:.4f}",
                     "ratio": "" if ratio is None else f"{ratio:.5f}", "S": S, "vixy_adj": "" if px is None else f"{px:.6f}",
                     "vixy_close": f"{RAW[d]:.6f}" if d in RAW else "",
                     "pos": pos, "ret_gross": f"{gross:.6f}", "cost": f"{cost:.6f}", "ret_net": f"{gross - cost:.6f}",
                     "fetched_utc": stamp})
        if S == "":
            print(f"NOTE {d}: VIX or VIX3M missing, S blank (the row two days later keeps its position)")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if new_dates:
        exists = os.path.exists(OUT)
        with open(OUT, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if not exists:
                w.writeheader()
            for r in rows[-len(new_dates):]:
                w.writerow(r)
    # summary on fixed notional 1: cumulative = sum of daily net returns, drawdown in notional points
    cum, peak, mdd, days_on, sig_eps, prevS = 0.0, 0.0, 0.0, 0, 0, 0
    hold_eps, prevP, ep_pnl, worst_ep = 0, 0, 0.0, 0.0
    for r in rows:
        cum += float(r["ret_net"]); peak = max(peak, cum); mdd = min(mdd, cum - peak)
        s = int(r["S"]) if r["S"] != "" else prevS
        days_on += s; sig_eps += int(s == 1 and prevS == 0); prevS = s
        p = int(r["pos"])
        if p == 1 and prevP == 0:
            hold_eps += 1; ep_pnl = 0.0
        if p == 1 or prevP == 1:  # the exit day's cost belongs to the episode
            ep_pnl += float(r["ret_net"]); worst_ep = min(worst_ep, ep_pnl)
        prevP = p
    h = hashlib.sha256(open(OUT, "rb").read()).hexdigest()[:8] if os.path.exists(OUT) else "-"
    print(f"LV1 rows {len(rows)} (+{len(new_dates)} new) | last {rows[-1]['date'] if rows else '-'} | S=1 days {days_on}, "
          f"signal episodes {sig_eps}, holding episodes {hold_eps} (worst {worst_ep:+.2%}) | "
          f"net {cum:+.2%} of notional | maxDD {mdd:.2%} of notional | ledger sha256 {h}")


if __name__ == "__main__":
    sys.exit(main())
