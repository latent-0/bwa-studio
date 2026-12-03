"""Daily clicks and calls per supply partner (on the Supply partners page) and the lead economics page (/leads)."""
import traffic
import ui
from ui import e, ico, shell

ui.CSS = ui.CSS + """
.dtw{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:18px}
.dtw h2{margin:0 0 4px;font:600 17px var(--fd)}.dtw>p{margin:0 0 10px;color:var(--mut);font-size:12.5px}
.dtt{width:100%;border-collapse:collapse;font-size:12.5px}.dtt th{font:600 10.5px var(--fb);letter-spacing:.04em;text-transform:uppercase;color:var(--mut);padding:0 4px 6px;text-align:right;white-space:nowrap}
.dtt th:first-child,.dtt td:first-child{text-align:left}.dtt td{padding:7px 4px;border-top:1px solid var(--line);text-align:right;font-family:var(--fm);white-space:nowrap}
.dtt td:first-child{font-family:var(--fb);white-space:normal;min-width:150px}.dtt td small{display:block;color:var(--mut);font:11px var(--fb)}
.dtt td.z{color:var(--faint)}.dtt td.c b{color:var(--ok)}.dtt tr.signed td:first-child b{color:var(--ink)}
.lew{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.lec{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.lec h3{margin:0 0 8px;font:600 15px var(--fb)}.lek{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px}.lek div{background:var(--surface2);border-radius:10px;padding:8px 10px}
.lek b{display:block;font:600 18px var(--fd)}.lek span{font-size:11.5px;color:var(--mut)}.lec .warn{color:var(--bad);font-weight:600}
.lef{display:grid;grid-template-columns:repeat(5,minmax(0,1fr)) auto;gap:6px;margin-top:8px}.lef input{height:32px;min-width:0}
@media(max-width:900px){.lew{grid-template-columns:1fr}.lef{grid-template-columns:repeat(2,1fr)}}
"""


def daily_html():
    d = traffic.daily()
    days = d.get("days", [])
    head = "".join(f"<th>{x[8:]}/{x[5:7]}</th>" for x in days)
    rows = ""
    for p in d.get("publishers", []):
        cells = ""
        for x in days:
            v = p["days"].get(x, {})
            c, k = v.get("clicks", 0), v.get("calls", 0)
            cells += f'<td class="{"z" if not (c or k) else ("c" if k else "")}">{c:,}' + (f'<small>{k} call{"s" if k != 1 else ""}</small>' if k else "") + "</td>"
        first = f'first traffic {p["first"][8:]}/{p["first"][5:7]}' if p["first"] else "no traffic yet"
        rows += (f'<tr class="{"signed" if p["publisher"] in traffic.SIGNED else ""}"><td><b>{e(p["publisher"])}</b><small>{first} &middot; {p["clicks14"]:,} clicks, '
                 f'{p["calls14"]} calls in {len(days)} days</small></td>{cells}</tr>')
    err = f'<p class="note2">{e(d["error"])}</p>' if d.get("error") else ""
    return (f'<section class="dtw"><h2>Daily clicks and calls per publisher</h2><p>Last {len(days)} days. Each cell is clicks from Everflow; calls below them come from Ringba, '
            f'credited to the publisher by the Everflow source ID on each call. The four signed publishers come first. Updated {e((d.get("made") or "")[5:16])}.</p>{err}'
            f'<div style="overflow-x:auto"><table class="dtt"><thead><tr><th>Publisher</th>{head}</tr></thead><tbody>{rows}</tbody></table></div></section>')


