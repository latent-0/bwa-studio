"""Traffic detail for the team and Jeff (Kim's list, 3 Dec 2026).

- daily(): clicks (Everflow) and calls (Ringba) per publisher per day for the last DAYS days, plus each publisher's first day with traffic.
  Ringba cannot group by day, so it is asked once per day.
- sources(): cost and revenue per click by traffic source for 30 days, with a flag where "clicks" look like impressions.
- qs_bid_log(): revenue per click per day on the QuinStreet click offers, the bid watch Jeff asked for (expected $3 to $4).
- click definitions: what a "click" means on each campaign (quote started, form completed, page exit, tracking-link hit), set by the team.
- lead economics: daily cost and sales for lead verticals (roofing, legal) against a spend cap, entered by the media buyer.
Cached in the meta table."""
import datetime as dt
import json
import time

import store

DAYS = 14
K_DAILY, K_DEFS, K_LEADS = "traffic_daily", "click_definitions", "lead_economics"
CLICK_MEANINGS = {"link": "Tracking-link hit (a visit)", "quote": "Quote started", "form": "Form completed", "exit": "Page exit to the buyer",
                  "impression": "Impression (not a real click)"}
SIGNED = ["Shift44", "Ecomfy Lead", "Vellko Media", "Ray Advertising"]


def _get(key, default):
    r = store.q("select value from meta where key=?", (key,))
    try:
        return json.loads(r[0]["value"]) if r else default
    except Exception:
        return default


def _set(key, obj):
    store.x("insert or replace into meta(key,value) values(?,?)", (key, json.dumps(obj)))


def _ef_daily(start, end):
    import integrations as I
    body = {"from": start.isoformat(), "to": end.isoformat(), "timezone_id": 90, "currency_id": "USD",
            "columns": [{"column": "affiliate"}, {"column": "offer"}, {"column": "date"}], "query": {"filters": []}}
    code, js = I._http("POST", I.EF + "/reporting/entity/table", I._ef(), body)
    out = []
    for t in (js.get("table", []) if code == 200 and isinstance(js, dict) else []):
        cols = {c.get("column_type"): c for c in t.get("columns", [])}
        if "date" not in cols:
            continue
        day = (dt.datetime.fromtimestamp(int(cols["date"]["id"]), dt.timezone.utc) + dt.timedelta(hours=12)).date().isoformat()
        r = t.get("reporting", {})
        out.append({"publisher": (cols.get("affiliate") or {}).get("label", ""), "offer": (cols.get("offer") or {}).get("label", ""),
                    "offer_id": str((cols.get("offer") or {}).get("id", "")), "day": day, "clicks": int(r.get("total_click", 0) or 0),
                    "conv": int(r.get("cv", 0) or 0), "events": int(r.get("event", 0) or 0), "revenue": float(r.get("revenue", 0) or 0), "payout": float(r.get("payout", 0) or 0)})
    return out, ("" if code == 200 else f"Everflow report: HTTP {code}")


def _rb_day(day):
    import integrations as I
    base, h = I._rb()
    start = dt.datetime.combine(day, dt.time(0), dt.timezone.utc)
    end = min(start + dt.timedelta(days=1), dt.datetime.now(dt.timezone.utc))
    body = {"reportStart": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "reportEnd": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "groupByColumns": [{"column": "publisherName"}], "valueColumns": [{"column": "callCount"}, {"column": "convertedCalls"}],
            "maxResultsPerGroup": 1000}
    code, js = I._http("POST", base + "/insights", h, body)
    direct = {(r.get("publisherName") or "").strip(): (int(r.get("callCount", 0) or 0), int(r.get("convertedCalls", 0) or 0))
              for r in ((js.get("report") or {}).get("records", []) if isinstance(js, dict) else [])}
    # calls from click publishers carry the Everflow source (affiliate) ID as a tag: credit them to that publisher
    body["groupByColumns"] = [{"column": "tag:user:everflow_source_id"}]
    code, js = I._http("POST", base + "/insights", h, body)
    tagged = {}
    for r in ((js.get("report") or {}).get("records", []) if isinstance(js, dict) else []):
        sid = str(r.get("tag:user:everflow_source_id") or "")
        if sid.isdigit():
            tagged[sid] = (int(r.get("callCount", 0) or 0), int(r.get("convertedCalls", 0) or 0))
    return {"direct": direct, "tagged": tagged}


