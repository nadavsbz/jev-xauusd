"""t440 stage 2 (docs/prereg/research_t440.md + docs/research/t436c_gpt_8k_tone_spec_20261130.md): aggregate LM-2017 tone of
Nasdaq-100 8-K Items 2.02/7.01/8.01 (+ referenced EX-99.x) accepted (prev 16:00, 09:20] ET -> QQQ 09:35->15:55 long/short.
Gate A on 2018-2020 only. Usage: py -3.12 research/stable/t440.py"""
import os, re, json, html
import numpy as np, pandas as pd

RAW = "data/raw/t440"; DOC = f"{RAW}/docs"
POS = set(open(f"{RAW}/lm2017_pos.txt").read().split("\n")); NEG = set(open(f"{RAW}/lm2017_neg.txt").read().split("\n"))
KEEP = ("2.02", "7.01", "8.01")
CHANGES = [("2018-07-23", ["PEP"], ["DISH"]), ("2018-11-05", ["NXPI"], ["CA"]), ("2018-11-19", ["XEL"], ["XRAY"]),
           ("2019-11-21", ["EXC"], ["CELG"]), ("2020-04-20", ["DXCM"], ["AAL"]), ("2020-04-30", ["ZM"], ["WLTW"]),
           ("2020-06-22", ["DOCU"], ["UAL"]), ("2020-07-20", ["MRNA"], ["CSGP"]), ("2020-08-24", ["PDD"], ["NTAP"]),
           ("2020-10-19", ["KDP"], ["WDC"])]                                                  # FOX/FOXA 2019-03-19: same tickers, see FOX21
SNAPS = {pd.Timestamp(k): set(v) for k, v in json.load(open(f"{RAW}/ndx_snaps.json")).items()}


def members(d):
    base = max([k for k in SNAPS if k <= d] or [min(SNAPS)]); m = set(SNAPS[base])          # before 18.12.2017: first snapshot
    for dt, i, o in CHANGES:
        dt = pd.Timestamp(dt)
        if base < dt <= d: m |= set(i); m -= set(o)
    return m


def clean(s):
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s); s = re.sub(r"(?is)<table.*?</table>", " ", s)
    s = re.sub(r"(?is)<ix:header>.*?</ix:header>", " ", s); s = re.sub(r"(?s)<[^>]+>", " ", s)
    return html.unescape(s).replace("\xa0", " ").upper()


def tone_counts(text):
    w = re.findall(r"[A-Z]{2,}", text); return sum(x in POS for x in w), sum(x in NEG for x in w)


def parse(path, items):
    raw = open(path, encoding="latin-1").read()
    m = re.search(r"<ACCEPTANCE-DATETIME>(\d{14})", raw); acc = pd.Timestamp(m.group(1), tz="America/New_York") if m else None
    docs = re.findall(r"(?is)<DOCUMENT>\s*<TYPE>([^\n<]+).*?<TEXT>(.*?)</TEXT>", raw)
    prim = [clean(t) for ty, t in docs if ty.strip().upper() == "8-K"]
    if not prim: return acc, None, "PARSE-FAIL", []
    p = prim[0]; heads = list(re.finditer(r"ITEM\s*(\d\.\d\d)", p))
    want = [x for x in items.split(",") if x in KEEP]; segs, found = [], set()
    for k, h in enumerate(heads):
        if h.group(1) in want:
            end = heads[k + 1].start() if k + 1 < len(heads) else len(p); seg = p[h.end():end]
            if len(seg.strip()) > 20: segs.append(seg); found.add(h.group(1))
    if not found or set(want) - found: return acc, None, "PARSE-FAIL", want
    body = " ".join(segs); refs = set(re.findall(r"(?:EXHIBIT|EX\.?)\s*(99\.\d+)", body))
    for ty, t in docs:
        n = re.match(r"EX-(99\.\d+)", ty.strip().upper())
        if n and n.group(1) in refs:
            e = clean(t)
            if e.strip() and e.strip() not in body: body += " " + e
    P, N = tone_counts(body)
    if P + N < 5: return acc, None, "INSUFFICIENT-TEXT", want
    return acc, (P - N) / (P + N), "OK", want


