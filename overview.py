"""Dashboard overview: where we are (a visual flow of the assembly lines) and who has to do what (one queue per person, theirs on top).

Three lanes, each read from the live systems:
  Brands      Page live -> Calls tracked -> Buyer hooked up -> Open for business   (Jeff's three gates: page, phone tracking, buyer)
  Publishers  Signed -> Page tracks calls -> Postback -> Test click -> Test call paid -> Live   (the go-live board)
  Partners    the six onboarding milestones (Partner onboarding)
Queues: actions worked out from those systems (they clear themselves when the step is done) plus team actions agreed in chat or on calls
(stored in the meta table; anyone can add one from the dashboard or tick it done)."""
import json
import re
import time

import store

K_ACTIONS, K_BUYERS, K_NOTES = "overview_actions", "overview_buyer_check", "overview_notes"
DECISIONS = {"approved": "Approved", "declined": "Not approved", "done": "Done", "note": "Note"}
SHARED = ["ravi", "ryan", "jeff"]  # owners for setup work with no clear owner (Ringba, Everflow, pricing): whoever gets to it first finishes it
# manual actions moved to the shared owners (matched on the start of the title, after any "Name: " prefix)
SHARED_TITLES = ("set per-call buyer bids", "add numbers to the final expense ring pool", "turn off debt center's duplicate everflow postback")

PEOPLE = [
    ("jeff", "Jeff", "jl@bluewingads.com", "Approvals and decisions"),
    ("ryan", "Ryan", "ryan@bluewingads.com", "Legal review, contracts and payments"),
    ("florie", "Florie", "florie@bluewingads.com", "Publisher outreach, test calls and handoff"),
    ("tina", "Tina", "tina@bluewingads.com", "Media buying and ad creatives"),
    ("sydney", "Sydney", "sydney@bluewingads.com", "Socials"),
    ("kunal", "Kunal", "kunal@dayoneventurepartners.com", "Studio, sites, tracking tests"),
    ("ravi", "Ravi", "ravi@dayoneventurepartners.com", "Ringba, Everflow, media buying"),
    ("kim", "Kim", "kim@dayoneventurepartners.com", "Team lead, plan and reporting"),
    ("lekha", "Lekha", "", "Access, logins and 1Password"),
]
BY_EMAIL = {p[2]: p[0] for p in PEOPLE if p[2]}

HOWTO = {
    "set per-call buyer bids": ["Ringba: Campaigns, Final Expense, Routing: open each buyer target.", "Set the bid per call and the minimum call length the buyer pays for (e.g. 120 s).",
                                "Ravi and Ryan agree the numbers; Jeff approves them here with Approve.", "Do Final Expense first, then copy the same set-up to the other call brands."],
    "add numbers to the final expense ring pool": ["Ringba: Numbers, Number pools, the Final Expense pool.", "Get the cost of 20 to 30 more toll-free numbers and post it here as a note.",
                                                   "After Jeff approves, buy them into the same pool. Nothing changes on the pages: they pick numbers from the pool."],
    "turn off debt center's duplicate everflow postback": ["Ringba: Campaigns, Debt Center, Integrations / Pixels.", "There are two pixels on the 'converted' event that call the Everflow URL.",
                                                           "Keep one (the one with everflow_transaction_id) and turn the other off.", "Place one test call and check Everflow shows one conversion, not two."],
    "send kunal the stripe details": ["Stripe: Settings, Business, and the account the deposits should go to.", "Share access through 1Password (not WhatsApp).",
                                      "Kunal then turns on card capture in buyer onboarding."],
    "approve the per-call publisher payout": ["Ravi posts the proposed price per call and minimum call length as a note here.", "Reply with Approve, or Not approved with the number you want."],
    "mondiad: raise the budget": ["Mondiad dashboard: Billing. There is no budget, so clicks stopped.", "Reply Approve with the amount, or Not approved."],
    "propellerads": ["Reply Approve and Florie sends PropellerAds the campaign details, or Not approved."],
    "legal review of the site wording": ["Open Legal review in the sidebar.", "Read each brand's pages and approve, or leave a note on the line to change.",
                                         "Keep 'insurance agent' until licensed-agent wording is cleared."],
    "mondiad: confirm the tracking url": ["Take the tracking URL Mondiad uses and open it in a private window.", "Everflow must show the click in a minute (Reporting, Clicks).",
                                          "If it does not, copy the right link from Tracking links in the studio and send it to Mondiad."],
    "send kunal the ringba, everflow and leadprosper api keys": ["Ringba: Settings, API Access Tokens, create one called 'Studio'.", "Everflow: Control Center, Security, API Keys, create a network key.",
                                                                "LeadProsper: Settings, API, copy the key.", "Put all three in the shared 1Password vault and tell Kunal. Never paste keys in WhatsApp."],
    "ray advertising: confirm direct calls": ["Ask Ray: clicks to our page, or calls straight to a number?", "If calls: Ravi makes Ray a Ringba publisher with his own number on the Final Expense campaign.",
                                              "Send Ray the number; his calls then show up on the publisher board by name."],
    "set up 1password": ["One vault per platform: Ringba, Everflow, LeadProsper, Vercel, domain registrar, Stripe.", "Move each login's 2FA to the shared authenticator in 1Password, off personal phones.",
                         "Share the vaults with Kunal, Ravi and Jeff. Tick this when done."],
    "enter lead economics daily": ["Sidebar, Lead economics.", "Each morning add yesterday's spend, leads, sold and revenue for roofing and legal.",
                                   "Set the monthly spend cap once; the page warns at 80% and says pause at 100%."],
    "daily socials plan": ["Share the plan for the week (posts, dates, channels) as a note here, then tick it."],
}


