"""Scoreboard: what we put on the board, in dollars, for today, the last 7 days and the last 30 days (Jeff, 3 Dec 2026).

Money comes from Everflow (revenue, publisher payout, conversions, clicks per offer and publisher) and from Ringba (calls, and money for call
campaigns that do not post their conversions to Everflow, such as the existing call-transfer business). A Ringba campaign that sends its
converted calls to Everflow is counted once, from Everflow, so nothing is double counted. Calls always come from Ringba.
Each offer and call campaign is credited to a brand by the IDs in brands.csv, else by its name; anything else is "Other campaigns".
Cached in the meta table for CACHE_MIN minutes. Campaign rollouts (campaigns()) reuse the same pull."""
import datetime as dt
import json
import re
import time

import store

KEY, K_PIXEL = "scoreboard", "scoreboard_pixels"
CACHE_MIN = 15
PERIODS = [("today", "Today", 0), ("d7", "Last 7 days", 7), ("d30", "Last 30 days", 30)]
OTHER = "Other campaigns"


def _get(key, default):
    r = store.q("select value from meta where key=?", (key,))
    try:
        return json.loads(r[0]["value"]) if r else default
    except Exception:
        return default


def _set(key, obj):
    store.x("insert or replace into meta(key,value) values(?,?)", (key, json.dumps(obj)))


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def _brand_matchers():
    import core
    out = []
    for b in core.load_brands():
        offers = {x.strip() for x in (b.get("everflow_offer") or "").split(",") if x.strip()}
        rb = set(re.findall(r"CA[0-9a-f]{32}", b.get("ringba_campaign") or ""))
        try:
            snip = open(core.DATA / "snippets" / b["slug"] / "ringba_snippet.html", encoding="utf-8").read()
            rb |= set(re.findall(r"CA[0-9a-f]{32}", snip))
        except Exception:
            pass
        names = {_norm(b["name"])} | ({"ussavingscenter", "ussavingcenter"} if b["slug"] == "us-saving-center" else set()) | \
                ({"homessavers"} if b["slug"] == "home-savers" else set()) | ({"ezloan", "easyloancenter"} if b["slug"] == "easy-loan-center" else set())
        out.append({"slug": b["slug"], "name": b["name"], "offers": offers, "ringba": rb, "names": names})
    return out


def _brand_of(m, offer_id="", rb_id="", name=""):
    for b in m:
        if (offer_id and offer_id in b["offers"]) or (rb_id and rb_id in b["ringba"]):
            return b["name"]
    n = _norm(name)
    for b in m:
        if any(x and n.startswith(x) for x in b["names"]):
            return b["name"]
    return OTHER


def _ef_rows(start, end):
    """Everflow money per offer and publisher between two dates (inclusive)."""
    import integrations as I
    if I.mode("everflow") != "live":
        return [], "Everflow is not connected."
    body = {"from": start.isoformat(), "to": end.isoformat(), "timezone_id": 90, "currency_id": "USD",
            "columns": [{"column": "offer"}, {"column": "affiliate"}], "query": {"filters": []}}
    code, js = I._http("POST", I.EF + "/reporting/entity/table", I._ef(), body)
    if code != 200 or not isinstance(js, dict):
        return [], f"Everflow report: HTTP {code}"
    out = []
    for t in js.get("table", []):
        cols = {c.get("column_type"): c for c in t.get("columns", [])}
        r = t.get("reporting", {})
        out.append({"offer_id": str((cols.get("offer") or {}).get("id", "")), "offer": (cols.get("offer") or {}).get("label", ""),
                    "publisher": (cols.get("affiliate") or {}).get("label", ""), "clicks": int(r.get("total_click", 0) or 0),
                    "conv": int(r.get("cv", 0) or 0), "revenue": float(r.get("revenue", 0) or 0), "payout": float(r.get("payout", 0) or 0)})
    return out, ""


def _rb_rows(start, end):
    """Ringba calls and money per campaign and publisher."""
    import integrations as I
    if I.mode("ringba") != "live":
        return [], "Ringba is not connected."
    base, h = I._rb()
    body = {"reportStart": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "reportEnd": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "groupByColumns": [{"column": "campaignName"}, {"column": "publisherName"}],
            "valueColumns": [{"column": "callCount"}, {"column": "convertedCalls"}, {"column": "conversionAmount"}, {"column": "payoutAmount"}],
            "maxResultsPerGroup": 1000}
    code, js = I._http("POST", base + "/insights", h, body)
    if code != 200 or not isinstance(js, dict):
        return [], f"Ringba report: HTTP {code}"
    return [{"campaign": (r.get("campaignName") or "").strip(), "publisher": (r.get("publisherName") or "No publisher").strip(),
             "calls": int(r.get("callCount", 0) or 0), "conv": int(r.get("convertedCalls", 0) or 0),
             "revenue": float(r.get("conversionAmount", 0) or 0), "payout": float(r.get("payoutAmount", 0) or 0)}
            for r in (js.get("report") or {}).get("records", [])], ""