def daily(fresh=False):
    c = _get(K_DAILY, None)
    if c and not fresh and time.time() - c.get("t", 0) < 1800:
        return c
    today = dt.date.today()
    days = [today - dt.timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    ef, err = _ef_daily(today - dt.timedelta(days=89), today)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=7) as pool:
        rb = dict(zip([d.isoformat() for d in days], pool.map(_rb_day, days)))
    try:
        import links
        aff_ids = {str(v): k for k, v in links.affiliates().items()}
    except Exception:
        aff_ids = {}
    pubs = {}
    names = set(SIGNED) | {r["publisher"] for r in ef if r["day"] >= days[0].isoformat()}
    for name in names:
        p = pubs.setdefault(name, {"publisher": name, "days": {d.isoformat(): {"clicks": 0, "calls": 0, "conv": 0} for d in days},
                                   "first": "", "last": "", "clicks90": 0, "offers": set()})
        for r in ef:
            if r["publisher"] != name:
                continue
            if r["clicks"]:
                p["first"] = min(p["first"] or r["day"], r["day"])
                p["last"] = max(p["last"], r["day"])
            p["clicks90"] += r["clicks"]
            p["offers"].add(r["offer"])
            if r["day"] in p["days"]:
                p["days"][r["day"]]["clicks"] += r["clicks"]
                p["days"][r["day"]]["conv"] += r["conv"]
        my_ids = [i for i, n in aff_ids.items() if n == name]
        for d, calls in rb.items():
            p["days"][d]["calls"] += calls["direct"].get(name, (0, 0))[0] + sum(calls["tagged"].get(i, (0, 0))[0] for i in my_ids)
            p["days"][d]["paid_calls"] = p["days"][d].get("paid_calls", 0) + sum(calls["tagged"].get(i, (0, 0))[1] for i in my_ids)
    out = []
    for p in pubs.values():
        p["offers"] = sorted(x for x in p["offers"] if x)
        p["clicks14"] = sum(v["clicks"] for v in p["days"].values())
        p["calls14"] = sum(v["calls"] for v in p["days"].values())
        if p["publisher"] in SIGNED or p["clicks14"] or p["calls14"]:
            out.append(p)
    out.sort(key=lambda p: (p["publisher"] not in SIGNED, -p["clicks14"] - p["calls14"], p["publisher"].lower()))
    c = {"t": time.time(), "made": store.now(), "days": [d.isoformat() for d in days], "publishers": out, "error": err,
         "qs": _qs_from(ef)}
    _set(K_DAILY, c)
    return c


K_NETS, NET_DAYS = "network_daily", 30
AD_NETWORKS = ["Mondiad", "MGID", "AdMaven", "PropellerAds"]  # the networks the media buyer runs


def networks(fresh=False):
    """The media buyer's daily numbers for each ad network, last NET_DAYS days, from Everflow. Cached for 30 minutes."""
    c = _get(K_NETS, None)
    if c and not fresh and time.time() - c.get("t", 0) < 1800:
        return c
    today = dt.date.today()
    days = [(today - dt.timedelta(days=i)).isoformat() for i in range(NET_DAYS - 1, -1, -1)]
    ef, err = _ef_daily(today - dt.timedelta(days=NET_DAYS - 1), today)
    if err and c:
        return c
    key = lambda n: "".join(ch for ch in n.lower() if ch.isalnum())
    nets = {n: {m: [0] * len(days) for m in ("clicks", "quotes", "cost", "revenue")} for n in AD_NETWORKS}
    for r in ef:
        n = next((n for n in AD_NETWORKS if key(n) in key(r["publisher"])), None)
        if n is None or r["day"] not in days:
            continue
        i = days.index(r["day"])
        for m, k in (("clicks", "clicks"), ("quotes", "events"), ("cost", "payout"), ("revenue", "revenue")):
            nets[n][m][i] = round(nets[n][m][i] + r[k], 2)
    c = {"t": time.time(), "made": store.now(), "days": days, "networks": nets, "error": err}
    if not err:
        _set(K_NETS, c)
    return c