if __name__ == "__main__":
    F = json.load(open(f"{RAW}/filings.json")); fox21 = f"{RAW}/filings_fox21.json"
    if os.path.exists(fox21): F += json.load(open(fox21))
    rec = []
    for r in F:
        f = f"{DOC}/{r['acc']}.txt"
        if not os.path.exists(f): rec.append(dict(r, status="NO-DOC", accet=None, tone=None)); continue
        acc, tone, st, want = parse(f, r["items"]); rec.append(dict(r, status=st, accet=acc, tone=tone, has202="2.02" in want))
    R = pd.DataFrame(rec)
    R["accet"] = pd.to_datetime(R.accet, utc=True).dt.tz_convert("America/New_York")
    R["member"] = [bool(a is not None and not pd.isna(a) and (t in members(a.tz_localize(None).normalize()) or (t in ("FOXA", "FOX", "FOX21"))))
                   for a, t in zip(R.accet, R.tk)]
    U = R[R.member & (R.accet >= "2017-12-01") & (R.accet < "2021-01-01")]
    q = pd.read_csv("data/raw/t430/QQQ_5m.csv.gz", parse_dates=["t"]); q["et"] = q.t.dt.tz_convert("America/New_York")
    q["day"] = q.et.dt.date; q["hm"] = q.et.dt.strftime("%H:%M"); rth = q[(q.hm >= "09:30") & (q.hm < "16:00")]
    nbar = rth.groupby("day").size(); sess = sorted(nbar.index); full = set(nbar[nbar >= 75].index)
    op = rth.set_index(["day", "hm"]).o
    T = []
    for i in range(1, len(sess)):
        d, p = sess[i], sess[i - 1]
        if d < pd.Timestamp("2018-01-01").date() or d >= pd.Timestamp("2021-01-01").date() or d not in full: continue
        lo = pd.Timestamp(f"{p} 16:00", tz="America/New_York"); hi = pd.Timestamp(f"{d} 09:20", tz="America/New_York")
        W = U[(U.accet >= lo) & (U.accet <= hi) & (U.status == "OK")]
        if W.empty: continue
        agg = W.groupby("cik").tone.mean().mean()
        if agg == 0 or any((d, h) not in op.index for h in ("09:35", "09:50", "15:55")): continue
        s = 1 if agg > 0 else -1
        T.append(dict(day=pd.Timestamp(d), side=s, tone=agg, g=s * (op[(d, "15:55")] / op[(d, "09:35")] - 1) * 1e4,
                      g950=s * (op[(d, "15:55")] / op[(d, "09:50")] - 1) * 1e4, ciks=",".join(map(str, sorted(W.cik.unique()))),
                      has202=bool(W.has202.any())))
    T = pd.DataFrame(T); T["year"] = T.day.dt.year; T["net"] = T.g - 4; T["str"] = T.g - 8
    T.to_csv(f"{RAW}/t440_trades.csv", index=False)
    # A: data coverage
    inU = R[R.member & (R.accet >= "2018-01-01") & (R.accet < "2021-01-01")]
    a1 = (inU.status.isin(["OK", "INSUFFICIENT-TEXT"])).mean(); a2 = R[R.status != "NO-DOC"].accet.notna().mean() * (R.status != "NO-DOC").mean()
    mapped = json.load(open(f"{RAW}/ticker_cik.json")); foreign = {"ASML", "BIDU", "CTRP", "TCOM", "JD", "NTES", "SHPG", "VOD", "PDD", "MELI", "CHKP", "LILA", "LILAK"}
    allm = set().union(*[members(pd.Timestamp(x)) for x in pd.date_range("2018-01-01", "2020-12-31", freq="MS")]) - foreign
    a3 = np.mean([t in mapped for t in allm])
    days = [d for d in sess if pd.Timestamp("2018-01-01").date() <= d < pd.Timestamp("2021-01-01").date() and d in full]
    a5 = np.mean([all((d, h) in op.index for h in ("09:35", "15:55")) for d in days])
    yr = T.groupby("year").net.sum() / 100; ann = yr.mean(); eq = (1 + T.net / 1e4).cumprod(); mdd = (1 - eq / eq.cummax()).max() * 100
    t = T.net.mean() / (T.net.std(ddof=1) / np.sqrt(len(T))); tot = T.g.sum(); top10 = T.g.nlargest(10).sum()
    cg = {}
    for _, r in T.iterrows():
        for c in r.ciks.split(","): cg[c] = cg.get(c, 0) + r.g
    topc = max(cg.values()) if cg else 0; g202 = T[T.has202].g.sum(); sn = T.groupby("side").net.sum(); sh = T.side.value_counts(normalize=True)
    gate = {"A1_parse>=95%": bool(a1 >= 0.95), "A2_accept>=95%": bool(a2 >= 0.95), "A3_cik>=95%": bool(a3 >= 0.95), "A5_qqq>=98%": bool(a5 >= 0.98),
            "B1_50/yr": bool(T.groupby("year").size().min() >= 50 and T.year.nunique() == 3), "B2_n>=180": bool(len(T) >= 180),
            "B3_sides>=25%": bool(len(sh) == 2 and sh.min() >= 0.25), "C1_gross>=8bp": bool(T.g.mean() >= 8), "C2_net>0": bool(T.net.mean() > 0),
            "C3_t>=2": bool(t >= 2), "C4_years>=2/3": bool((yr > 0).sum() >= 2), "C5_no_year<-5%": bool(yr.min() > -5), "C6_ann>=8%": bool(ann >= 8),
            "C7_mdd<=15%": bool(mdd <= 15), "D_both_sides": bool(len(sn) == 2 and (sn > 0).all()), "E1_top10<=40%": bool(tot > 0 and top10 / tot <= 0.4),
            "E2_topco<=25%": bool(tot > 0 and topc / tot <= 0.25), "E3_202<=70%": bool(tot > 0 and g202 / tot <= 0.7), "F_stress>0": bool(T.str.sum() > 0),
            "G_decay>=50%": bool(T.g.mean() > 0 and T.g950.mean() >= 0.5 * T.g.mean())}
    out = dict(filings_total=len(R), status=R.status.value_counts().to_dict(), cov=dict(a1=round(a1, 4), a2=round(a2, 4), a3=round(a3, 4), a5=round(a5, 4)),
               n=len(T), n_by_year={int(k): int(v) for k, v in T.groupby("year").size().items()}, side_share={int(k): round(v, 3) for k, v in sh.items()},
               gross_mean_bp=round(T.g.mean(), 2), net_mean_bp=round(T.net.mean(), 2), t=round(t, 2), net_by_year_pct={int(k): round(v, 1) for k, v in yr.items()},
               ann_net_pct=round(ann, 1), mdd_pct=round(mdd, 1), side_net_bp={int(k): round(v, 0) for k, v in sn.items()},
               top10_share=round(top10 / tot, 3) if tot > 0 else None, topco_share=round(topc / tot, 3) if tot > 0 else None,
               i202_share=round(g202 / tot, 3) if tot > 0 else None, gross_mean_0950_bp=round(T.g950.mean(), 2), H_corr="UNKNOWN",
               gate=gate, PASS_A=all(gate.values()))
    json.dump(out, open("docs/evidence/t440.json", "w"), indent=1); print(json.dumps(out, indent=1))
