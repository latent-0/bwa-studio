"""Scoreboard (top of the dashboard) and campaign rollouts per brand. Both load in the background from /api/scoreboard so the dashboard stays fast."""
import scoreboard
import ui
from ui import e

ui.CSS = ui.CSS + """
.sbw{margin-bottom:22px}.sbh{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 10px}.sbh h2{margin:0;font:600 19px var(--fd)}.sbh span{color:var(--mut);font-size:12.5px}
.sbh button{margin-left:auto}
.sbp{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.sbc{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.sbc h3{margin:0 0 8px;font:600 12px var(--fb);letter-spacing:.06em;text-transform:uppercase;color:var(--mut)}
.sbc .big{font:600 30px/1.05 var(--fd)}.sbc .big.neg{color:var(--bad)}.sbc .big.pos{color:var(--ok)}
.sbc .sub{display:grid;grid-template-columns:repeat(3,auto);gap:4px 14px;margin-top:10px;font-size:12.5px;color:var(--mut)}.sbc .sub b{display:block;color:var(--ink);font:600 14px var(--fb)}
.sbsplit{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:12px}
.sbt{width:100%;border-collapse:collapse;font-size:13px}.sbt th{font:600 11px var(--fb);letter-spacing:.05em;text-transform:uppercase;color:var(--mut);text-align:left;padding:0 6px 6px}
.sbt td{padding:7px 6px;border-top:1px solid var(--line)}.sbt td.n,.sbt th.n{text-align:right;font-family:var(--fm);white-space:nowrap}.sbt .neg{color:var(--bad)}
.cmp{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:6px 16px;margin-bottom:12px}
.cmp details{border-top:1px solid var(--line)}.cmp details:first-of-type{border-top:0}
.cmp summary{display:grid;grid-template-columns:1fr auto auto auto;gap:14px;align-items:center;padding:11px 0;cursor:pointer;list-style:none}.cmp summary::-webkit-details-marker{display:none}
.cmp summary b{font:600 14px var(--fb)}.cmp summary span{font-size:12.5px;color:var(--mut);white-space:nowrap}
.cmr{display:grid;grid-template-columns:minmax(180px,1.4fr) auto minmax(160px,1.6fr) auto;gap:12px;align-items:center;padding:8px 0 8px 12px;border-top:1px dashed var(--line);font-size:13px}
.cmr small{display:block;color:var(--mut);font-size:11.5px}
.gd{display:flex;gap:4px}.gd i{width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font:700 10.5px var(--fb);font-style:normal;background:var(--surface2);color:var(--faint)}
.gd i.ok{background:color-mix(in srgb,var(--ok) 18%,transparent);color:var(--ok)}.gd i.stop{background:color-mix(in srgb,var(--bad) 16%,transparent);color:var(--bad);outline:2px solid color-mix(in srgb,var(--bad) 40%,transparent)}
.cmr .n{text-align:right;font-family:var(--fm);white-space:nowrap}
.sbload{color:var(--mut);font-size:13px;padding:14px;background:var(--surface);border:1px dashed var(--line);border-radius:14px}
@media(max-width:900px){.sbp,.sbsplit{grid-template-columns:1fr}.cmr{grid-template-columns:1fr}.cmp summary{grid-template-columns:1fr auto}}
"""


def _m(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}" if abs(v) >= 100 else ("-" if v < 0 else "") + f"${abs(v):,.2f}"


def _tile(label, p, note=""):
    return (f'<div class="sbc"><h3>{e(label)}</h3><div class="big {"neg" if p["profit"] < 0 else "pos"}">{_m(p["profit"])}</div>'
            f'<div style="font-size:12.5px;color:var(--mut)">profit{note}</div><div class="sub"><span><b>{_m(p["revenue"])}</b>revenue</span>'
            f'<span><b>{_m(p["payout"])}</b>cost (paid to publishers)</span><span><b>{p["calls"]:,}</b>calls</span>'
            f'<span><b>{p["conv"]:,}</b>conversions</span><span><b>{p["clicks"]:,}</b>clicks</span></div></div>')