def how(title):
    bare = re.sub(r"^(ravi|kunal|ryan|jeff|florie|lekha): ", "", title, flags=re.I).lower()
    return next((v for k, v in HOWTO.items() if bare.startswith(k)), [])


SEED = []  # team actions are added from the dashboard (Add an action), not kept in code


def _get(key, default):
    r = store.q("select value from meta where key=?", (key,))
    try:
        return json.loads(r[0]["value"]) if r else default
    except Exception:
        return default


def _set(key, obj):
    store.x("insert or replace into meta(key,value) values(?,?)", (key, json.dumps(obj)))


# ---------------------------------------------------------------- team actions (manual)

def actions():
    a = _get(K_ACTIONS, None)
    changed = False
    for x in a or []:
        if x.get("owner") == "dayone":  # the shared DayOne list split into Kunal and Ravi
            x["owner"] = "kunal" if x["title"].lower().startswith("kunal") else "ravi"
            changed = True
        bare = re.sub(r"^(ravi|kunal): ", "", x["title"], flags=re.I)
        if not x.get("owners") and bare.lower().startswith(SHARED_TITLES):
            x["owners"], x["title"] = list(SHARED), bare[:1].upper() + bare[1:]
            changed = True
    if changed:
        _set(K_ACTIONS, a)
    if a is None:
        a = [{"id": f"s{i}", "owner": o, "title": t, "detail": d, "due": due, "done": False, "added": store.now(), "by": "setup"}
             for i, (o, t, d, due) in enumerate(SEED)]
        _set(K_ACTIONS, a)
    return a


def owners(x):
    return x.get("owners") or [x["owner"]]


def add(owner, title, detail, due, who):
    shared = owner == "shared"
    if not shared and owner not in dict((p[0], 1) for p in PEOPLE):
        raise ValueError("Pick who owns it.")
    title = (title or "").strip()[:200]
    if not title:
        raise ValueError("Say what needs doing.")
    a = actions()
    a.append({"id": f"m{int(time.time() * 1000)}", "owner": SHARED[0] if shared else owner, **({"owners": list(SHARED)} if shared else {}), "title": title, "detail": (detail or "").strip()[:400], "due": (due or "").strip()[:30],
              "done": False, "added": store.now(), "by": who})
    _set(K_ACTIONS, a)
    store.log_event("", "overview.add", {"owner": owner, "title": title}, who)


def mark(aid, done, who):
    a = actions()
    for x in a:
        if x["id"] == aid:
            x["done"], x["done_at"], x["done_by"] = bool(done), store.now(), who
            _set(K_ACTIONS, a)
            store.log_event("", "overview.done" if done else "overview.reopen", {"title": x["title"]}, who)
            return
    raise ValueError("That action is no longer here. Refresh the page.")


def notes():
    """{action id: [{who, ts, text, decision}]}, for team actions and the ones worked out from the systems alike."""
    return _get(K_NOTES, {})


def reply(aid, text, decision, who):
    """A written reply on an action: a decision or approval with its reasons, or just a note. Approved, not approved and done close a team action."""
    text = (text or "").strip()[:2000]
    if decision not in DECISIONS:
        raise ValueError("Pick approve, not approved, done or note.")
    if not text and decision == "note":
        raise ValueError("Type your note first.")
    n = notes()
    n.setdefault(aid, []).append({"who": who, "ts": store.now(), "text": text, "decision": decision})
    _set(K_NOTES, n)
    a = actions()
    x = next((y for y in a if y["id"] == aid), None)
    if x and decision != "note":
        x["done"], x["done_at"], x["done_by"], x["decision"] = True, store.now(), who, DECISIONS[decision]
        _set(K_ACTIONS, a)
    title = x["title"] if x else aid
    store.log_event("", "overview.reply", {"title": title, "decision": DECISIONS[decision], "text": text[:300]}, who)


# ---------------------------------------------------------------- lanes

