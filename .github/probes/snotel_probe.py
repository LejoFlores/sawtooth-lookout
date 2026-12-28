"""Reachability probe: can a GitHub Actions runner read SNOTEL data from NRCS AWDB?

Test only. It is not part of the daily job and writes no product. It reports
HTTP status, timing and record counts, not station values.
"""
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1"
UA = "sawtooth-lookout-probe (+https://github.com/LejoFlores/sawtooth-lookout)"
BATCH = 20
results = []


def get(label, path, **params):
    url = f"{BASE}/{path}?{urllib.parse.urlencode(params, safe='*:,')}"
    t0 = time.time()
    status, body, err = None, b"", ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            status, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, err = e.code, (e.read()[:200].decode("utf-8", "replace"))
    except Exception as e:  # DNS, TLS, timeout, reset
        err = f"{type(e).__name__}: {e}"
    secs = time.time() - t0
    data = None
    if status == 200:
        try:
            data = json.loads(body)
        except ValueError:
            err = "not JSON: " + body[:120].decode("utf-8", "replace")
    ok = data is not None
    results.append(dict(label=label, ok=ok, status=status, secs=round(secs, 2), bytes=len(body), err=err))
    print(f"{'ok ' if ok else 'FAIL'} {label}: status={status} {secs:.2f}s {len(body)} bytes {err}", flush=True)
    return data


def count_values(data):
    n_sta = n_val = 0
    for sta in data or []:
        vals = [v for el in sta.get("data", []) for v in el.get("values", []) if v.get("value") is not None]
        n_sta += bool(vals)
        n_val += len(vals)
    return n_sta, n_val


def notice(msg, level="notice"):
    print(f"::{level} title=SNOTEL probe::{msg}", flush=True)


today = dt.date.today()

# 1. Station lists: Idaho, then the whole SNOTEL network (the Lookout's basins cross state lines).
idaho = get("stations Idaho", "stations", stationTriplets="*:ID:SNTL", activeOnly="true") or []
west = get("stations all SNOTEL", "stations", stationTriplets="*:*:SNTL", activeOnly="true") or []
with_huc = sum(1 for s in idaho if s.get("huc"))
triplets = sorted({s["stationTriplet"] for s in idaho})
notice(f"Station list: {len(idaho)} active Idaho SNOTEL records ({with_huc} with a hydrologic unit), "
       f"{len(west)} across the network.")

# 2. What a daily snow step would ask for: last 30 days of SWE, 20 sites per request.
begin, end = (today - dt.timedelta(days=30)).isoformat(), today.isoformat()
tot_sta = tot_val = 0
latest = ""
for i in range(0, len(triplets), BATCH):
    d = get(f"daily SWE batch {i // BATCH + 1}", "data", stationTriplets=",".join(triplets[i:i + BATCH]),
            elements="WTEQ", duration="DAILY", beginDate=begin, endDate=end)
    a, b = count_values(d)
    tot_sta, tot_val = tot_sta + a, tot_val + b
    for sta in d or []:
        for el in sta.get("data", []):
            for v in el.get("values", []):
                if v.get("value") is not None:
                    latest = max(latest, v.get("date", ""))
    time.sleep(1)
notice(f"Last 30 days of daily SWE: {tot_sta} of {len(triplets)} Idaho sites answered with {tot_val} values; "
       f"newest value dated {latest[:10] or 'none'} (run date {today}).")

# 3. One batch of full history (the one-off pull a climatology would need).
d = get("history batch (20 sites, WY1980 on)", "data", stationTriplets=",".join(triplets[:BATCH]),
        elements="WTEQ", duration="DAILY", beginDate="1979-10-01", endDate=end)
a, b = count_values(d)
h = results[-1]
notice(f"History pull, 20 sites since 1 Oct 1979: {a} sites, {b} values, {h['secs']} s, {h['bytes'] / 1e6:.1f} MB.")

# 4. Repeat the small request to look for throttling.
for k in range(10):
    get(f"repeat {k + 1}", "data", stationTriplets=",".join(triplets[:BATCH]), elements="WTEQ",
        duration="DAILY", beginDate=begin, endDate=end)
rep = [r for r in results if r["label"].startswith("repeat")]
notice(f"Ten back-to-back repeats: {sum(r['ok'] for r in rep)} of 10 answered, "
       f"slowest {max(r['secs'] for r in rep)} s.")

bad = [r for r in results if not r["ok"]]
times = sorted(r["secs"] for r in results)
notice(f"Overall: {len(results) - len(bad)} of {len(results)} requests answered; "
       f"median {times[len(times) // 2]} s, slowest {times[-1]} s."
       + ("" if not bad else " Failures: " + "; ".join(f"{r['label']} status={r['status']} {r['err'][:80]}" for r in bad[:4])),
       "notice" if not bad else "error")
sys.exit(1 if bad or not triplets or not tot_val else 0)