def scoreboard_html():
    import traffic
    b = scoreboard.board(max_age_min=60)
    per = b.get("periods", {})
    tiles = "".join(_tile(label, per[key]["ours"]) for key, label, _ in scoreboard.PERIODS if per.get(key, {}).get("ours"))
    other = " &middot; ".join(f'{e(label)}: <b>{_m(per[key]["other"]["revenue"])}</b> revenue, <b>{_m(per[key]["other"]["profit"])}</b> profit'
                              for key, label, _ in scoreboard.PERIODS if per.get(key, {}).get("other"))
    ours = [x for x in b.get("by_brand", []) if x["name"] != scoreboard.OTHER]
    srcs = traffic.sources(b)
    trs = "".join(f'<tr{" title=" + chr(34) + e(x["flag"]) + chr(34) if x["flag"] else ""}><td>{e(x["name"])}{" <span class=" + chr(34) + "chip2 warn" + chr(34) + ">impressions?</span>" if x["flag"] else ""}</td>'
                  f'<td class="n">{x["clicks"]:,}</td><td class="n">{x.get("conv", 0):,}</td><td class="n">{_m(x["revenue"])}</td><td class="n">{_m(x["payout"])}</td>'
                  f'<td class="n{" neg" if x["profit"] < 0 else ""}">{_m(x["profit"])}</td><td class="n">${x["rpc"]:.4f}</td><td class="n">${x["cpc"]:.4f}</td><td class="n">{x["calls"]:,}</td></tr>'
                  for x in srcs[:12])
    brand_rows = "".join(f'<tr><td>{e(x["name"])}</td><td class="n">{_m(x["revenue"])}</td><td class="n{" neg" if x["profit"] < 0 else ""}">{_m(x["profit"])}</td>'
                         f'<td class="n">{x["calls"]:,}</td><td class="n">{x["clicks"]:,}</td></tr>' for x in ours[:12])
    d = traffic.daily()
    qs = "".join(f'<tr><td>{e(r["day"][5:])}</td><td class="n">{r["clicks"]:,}</td><td class="n">{_m(r["revenue"])}</td><td class="n">${r["per_click"]:.4f}</td></tr>'
                 for r in d.get("qs", {}).get("rows", [])[:14])
    errs = "".join(f'<p class="note2">{e(x)}</p>' for x in b.get("errors", []))
    return (f'<div class="sbh"><h2>Scoreboard: our brands</h2><span>What our brands are putting on the board, from Everflow and Ringba, each call counted once. '
            f'Updated {e((b.get("made") or "")[5:16])}.</span><button class="btn" type="button" id="sbref">Refresh</button></div>{errs}'
            f'<div class="sbp">{tiles}</div>'
            f'<p class="note2" style="margin:10px 0 0">Not included above: Ryan&#39;s call-transfer business (other Ringba campaigns, mostly Mighty Knights). {other}.</p>'
            f'<div class="sbsplit"><div class="sbc"><h3>Our brands, last 30 days</h3><table class="sbt"><thead><tr><th>Brand</th><th class="n">Revenue</th><th class="n">Profit</th>'
            f'<th class="n">Calls</th><th class="n">Clicks</th></tr></thead><tbody>{brand_rows or "<tr><td colspan=5 class=mut>Nothing yet</td></tr>"}</tbody></table></div>'
            f'<div class="sbc"><h3>QuinStreet bid log</h3><p style="margin:0 0 8px;font-size:12.5px;color:var(--mut)">Revenue per click per day on the QuinStreet click offers '
            f'({e(", ".join(d.get("qs", {}).get("offers", [])) or "none found")}). Expected back to $3 to $4 per real click; escalate under $1.</p>'
            f'<table class="sbt"><thead><tr><th>Day</th><th class="n">Clicks</th><th class="n">Revenue</th><th class="n">Per click</th></tr></thead><tbody>{qs}</tbody></table></div></div>'
            f'<div class="sbc" style="margin-top:12px"><h3>Cost and revenue per click by source, last 30 days</h3>'
            f'<p style="margin:0 0 8px;font-size:12.5px;color:var(--mut)">A "click" here is an Everflow tracking-link hit. What it means for each campaign (quote started, form completed, '
            f'page exit) is set under Campaigns by brand. Sources marked impressions? log huge click counts with almost no conversions: treat those as impressions.</p>'
            f'<div style="overflow-x:auto"><table class="sbt"><thead><tr><th>Source</th><th class="n">Clicks</th><th class="n">Conversions</th><th class="n">Revenue</th><th class="n">Cost</th>'
            f'<th class="n">Profit</th><th class="n">Revenue / click</th><th class="n">Cost / click</th><th class="n">Calls</th></tr></thead><tbody>{trs}</tbody></table></div></div>'
            f'<p style="margin:10px 0 0;font-size:12.5px"><a href="/golive">Daily clicks and calls per publisher</a> &middot; <a href="/leads">Lead cost vs sale price (roofing, legal)</a></p>')