def _posts_to_everflow(names_to_ids):
    """Ringba campaign ids whose converted calls are sent to Everflow (their money is counted from Everflow). Cached for a day."""
    import integrations as I
    c = _get(K_PIXEL, {})
    if time.time() - c.get("t", 0) > 86400:
        c = {"t": time.time(), "ids": {}}
    base, h = I._rb()
    for cid in names_to_ids.values():
        if cid and cid not in c["ids"]:
            code, js = I._http("GET", base + "/campaigns/" + cid, h)
            cb = (js.get("campaign", js) if isinstance(js, dict) else {}).get("eventCallBacks") or []
            c["ids"][cid] = any("everflow" in (x.get("pixelUrl") or "").lower() or "bshzqtch2trk" in (x.get("pixelUrl") or "") for x in cb
                                if x.get("eventCode") == "converted")
    _set(K_PIXEL, c)
    return {k for k, v in c["ids"].items() if v}


def _sum(rows, ours):
    """Totals for our brands (ours=True) or for everything else, the existing call-transfer business (ours=False)."""
    t = {"revenue": 0.0, "payout": 0.0, "calls": 0, "conv": 0, "clicks": 0}
    for r in rows:
        if (r["brand"] != OTHER) != ours:
            continue
        t["calls"] += r.get("calls", 0)
        t["clicks"] += r.get("clicks", 0)
        if r["source"] == "Everflow" or r.get("money_counted"):
            t["revenue"] += r["revenue"]
            t["payout"] += r["payout"]
            t["conv"] += r["conv"]
    t = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in t.items()}
    t["profit"] = round(t["revenue"] - t["payout"], 2)
    return t


def build():
    import integrations as I
    t0 = time.time()
    now = dt.datetime.now(dt.timezone.utc)
    today = now.date()
    m = _brand_matchers()
    camp_ids = {x["name"]: x["id"] for x in I.ringba_campaigns()} if I.mode("ringba") == "live" else {}
    errors, periods, raw = [], {}, {}
    posting = None
    for key, label, days in PERIODS:
        start_d = today - dt.timedelta(days=max(days - 1, 0))
        ef, e1 = _ef_rows(start_d, today)
        rb, e2 = _rb_rows(dt.datetime.combine(start_d, dt.time(0), dt.timezone.utc), now)
        errors += [x for x in (e1, e2) if x and x not in errors]
        if posting is None:
            posting = _posts_to_everflow({c["campaign"]: camp_ids.get(c["campaign"], "") for c in rb if c["calls"]}) if rb else set()
        tot = {"revenue": 0.0, "payout": 0.0, "calls": 0, "conv": 0, "clicks": 0}
        rows = []
        for r in ef:
            brand = _brand_of(m, offer_id=r["offer_id"], name=r["offer"])
            rows.append(dict(r, brand=brand, source="Everflow"))
            tot["revenue"] += r["revenue"]
            tot["payout"] += r["payout"]
            tot["conv"] += r["conv"]
            tot["clicks"] += r["clicks"]
        for r in rb:
            cid = camp_ids.get(r["campaign"], "")
            brand = _brand_of(m, rb_id=cid, name=r["campaign"])
            counted = cid not in posting  # money already in Everflow for campaigns that post back
            rows.append(dict(r, brand=brand, source="Ringba", money_counted=counted, campaign_id=cid))
            tot["calls"] += r["calls"]
            if counted:
                tot["revenue"] += r["revenue"]
                tot["payout"] += r["payout"]
                tot["conv"] += r["conv"]
        tot = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in tot.items()}
        tot["profit"] = round(tot["revenue"] - tot["payout"], 2)
        periods[key] = dict(tot, label=label, ours=_sum(rows, True), other=_sum(rows, False))
        raw[key] = rows

    def group(rows, field):
        g = {}
        for r in rows:
            k = r.get(field) or "Unknown"
            x = g.setdefault(k, {"name": k, "revenue": 0.0, "payout": 0.0, "calls": 0, "conv": 0, "clicks": 0})
            x["calls"] += r.get("calls", 0)
            x["clicks"] += r.get("clicks", 0)
            if r["source"] == "Everflow" or r.get("money_counted"):
                x["revenue"] += r["revenue"]
                x["payout"] += r["payout"]
                x["conv"] += r["conv"]
        out = []
        for x in g.values():
            x["revenue"], x["payout"] = round(x["revenue"], 2), round(x["payout"], 2)
            x["profit"] = round(x["revenue"] - x["payout"], 2)
            if x["revenue"] or x["payout"] or x["calls"] or x["clicks"]:
                out.append(x)
        return sorted(out, key=lambda x: (-x["revenue"], -x["calls"], -x["clicks"]))

    board = {"made": store.now(), "periods": periods, "by_brand": group(raw["d30"], "brand"), "by_publisher": group(raw["d30"], "publisher")[:10],
             "offers30": [r for r in raw["d30"] if r["source"] == "Everflow"], "calls7": [r for r in raw["d7"] if r["source"] == "Ringba"],
             "offers7": [r for r in raw["d7"] if r["source"] == "Everflow"], "calls30": [r for r in raw["d30"] if r["source"] == "Ringba"],
             "errors": errors, "seconds": round(time.time() - t0, 1)}
    _set(KEY, board)
    return board


