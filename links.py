"""Tracking links for publishers: one Everflow tracking link per publisher and offer, kept in one place for the whole team.

Links are created through Everflow's API (POST /networks/tracking/offers/clicks) and saved in the meta table, so the page loads fast and a link
never changes once a publisher has it. The page lists every signed publisher from the go-live board with their link, their go-live status and a
ready-to-send message; anyone can also make a link for any publisher and offer."""
import json

import store

KEY = "tracking_links"


def _get():
    r = store.q("select value from meta where key=?", (KEY,))
    try:
        return json.loads(r[0]["value"]) if r else {}
    except Exception:
        return {}


def _set(obj):
    store.x("insert or replace into meta(key,value) values(?,?)", (KEY, json.dumps(obj)))


def affiliates():
    """{name: id} for active and pending Everflow publishers."""
    import integrations as I
    if I.mode("everflow") != "live":
        return {}
    code, js = I._http("GET", I.EF + "/affiliates?page=1&page_size=500", I._ef())
    return {(a.get("name") or "").strip(): a["network_affiliate_id"] for a in (js.get("affiliates", []) if isinstance(js, dict) else [])
            if a.get("account_status") in ("active", "pending") and (a.get("name") or "").strip()}


def offers():
    """{id: name} for active Everflow offers."""
    import integrations as I
    if I.mode("everflow") != "live":
        return {}
    code, js = I._http("GET", I.EF + "/offers?page=1&page_size=500", I._ef())
    return {str(o["network_offer_id"]): (o.get("name") or "").strip() for o in (js.get("offers", []) if isinstance(js, dict) else [])
            if o.get("offer_status") == "active"}


def link(aff_id, offer_id, actor="studio"):
    """The publisher's tracking link for the offer: the saved one, or a new one from Everflow."""
    saved = _get()
    k = f"{aff_id}|{offer_id}"
    if k in saved:
        return saved[k]["url"]
    import integrations as I
    code, js = I._http("POST", I.EF + "/tracking/offers/clicks", I._ef(),
                       {"network_offer_id": int(offer_id), "network_affiliate_id": int(aff_id), "network_tracking_domain_id": 0, "is_use_secure_link": True})
    url = js.get("url") if code == 200 and isinstance(js, dict) else ""
    if not url:
        why = (js.get("error") if isinstance(js, dict) else "") or f"HTTP {code}"
        if "can't run this offer" in why:
            raise ValueError("Everflow says this publisher can't run this offer. Approve them on the offer in Everflow (Offers, the offer, Visibility), then reload.")
        raise ValueError(f"Everflow did not return a link: {why}")
    saved = _get()
    saved[k] = {"url": url, "made": store.now(), "by": actor}
    _set(saved)
    store.log_event("", "links.made", {"affiliate": aff_id, "offer": offer_id}, actor)
    return url


def rows():
    """One row per publisher and offer on the go-live board, with the tracking link and the partner contact if we have one."""
    import buyers
    import golive
    b = golive.board()
    affs = affiliates()
    contacts = {}
    for p in buyers.all_buyers():
        if p.get("kind") == "publisher":
            contacts[(p.get("company") or "").strip().lower()] = p
    out, errors = [], list(b.get("errors", []))
    for r in b.get("rows", []):
        aid = affs.get(r["publisher"])
        url, why = "", "" if aid else "This publisher was not found in Everflow."
        if aid:
            try:
                url = link(aid, r["offer_id"])
            except Exception as ex:
                why = str(ex)[:200]
        c = contacts.get(r["publisher"].lower(), {})
        out.append(dict(r, affiliate_id=aid, link=url, link_error=why, contact=c.get("contact_name") or "", partner_id=c.get("id") or ""))
    return out, errors, b.get("made", "")


def message(r):
    """What to send the publisher, matched to where they are on the road to live."""
    hi = f"Hi {r['contact']}," if r.get("contact") else "Hi,"
    if r.get("blocker") in ("signed", "page", "postback"):
        return ""  # not ready to send: the fix is on our side first
    if r.get("blocker") is None:
        return (f"{hi} you're live on {r['brand']}. Your tracking link stays the same: {r['link']}\n"
                f"Keep your click ID in sub1 so our postbacks match your clicks. We check calls and quality daily and will flag anything unusual.")
    return (f"{hi} here's your tracking link for {r['brand']} ({r['offer']}):\n{r['link']}\n\n"
            f"1. Add your click ID as sub1: {r['link']}?sub1={{your_click_id}}\n"
            f"2. Send us your postback URL with your click ID macro, and we'll fire it on every paid call.\n"
            f"3. Test first: click the link, call the number on the page and stay on the line for 2+ minutes. We'll confirm the call and the conversion on both sides.\n"
            f"4. Please share your ad creatives before launch for a quick compliance check (no health claims, no guaranteed approval).\n\n"
            f"Once the test call is confirmed, you're live. Thanks!")