def _defopts(cur):
    import traffic
    return ('<option value="">Not set yet</option>' if not cur else "") + "".join(
        f'<option value="{k}"{" selected" if k == cur else ""}>{e(v)}</option>' for k, v in traffic.CLICK_MEANINGS.items())


def campaigns_html():
    import traffic
    defs = traffic.definitions()
    c = scoreboard.campaigns()
    names = dict(scoreboard.GATES)
    out = ""
    for br in c.get("brands", []):
        rows = ""
        for x in br["campaigns"]:
            dots = "".join(f'<i class="{"ok" if x["gates"][k] else ("stop" if x["next"] == k else "")}" title="{e(lab)}">{i + 1}</i>' for i, (k, lab) in enumerate(scoreboard.GATES))
            nxt = "Earning" if x["next"] is None else f'{names[x["next"]]}: {x["next_detail"]}'
            rows += (f'<div class="cmr"><div><b>{e(x["name"])}</b><small>Everflow offer {e(x["offer_id"])} &middot; {"clicks" if x.get("kind") == "clicks" else "calls"}'
                     f'{(" &middot; " + e(x["url"])) if x["url"] else ""}</small></div><div class="gd">{dots}</div><div>{e(nxt)}'
                     f'<small>{x["clicks7"]:,} clicks in 7 days &middot; {x["conv30"]:,} conversions in 30 days</small><label style="display:block;font-size:11.5px;margin-top:4px">A click means: <select data-clickdef="{e(x["offer_id"])}" style="height:26px;font-size:11.5px">{_defopts(defs.get(x["offer_id"], {}).get("meaning", ""))}</select></label></div><div class="n">{_m(x["revenue30"])}<small>30 days</small></div></div>')
        if not rows:
            rows = '<div class="cmr"><div class="mut">No campaign set up in Everflow yet.</div></div>'
        out += (f'<details><summary><b>{e(br["brand"])}</b><span>{len(br["campaigns"])} campaign{"" if len(br["campaigns"]) == 1 else "s"} &middot; {br["live"]} earning</span>'
                f'<span>{br["planned"]} in the Campaign Tracker</span><span>{_m(br["revenue30"])} in 30 days</span></summary>{rows}</details>')
    legend = " &middot; ".join(f"{i + 1} {e(lab)}" for i, (_, lab) in enumerate(scoreboard.GATES))
    return (f'<div class="lane"><h3>Campaigns by brand</h3><p>Every campaign a brand runs, with its own gates: {legend}. Red is the step blocking it. '
            f'Open a brand to see its campaigns.</p><div class="cmp">{out}</div></div>')


def placeholder():
    """What the dashboard renders at once; the script swaps in the scoreboard and the campaign rollouts when they arrive."""
    return ('<div class="sbw" id="sbwrap"><div class="sbload">Loading the scoreboard from Everflow and Ringba...</div></div>'
            """<script>(function(){function load(fresh){var w=document.getElementById('sbwrap');
fetch('/api/scoreboard'+(fresh?'?fresh=1':'')).then(function(r){return r.json();}).then(function(j){
 if(!j.ok){w.innerHTML='<p class="note2">'+(j.error||'Scoreboard could not load')+'</p>';return;}
 w.innerHTML=j.scoreboard;var c=document.getElementById('cmpwrap');if(c)c.innerHTML=j.campaigns;
 var b=document.getElementById('sbref');if(b)b.onclick=function(){b.disabled=true;b.textContent='Refreshing...';load(true);};
 document.querySelectorAll('[data-clickdef]').forEach(function(sel){sel.onchange=function(){fetch('/api/clickdef',{method:'POST',body:JSON.stringify({offer_id:sel.getAttribute('data-clickdef'),meaning:sel.value})}).then(function(r){toast(r.ok?'Saved what a click means':'Could not save',r.ok);});};});
}).catch(function(){w.innerHTML='<p class="note2">Scoreboard could not load.</p>';});}
load(false);})();</script>""")