def leads_page():
    cards = ""
    for v in traffic.lead_summary():
        warn = ('<p class="warn">Spend cap reached: pause this campaign.</p>' if v["over_cap"] else
                ('<p class="warn">Over 80% of the spend cap.</p>' if v["near_cap"] else ""))
        rows = "".join(f'<tr><td>{e(r["day"])}</td><td class="n">${r["spend"]:,.2f}</td><td class="n">{r["leads"]}</td><td class="n">{r["sold"]}</td>'
                       f'<td class="n">${r["revenue"]:,.2f}</td><td class="n">{("$" + format(r["spend"] / r["leads"], ",.2f")) if r["leads"] else "-"}</td></tr>' for r in v["rows"])
        cards += (f'<section class="lec"><h3>{e(v["label"])}</h3>{warn}<div class="lek"><div><b>${v["spend"]:,.0f}</b><span>spend this month (cap ${v["cap"]:,.0f})</span></div>'
                  f'<div><b>{("$" + format(v["cpl"], ",.2f")) if v["leads"] else "-"}</b><span>cost per lead (target ${v["target_cost"]:,.0f})</span></div>'
                  f'<div><b class="{"" if v["margin"] >= 0 else "warn"}">${v["margin"]:,.0f}</b><span>margin: {v["sold"]} sold of {v["leads"]} leads, sale price ${v["price"]:,.0f}</span></div></div>'
                  f'<table class="sbt"><thead><tr><th>Day</th><th class="n">Spend</th><th class="n">Leads</th><th class="n">Sold</th><th class="n">Revenue</th><th class="n">Cost / lead</th></tr></thead>'
                  f'<tbody>{rows or "<tr><td colspan=6 class=mut>No days entered yet</td></tr>"}</tbody></table>'
                  f'<p style="margin:12px 0 4px;font-size:12.5px;color:var(--mut)">Add a day (re-entering a date replaces it):</p>'
                  f'<form class="lef" data-v="{v["vertical"]}"><input name="day" type="date" aria-label="Day"><input name="spend" placeholder="Spend $" inputmode="decimal" aria-label="Spend">'
                  f'<input name="leads" placeholder="Leads" inputmode="numeric" aria-label="Leads"><input name="sold" placeholder="Sold" inputmode="numeric" aria-label="Sold">'
                  f'<input name="revenue" placeholder="Revenue $" inputmode="decimal" aria-label="Revenue"><button class="btn" type="submit">Add</button></form>'
                  f'<form class="lef" data-cap="{v["vertical"]}" style="grid-template-columns:repeat(3,minmax(0,1fr)) auto"><input name="cap" placeholder="Monthly cap $" value="{v["cap"] or ""}" aria-label="Monthly spend cap">'
                  f'<input name="target_cost" placeholder="Target cost / lead $" value="{v["target_cost"] or ""}" aria-label="Target cost per lead">'
                  f'<input name="price" placeholder="Sale price $" value="{v["price"] or ""}" aria-label="Sale price"><button class="btn" type="submit">Save cap</button></form></section>')
    body = (f'<div class="pagehead"><div><h1>Lead economics</h1><p>Cost per lead against the sale price for the lead verticals, with a monthly spend cap. '
            f'Roofing media buying stays paused until a buyer orders; legal is the next lead vertical. The media buyer enters each day.</p></div></div>'
            f'<div class="lew">{cards}</div>')
    js = """<script>(function(){function send(u,b){return fetch(u,{method:'POST',body:JSON.stringify(b)}).then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j};});});}
document.querySelectorAll('form[data-v]').forEach(function(f){f.onsubmit=function(ev){ev.preventDefault();send('/api/leads/day',{vertical:f.getAttribute('data-v'),day:f.day.value,spend:f.spend.value,leads:f.leads.value,sold:f.sold.value,revenue:f.revenue.value}).then(function(x){if(x.ok){location.reload();}else{toast(x.j.error||'Could not save',false);}});};});
document.querySelectorAll('form[data-cap]').forEach(function(f){f.onsubmit=function(ev){ev.preventDefault();send('/api/leads/cap',{vertical:f.getAttribute('data-cap'),cap:f.cap.value,target_cost:f.target_cost.value,price:f.price.value}).then(function(x){if(x.ok){toast('Saved',true);setTimeout(function(){location.reload();},400);}else{toast(x.j.error||'Could not save',false);}});};});
})();</script>"""
    return shell("Lead economics", body, "leads", "<b>Lead economics</b>", js)