def _qs_from(ef):
    """QuinStreet click offers: revenue per click per day (the bid watch)."""
    try:
        import publishers
        qs_offers = {r["campaign"] for r in publishers.board().get("rows", []) if (r.get("buyer") or "").lower().startswith("quin")}
    except Exception:
        qs_offers = set()
    by = {}
    for r in ef:
        if r["offer"] not in qs_offers:
            continue
        x = by.setdefault(r["day"], {"day": r["day"], "clicks": 0, "revenue": 0.0, "conv": 0})
        x["clicks"] += r["clicks"]
        x["revenue"] += r["revenue"]
        x["conv"] += r["conv"]
    rows = sorted(by.values(), key=lambda x: x["day"], reverse=True)[:21]
    for x in rows:
        x["revenue"] = round(x["revenue"], 2)
        x["per_click"] = round(x["revenue"] / x["clicks"], 4) if x["clicks"] else 0
        x["per_conv"] = round(x["revenue"] / x["conv"], 2) if x["conv"] else 0
    return {"offers": sorted(qs_offers), "rows": rows}


def sources(sb):
    """Per traffic source (publisher or network) for 30 days: clicks, conversions, revenue, cost, revenue and cost per click, and a flag."""
    out = []
    for x in sb.get("by_publisher", []):
        clicks = x.get("clicks", 0)
        rpc = x["revenue"] / clicks if clicks else 0
        cpc = x["payout"] / clicks if clicks else 0
        flag = ""
        if clicks >= 10000 and (x.get("conv", 0) / clicks < 0.0005 or rpc < 0.001):
            flag = "These look like impressions, not clicks: almost no conversions per click"
        out.append(dict(x, rpc=round(rpc, 4), cpc=round(cpc, 4), flag=flag))
    return out


def definitions():
    return _get(K_DEFS, {})


def set_definition(offer_id, meaning, who):
    if meaning not in CLICK_MEANINGS:
        raise ValueError("Pick what a click means on this campaign.")
    d = definitions()
    d[str(offer_id)] = {"meaning": meaning, "by": who, "ts": store.now()}
    _set(K_DEFS, d)


# ---------------------------------------------------------------- lead economics (roofing, legal) with a spend cap
VERTICALS = {"roofing": "Home Service Live: Roofing", "legal": "First Legal: legal leads"}


def leads():
    d = _get(K_LEADS, None)
    if d is None:
        d = {"caps": {"roofing": {"cap": 0.0, "target_cost": 85.0, "price": 175.0}, "legal": {"cap": 0.0, "target_cost": 100.0, "price": 350.0}}, "days": []}
    return d


def save_cap(vertical, cap, target_cost, price, who):
    if vertical not in VERTICALS:
        raise ValueError("Unknown vertical.")
    d = leads()
    d["caps"][vertical] = {"cap": float(cap or 0), "target_cost": float(target_cost or 0), "price": float(price or 0), "by": who, "ts": store.now()}
    _set(K_LEADS, d)


def add_day(vertical, day, spend, leads_n, sold, revenue, who):
    if vertical not in VERTICALS:
        raise ValueError("Unknown vertical.")
    try:
        dt.date.fromisoformat(day)
        spend, leads_n, sold, revenue = float(spend or 0), int(leads_n or 0), int(sold or 0), float(revenue or 0)
    except Exception:
        raise ValueError("Use a date like 2026-12-03 and numbers for spend, leads, sold and revenue.")
    d = leads()
    d["days"] = [x for x in d["days"] if not (x["vertical"] == vertical and x["day"] == day)]
    d["days"].append({"vertical": vertical, "day": day, "spend": spend, "leads": leads_n, "sold": sold, "revenue": revenue, "by": who, "ts": store.now()})
    d["days"].sort(key=lambda x: x["day"], reverse=True)
    _set(K_LEADS, d)


def lead_summary():
    d = leads()
    month = dt.date.today().strftime("%Y-%m")
    out = []
    for v, label in VERTICALS.items():
        rows = [x for x in d["days"] if x["vertical"] == v]
        mrows = [x for x in rows if x["day"].startswith(month)]
        spend, n, sold, rev = (sum(x[k] for x in mrows) for k in ("spend", "leads", "sold", "revenue"))
        cap = d["caps"].get(v, {})
        out.append({"vertical": v, "label": label, "rows": rows[:14], "spend": round(spend, 2), "leads": n, "sold": sold, "revenue": round(rev, 2),
                    "cpl": round(spend / n, 2) if n else 0, "margin": round(rev - spend, 2), "cap": cap.get("cap", 0), "target_cost": cap.get("target_cost", 0),
                    "price": cap.get("price", 0), "over_cap": bool(cap.get("cap")) and spend >= cap.get("cap", 0),
                    "near_cap": bool(cap.get("cap")) and spend >= 0.8 * cap.get("cap", 0)})
    return out