def _buyers_hooked():
    """Ringba campaign ids that routed at least one call to a buyer (target) in the last 90 days. Cached for an hour."""
    c = _get(K_BUYERS, None)
    if c and time.time() - c.get("t", 0) < 3600:
        return set(c["ids"])
    import datetime as dt
    import integrations as I
    ids = set()
    if I.mode("ringba") == "live":
        base, h = I._rb()
        now = dt.datetime.now(dt.timezone.utc)
        body = {"reportStart": (now - dt.timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ"), "reportEnd": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "groupByColumns": [{"column": "campaignName"}, {"column": "targetName"}], "valueColumns": [{"column": "callCount"}], "maxResultsPerGroup": 1000}
        code, js = I._http("POST", base + "/insights", h, body)
        names = {x["name"]: x["id"] for x in I.ringba_campaigns()}
        for r in ((js.get("report") or {}).get("records", []) if isinstance(js, dict) else []):
            if (r.get("targetName") or "").strip() and r.get("campaignName") in names:
                ids.add(names[r["campaignName"]])
    _set(K_BUYERS, {"t": time.time(), "ids": sorted(ids)})
    return ids


def brand_lane():
    import core
    import paths
    try:
        doms = json.load(open(paths.SRC.parent / "sites-deploy" / "domains.json", encoding="utf-8"))
    except Exception:
        doms = {}
    live_names = {n.lower() for n in doms}
    try:
        hooked = _buyers_hooked()
    except Exception:
        hooked = set()
    alias = {"easy-loan-center": "ez loan", "home-savers": "homes savers", "prime-health-clinic": "prime health"}
    stages = [("page", "Page live"), ("calls", "Calls tracked"), ("buyer", "Buyer hooked up"), ("open", "Open for business")]
    cols = {k: [] for k, _ in stages}
    for b in core.load_brands():
        s = b["slug"]
        page = b["name"].lower() in live_names or alias.get(s, "") in live_names or (core.OUT / s / "index.html").exists()
        snip = paths.SRC / "data" / "snippets" / s / "ringba_snippet.html"
        calls = snip.exists() and "ringba.com" in snip.read_text(encoding="utf-8", errors="ignore")
        camp_ids = set(re.findall(r"CA[0-9a-f]{32}", b.get("ringba_campaign") or "")) | set(re.findall(r"CA[0-9a-f]{32}", snip.read_text(encoding="utf-8", errors="ignore") if snip.exists() else ""))
        buyer = bool(camp_ids & hooked)
        if page and calls and buyer:
            cols["open"].append(b["name"])
        elif page and calls:
            cols["buyer"].append(b["name"])
        elif page:
            cols["calls"].append(b["name"])
        else:
            cols["page"].append(b["name"])
    return [{"key": k, "label": l, "items": cols[k]} for k, l in stages]


def publisher_lane(gl):
    import golive
    cols = {k: [] for k, _ in golive.STEPS}
    for r in gl.get("rows", []):
        cols[r["blocker"] or "live"].append(f'{r["publisher"]} ({r["brand"]})')
    return [{"key": k, "label": l, "items": cols[k]} for k, l in golive.STEPS]


def partner_lane():
    import buyers
    cols = {x[0]: [] for x in buyers.STAGES}
    for b in buyers.all_buyers():
        if buyers.kind_of(b) != "buyer":  # supply partners (publishers) are in the supply lane
            continue
        sg = buyers.stages(b)
        cur = next((x for x in sg if x["state"] == "current"), sg[-1])
        cols[cur["key"]].append(b.get("company") or "Partner")
    return [{"key": x[0], "label": x[1], "items": cols[x[0]]} for x in buyers.STAGES]


# ---------------------------------------------------------------- auto actions (clear themselves)

def auto_actions(gl):
    out = []
    for r in gl.get("rows", []):
        p, b = r["publisher"], r["brand"]
        if r["blocker"] == "click":
            out.append(("florie", f"Send {p} their {b} tracking link and ask for a test click", "Copy the message from Tracking links; it has the link and the steps.", "/links",
                        ["Studio, Tracking links: find " + p + ".", "Copy the ready message (it has their link) and send it.", "Ask them for one click from their own traffic source."]))
        elif r["blocker"] == "call":
            out.append(("florie", f"Book the test call with {p} ({b})", "Not one paid call from them yet, so we cannot tell them to send traffic.", "/links",
                        ["Agree a time with " + p + " and tell Kunal.", "They open their tracking link (Tracking links in the studio) in a private window.",
                         "They call the number shown on the page, not the main number, and stay on 2+ minutes.", "Kunal confirms it in Ringba and Everflow; the publisher then moves to Live here."]))
            out.append(("kunal", f"Verify {p}'s test call in Ringba and Everflow", "The call shows with the click ID tag, and Everflow shows the conversion.", "/golive",
                        ["Ringba: Call logs, find the call, check the everflow_transaction_id tag.", "Everflow: Reporting, Conversions, find the conversion for " + p + ".",
                         "If the tag is missing, check the page loads the Ringba script and the link carries the parameters."]))
        elif r["blocker"] == "live":
            out.append(("florie", f"Hand off {p}: tell them they are live and agree a daily cap", "", "/golive",
                        ["Tell " + p + " they are clear to send traffic.", "Agree a daily call cap and the hours.", "Ravi checks calls and rejects the next morning."]))
        elif r["blocker"] in ("page", "postback", "signed"):
            out.append((SHARED, f"{p} on {b}: {r['action']}", r["checks"][r["blocker"]]["detail"], "/golive", []))
    try:
        import links
        affs = links.affiliates()
        for r in gl.get("rows", []):
            aid = affs.get(r["publisher"])
            if aid and r["blocker"] not in ("page", "postback", "signed"):
                try:
                    links.link(aid, r["offer_id"])
                except Exception as ex:
                    if "can't run this offer" in str(ex):
                        out.append((SHARED, f"Approve {r['publisher']} on Everflow offer {r['offer_id']} ({r['offer']})",
                                    "Everflow says they can't run this offer, so no tracking link can be made.", "/links",
                                    ["Everflow: Offers, offer " + str(r["offer_id"]) + ", Visibility.", "Either set the offer to Public, or add " + r["publisher"] + " to the approved partners.",
                                     "Save. Their tracking link then appears in the studio under Tracking links."]))
    except Exception:
        pass
    try:
        import buyers
        s = buyers.settings()
        missing = [lab for k, lab in (("msa_url", "MSA"), ("io_url", "IO"), ("deposit_url", "deposit"), ("booking_url", "booking")) if not s.get(k)]
        if missing:
            out.append(("ryan", f"Add the {', '.join(missing)} links to Partner onboarding", "Buyers can't sign or pay until these are in, so no buyer is onboarding.", "/buyers",
                        ["Studio: Onboarding (supply & demand), Team, links and signature.", "Paste the MSA and IO links (DocuSign or PDF), the deposit link (Stripe) and the booking link (Calendly).",
                         "Save. Every buyer's onboarding page then shows them."]))
    except Exception:
        pass
    try:
        import compliance
        import core
        waiting = [b["name"] for b in core.load_brands() if (core.OUT / b["slug"] / "index.html").exists() and not compliance.status(b["slug"])["approved"]]
        if waiting:
            out.append(("ryan", f"Legal review: {len(waiting)} brand pages waiting", ", ".join(waiting[:8]) + (" and more" if len(waiting) > 8 else ""), "/review",
                        ["Sidebar, Legal review: open each brand.", "Read the pages; approve the brand, or leave a note on the line to change.",
                         "Approved brands drop off this list by themselves."]))
    except Exception:
        pass
    return [{"id": "auto-" + re.sub(r"[^a-z0-9]+", "-", t.lower())[:60], "owner": o[0] if isinstance(o, list) else o,
             **({"owners": list(o)} if isinstance(o, list) else {}), "title": t, "detail": d, "link": l, "auto": True, "how": h} for o, t, d, l, h in out]


def build(viewer=""):
    import golive
    gl = golive.board()
    me = BY_EMAIL.get((viewer or "").lower(), "")
    queue = {p[0]: [] for p in PEOPLE}
    for x in auto_actions(gl):
        for o in owners(x):
            queue.setdefault(o, []).append(x)
    for x in actions():
        if not x.get("done"):
            x = dict(x, how=x.get("how") or how(x["title"]))
            for o in owners(x):
                queue.setdefault(o, []).append(x)
    nts = notes()
    for lst in queue.values():
        for x in lst:
            x["notes"] = nts.get(x["id"], [])
    done = [dict(x, notes=nts.get(x["id"], [])) for x in actions() if x.get("done")]
    done.sort(key=lambda x: x.get("done_at", ""), reverse=True)
    order = ([me] if me else []) + [p[0] for p in PEOPLE if p[0] != me]
    return {"me": me, "order": order, "people": {p[0]: {"name": p[1], "role": p[3]} for p in PEOPLE}, "queue": queue, "done": done[:8],
            "lanes": [("Brands: open for business", "Three gates: the page is live, calls are tracked, a buyer takes the calls. Each brand sits at the gate it is working on.", brand_lane()),
                      ("Supply partners: signed to live", "Publishers and affiliates who send us traffic. Each sits at the step blocking them, and proves a matched test call before sending traffic.", publisher_lane(gl)),
                      ("Demand partners: onboarding", "Buyers who take our calls and leads, moving through the six onboarding milestones.", partner_lane())],
            "made": gl.get("made", "")}