def board(max_age_min=CACHE_MIN, fresh=False):
    b = _get(KEY, None)
    if b and not fresh:
        try:
            age = (time.time() - time.mktime(time.strptime(b["made"], "%Y-%m-%d %H:%M:%S"))) / 60
        except Exception:
            age = 1e9
        if age <= max_age_min:
            return b
    try:
        return build()
    except Exception as ex:
        return b or {"made": "", "periods": {}, "by_brand": [], "by_publisher": [], "errors": [f"Scoreboard could not load: {str(ex)[:160]}"]}


# ---------------------------------------------------------------- campaign rollouts within each brand

GATES = [("page", "Page live"), ("calls", "Calls tracked"), ("buyer", "Buyer hooked up"), ("traffic", "Publishers sending"), ("earning", "Earning")]
K_CAMPS = "campaign_rollouts_v2"


def campaigns(fresh=False):
    """Every Everflow offer that belongs to a brand, as a campaign with the five gates and its 30-day money. Cached 30 minutes."""
    c = _get(K_CAMPS, None)
    if c and not fresh:
        try:
            if (time.time() - time.mktime(time.strptime(c["made"], "%Y-%m-%d %H:%M:%S"))) / 60 <= 30:
                return c
        except Exception:
            pass
    import core
    import golive
    import overview
    sb = board()
    m = _brand_matchers()
    offers = golive._offers()
    try:
        hooked = overview._buyers_hooked()
    except Exception:
        hooked = set()
    money30, clicks7 = {}, {}
    for r in sb.get("offers30", []):
        x = money30.setdefault(r["offer_id"], {"revenue": 0.0, "payout": 0.0, "conv": 0})
        x["revenue"] += r["revenue"]
        x["payout"] += r["payout"]
        x["conv"] += r["conv"]
    for r in sb.get("offers7", []):
        clicks7[r["offer_id"]] = clicks7.get(r["offer_id"], 0) + r["clicks"]
    page_cache, by_brand = {}, {}
    for name, o in offers.items():
        brand = _brand_of(m, offer_id=o["id"], name=name)
        if brand == OTHER:
            continue
        url = re.sub(r"\?.*", "", o["url"] or "")
        if url:
            golive._page_check(o["url"], [], page_cache)
            tags = page_cache.get(url)
        else:
            tags = "error: no destination URL"
        page_ok = not isinstance(tags, str)
        kind = "clicks" if "click" in name.lower() or (page_ok and not tags and "nextinsure" in name.lower()) else "calls"
        calls_ok = page_ok and (bool(tags) or kind == "clicks")  # click offers are paid per click: no phone tracking needed
        buyer_ok = calls_ok and (kind == "clicks" or any(t in hooked for t in tags))
        mon = money30.get(o["id"], {"revenue": 0.0, "payout": 0.0, "conv": 0})
        gates = {"page": page_ok, "calls": calls_ok, "buyer": buyer_ok, "traffic": clicks7.get(o["id"], 0) > 0, "earning": mon["revenue"] > 0}
        nxt = next((k for k, _ in GATES if not gates[k]), None)
        detail = {"page": f"{url or 'No destination URL'} does not open" if not page_ok else "",
                  "calls": "The page has no Ringba number tag, so calls are not tracked" if page_ok and not calls_ok else "",
                  "buyer": "No buyer has taken a call on this campaign's Ringba campaign in 90 days" if calls_ok and not buyer_ok else "",
                  "traffic": "No publisher clicks in the last 7 days", "earning": "No revenue in the last 30 days"}
        by_brand.setdefault(brand, []).append({"offer_id": o["id"], "name": name, "url": url, "kind": kind, "gates": gates, "next": nxt,
                                               "next_detail": detail.get(nxt, "") if nxt else "Earning",
                                               "revenue30": round(mon["revenue"], 2), "profit30": round(mon["revenue"] - mon["payout"], 2),
                                               "conv30": mon["conv"], "clicks7": clicks7.get(o["id"], 0)})
    try:
        import lp
        planned = {}
        for r in lp.rows("campaign"):
            planned[_brand_of(m, name=r["brand"])] = planned.get(_brand_of(m, name=r["brand"]), 0) + 1
    except Exception:
        planned = {}
    out = []
    for b in core.load_brands():
        cs = sorted(by_brand.get(b["name"], []), key=lambda x: (-x["revenue30"], x["name"].lower()))
        out.append({"brand": b["name"], "slug": b["slug"], "campaigns": cs, "planned": planned.get(b["name"], 0),
                    "live": sum(1 for x in cs if x["next"] is None), "revenue30": round(sum(x["revenue30"] for x in cs), 2)})
    out.sort(key=lambda x: (-x["revenue30"], -len(x["campaigns"]), x["brand"].lower()))
    c = {"made": store.now(), "brands": out}
    _set(K_CAMPS, c)
    return c
