"""t440 stage 1 (docs/prereg/research_t440.md): list 8-K filings (2017-12-01..2020-12-31) of Nasdaq-100 member CIKs and
download the complete submission .txt for those with Item 2.02/7.01/8.01. Generic UA, <=8 req/s. Resumable.
Usage: py -3.12 research/stable/t440_fetch.py"""
import os, json, time, urllib.request
RAW = "data/raw/t440"; DOC = f"{RAW}/docs"; os.makedirs(DOC, exist_ok=True)
H = {"User-Agent": "research-client admin@example.com"}
LO, HI = "2017-12-01", "2021-01-01"


def get(url, tries=6, js=True):
    for k in range(tries):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=120).read(); time.sleep(0.13)
            return json.loads(b) if js else b
        except Exception:
            time.sleep(3 * (k + 1))
    raise RuntimeError("fetch failed: " + url)


def ciks():
    snaps = json.load(open(f"{RAW}/ndx_snaps.json")); now = json.load(open(f"{RAW}/sec_tickers_now.json")); man = json.load(open(f"{RAW}/cik_manual.json"))
    man["LVNTA"] = 1355096
    extra = ["PEP", "NXPI", "XEL", "EXC", "DXCM", "ZM", "DOCU", "MRNA", "PDD", "KDP", "FOXA", "FOX"]
    out = {}
    for t in sorted(set(sum(snaps.values(), [])) | set(extra)):
        c = man.get(t, now.get(t))
        if c: out[t] = int(c)
    return out


if __name__ == "__main__":
    M = ciks(); json.dump(M, open(f"{RAW}/ticker_cik.json", "w")); rows = []
    for t, c in sorted(M.items()):
        f = f"{RAW}/sub_{c}.json"
        if not os.path.exists(f):
            d = get(f"https://data.sec.gov/submissions/CIK{c:010d}.json"); blocks = [d["filings"]["recent"]]
            blocks += [get("https://data.sec.gov/submissions/" + x["name"]) for x in d["filings"].get("files", [])]
            keep = []
            for b in blocks:
                for i, form in enumerate(b["form"]):
                    if form == "8-K" and LO <= b["filingDate"][i] < HI:
                        keep.append(dict(acc=b["accessionNumber"][i], items=b["items"][i], accept=b["acceptanceDateTime"][i], fdate=b["filingDate"][i]))
            json.dump(keep, open(f, "w"))
        for r in json.load(open(f)):
            r.update(tk=t, cik=c)
            if any(x in r["items"].split(",") for x in ("2.02", "7.01", "8.01")): rows.append(r)
    seen = set(); rows = [r for r in rows if not (r["acc"] in seen or seen.add(r["acc"]))]
    json.dump(rows, open(f"{RAW}/filings.json", "w")); print("filings with 2.02/7.01/8.01:", len(rows), flush=True)
    for k, r in enumerate(rows):
        f = f"{DOC}/{r['acc']}.txt"
        if os.path.exists(f): continue
        a = r["acc"].replace("-", "")
        try: open(f, "wb").write(get(f"https://www.sec.gov/Archives/edgar/data/{r['cik']}/{a}/{r['acc']}.txt", js=False))
        except Exception as e: print("FAIL", r["acc"], e, flush=True)
        if k % 200 == 0: print(k, len(rows), flush=True)
    print("done", flush=True)
