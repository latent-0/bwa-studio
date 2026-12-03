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


def scoreboard_html():
    b = scoreboard.board(max_age_min=60)
    tiles = ""
    for key, label, _ in scoreboard.PERIODS:
        p = b.get("periods", {}).get(key)
        if not p:
            continue
        tiles += (f'<div class="sbc"><h3>{e(label)}</h3><div class="big {"neg" if p["profit"] < 0 else "pos"}">{_m(p["profit"])}</div>'
                  f'<div style="font-size:12.5px;color:var(--mut)">profit</div><div class="sub"><span><b>{_m(p["revenue"])}</b>revenue</span>'
                  f'<span><b>{_m(p["payout"])}</b>paid to publishers</span><span><b>{p["calls"]:,}</b>calls</span>'
                  f'<span><b>{p["conv"]:,}</b>conversions</span><span><b>{p["clicks"]:,}</b>clicks</span></div></div>')
    ours = [x for x in b.get("by_brand", []) if x["name"] != scoreboard.OTHER]
    other = next((x for x in b.get("by_brand", []) if x["name"] == scoreboard.OTHER), None)
    o_rev, o_pro = sum(x["revenue"] for x in ours), sum(x["profit"] for x in ours)

    def table(rows, first):
        trs = "".join(f'<tr><td>{e(x["name"])}</td><td class="n">{_m(x["revenue"])}</td><td class="n{" neg" if x["profit"] < 0 else ""}">{_m(x["profit"])}</td>'
                      f'<td class="n">{x["calls"]:,}</td><td class="n">{x["clicks"]:,}</td></tr>' for x in rows)
        return (f'<table class="sbt"><thead><tr><th>{first}</th><th class="n">Revenue</th><th class="n">Profit</th><th class="n">Calls</th><th class="n">Clicks</th></tr></thead>'
                f'<tbody>{trs or "<tr><td colspan=5 class=mut>Nothing yet</td></tr>"}</tbody></table>')
    split = (f'<div class="sbsplit"><div class="sbc"><h3>Last 30 days by brand</h3>'
             f'<p style="margin:0 0 8px;font-size:12.5px;color:var(--mut)">Our brands: <b style="color:var(--ink)">{_m(o_rev)}</b> revenue, <b style="color:var(--ink)">{_m(o_pro)}</b> profit.'
             + (f' Other campaigns (the existing call-transfer business): {_m(other["revenue"])} revenue, {_m(other["profit"])} profit.' if other else "")
             + f'</p>{table(ours[:10], "Brand")}</div>'
             f'<div class="sbc"><h3>Last 30 days by publisher</h3>{table(b.get("by_publisher", [])[:8], "Publisher")}</div></div>')
    errs = "".join(f'<p class="note2">{e(x)}</p>' for x in b.get("errors", []))
    return (f'<div class="sbh"><h2>Scoreboard</h2><span>What we are putting on the board, from Everflow and Ringba. Each call is counted once. '
            f'Updated {e((b.get("made") or "")[5:16])}.</span><button class="btn" type="button" id="sbref">Refresh</button></div>{errs}'
            f'<div class="sbp">{tiles}</div>{split}')


def campaigns_html():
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
                     f'<small>{x["clicks7"]:,} clicks in 7 days &middot; {x["conv30"]:,} conversions in 30 days</small></div><div class="n">{_m(x["revenue30"])}<small>30 days</small></div></div>')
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
}).catch(function(){w.innerHTML='<p class="note2">Scoreboard could not load.</p>';});}
load(false);})();</script>""")
