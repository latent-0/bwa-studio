"""Dashboard overview: the visual flow of where we are, then each person's actions (the viewer's own on top)."""
import auth
import overview
import ui
from ui import e, ico

ui.CSS = ui.CSS + """
.ovw{margin-bottom:22px}
.ovhead{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 10px}.ovhead h2{margin:0;font:600 19px var(--fd)}.ovhead span{color:var(--mut);font-size:12.5px}
.lane{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:12px}
.lane h3{margin:0;font:600 14.5px var(--fb)}.lane p{margin:2px 0 10px;color:var(--mut);font-size:12.5px}
.flow{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(140px,1fr);gap:0;overflow-x:auto;padding-bottom:4px}
.fst{position:relative;padding:10px 18px 10px 22px;background:var(--surface2);min-height:92px;clip-path:polygon(0 0,calc(100% - 12px) 0,100% 50%,calc(100% - 12px) 100%,0 100%,12px 50%)}
.fst:first-child{clip-path:polygon(0 0,calc(100% - 12px) 0,100% 50%,calc(100% - 12px) 100%,0 100%);padding-left:14px;border-radius:10px 0 0 10px}
.fst:last-child{clip-path:polygon(0 0,100% 0,100% 100%,0 100%,12px 50%);border-radius:0 10px 10px 0}
.fst+.fst{margin-left:-6px}
.fst b{display:flex;align-items:center;gap:7px;font:600 12.5px var(--fb)}.fst b i{font-style:normal;min-width:22px;height:22px;border-radius:11px;display:inline-grid;place-items:center;padding:0 6px;background:var(--surface);font:700 11.5px var(--fb);color:var(--mut)}
.fst.has b i{background:var(--accent);color:#fff}.fst.end.has{background:color-mix(in srgb,var(--ok) 16%,var(--surface2))}.fst.end.has b i{background:var(--ok)}
.fst ul{list-style:none;margin:6px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:4px}.fst li{font-size:11.5px;background:var(--surface);border-radius:9px;padding:2px 8px;color:var(--ink);line-height:1.35}
.fst .none{font-size:11.5px;color:var(--faint);margin-top:6px}
.qmine{background:var(--surface);border:2px solid var(--accent);border-radius:14px;padding:16px 18px;margin:18px 0 14px}
.qgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.qcard{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.qh{display:flex;align-items:baseline;gap:8px;margin-bottom:8px}.qh h3{margin:0;font:600 15px var(--fb)}.qh span{color:var(--mut);font-size:12px}.qh em{margin-left:auto;font-style:normal;font:700 12px var(--fb);background:var(--surface2);border-radius:999px;padding:2px 9px}
.qmine .qh h3{font-size:17px}.qmine .qh em{background:var(--accent);color:#fff}
.qi{display:grid;grid-template-columns:22px 1fr auto;gap:10px;align-items:start;padding:9px 0;border-top:1px solid var(--line)}
.qi input{margin-top:3px;width:17px;height:17px;accent-color:var(--ok)}.qi .auto{width:17px;height:17px;margin-top:3px;border-radius:50%;border:2px dashed var(--faint)}
.qi b{display:block;font:600 13.5px var(--fb);line-height:1.35}.qi small{display:block;color:var(--mut);font-size:12px;line-height:1.4;margin-top:2px}
.qi .due{font:600 11px var(--fb);color:var(--mut);white-space:nowrap}.qi .due.auto{border:0;color:var(--accent)}
.qi a.go{font-size:12px}.qi small.shr{color:var(--accent);font-weight:500}
.qempty{color:var(--faint);font-size:12.5px;padding:8px 0}
.qn{font-size:12.5px;margin-top:6px;padding:6px 9px;border-radius:9px;background:var(--surface2);line-height:1.45}.qn b{font-weight:600}
.qd{display:inline-block;font:700 10.5px var(--fb);letter-spacing:.04em;text-transform:uppercase;padding:1px 7px;border-radius:999px;margin-right:6px;background:var(--surface);color:var(--mut)}
.qd.approved,.qd.done{background:color-mix(in srgb,var(--ok) 18%,transparent);color:var(--ok)}.qd.declined{background:color-mix(in srgb,var(--bad) 15%,transparent);color:var(--bad)}
details.qhow{margin-top:5px}details.qhow summary{cursor:pointer;font:600 12px var(--fb);color:var(--ink);list-style:none}details.qhow summary::-webkit-details-marker{display:none}
details.qhow summary:before{content:"\\25B8  ";color:var(--accent)}details.qhow[open] summary:before{content:"\\25BE  "}
details.qhow ol{margin:5px 0 2px;padding-left:20px;font-size:12.5px;line-height:1.5;color:var(--ink)}
details.qr{margin-top:6px}details.qr summary{cursor:pointer;font-size:12px;color:var(--accent);list-style:none}details.qr summary::-webkit-details-marker{display:none}
details.qr textarea{width:100%;margin-top:6px;font:13px/1.45 var(--fb);padding:8px 10px;border-radius:9px}.qrb{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}.qrb .btn{height:30px;padding:0 11px;font-size:12px}
.qadd{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}.qadd select,.qadd input{height:34px}.qadd input[name=t]{flex:1 1 220px}.qadd input[name=d]{width:110px}
.qdone{font-size:12px;color:var(--mut);margin-top:10px;line-height:1.6}
@media(max-width:700px){.flow{grid-auto-columns:minmax(150px,70vw)}}
"""


def _lane(title, sub, stages):
    cells = ""
    for i, s in enumerate(stages):
        n = len(s["items"])
        chips = "".join(f"<li>{e(x)}</li>" for x in s["items"][:8]) + (f"<li>+{n - 8} more</li>" if n > 8 else "")
        cells += (f'<div class="fst{" has" if n else ""}{" end" if i == len(stages) - 1 else ""}"><b><i>{n}</i>{e(s["label"])}</b>'
                  + (f"<ul>{chips}</ul>" if n else '<div class="none">None here</div>') + "</div>")
    return f'<div class="lane"><h3>{e(title)}</h3><p>{e(sub)}</p><div class="flow">{cells}</div></div>'


def _item(x):
    if x.get("auto"):
        box = '<span class="auto" title="Clears by itself when the systems show it done"></span>'
        right = f'<a class="go" href="{e(x["link"])}">Open</a>' if x.get("link") else ""
    else:
        box = f'<input type="checkbox" data-done="{e(x["id"])}" aria-label="Mark done: {e(x["title"])}">'
        right = f'<span class="due">{e(x["due"])}</span>' if x.get("due") else ""
    shared = (f'<small class="shr">Shared with {e(", ".join(NAMES.get(o, o) for o in x["owners"]))}: whoever gets to it first finishes it</small>'
              if len(x.get("owners") or []) > 1 else "")
    thread = "".join(f'<div class="qn"><span class="qd {e(n.get("decision", "note"))}">{e(overview.DECISIONS.get(n.get("decision"), "Note"))}</span>'
                     f'<b>{e(n.get("who", ""))}</b> <span class="mut">{e((n.get("ts") or "")[5:16])}</span>{(": " + e(n["text"])) if n.get("text") else ""}</div>'
                     for n in x.get("notes", []))
    steps = x.get("how") or []
    howto = (f'<details class="qhow"><summary>How to do it ({len(steps)} step{"s" if len(steps) != 1 else ""})</summary><ol>'
             + "".join(f"<li>{e(t)}</li>" for t in steps) + "</ol></details>") if steps else ""
    form = (f'<details class="qr"><summary>Reply or decide</summary><textarea rows="2" placeholder="Type your decision, approval or note" aria-label="Reply to {e(x["title"])}"></textarea>'
            f'<div class="qrb"><button class="btn primary" type="button" data-reply="{e(x["id"])}" data-dec="approved">Approve</button>'
            f'<button class="btn" type="button" data-reply="{e(x["id"])}" data-dec="declined">Not approved</button>'
            + ("" if x.get("auto") else f'<button class="btn" type="button" data-reply="{e(x["id"])}" data-dec="done">Done</button>')
            + f'<button class="btn" type="button" data-reply="{e(x["id"])}" data-dec="note">Add note</button></div></details>')
    return (f'<div class="qi">{box}<div><b>{e(x["title"])}</b>{f"<small>{e(x["detail"])}</small>" if x.get("detail") else ""}{howto}{shared}{thread}{form}</div>{right}</div>')


NAMES = {}


def section():
    try:
        d = overview.build(auth.who() or "")
        NAMES.update({k: v["name"] for k, v in d["people"].items()})
    except Exception as ex:
        return f'<p class="note2">Overview could not load: {e(str(ex)[:160])}</p>'
    lanes = "".join(_lane(t, s, st) for t, s, st in d["lanes"][:1]) +         '<div id="cmpwrap"><div class="sbload">Loading campaigns by brand...</div></div>' + "".join(_lane(t, s, st) for t, s, st in d["lanes"][1:])
    mine, others = "", ""
    for k in d["order"]:
        p, items = d["people"][k], d["queue"].get(k, [])
        body = "".join(_item(x) for x in items) or '<div class="qempty">Nothing waiting. Nice.</div>'
        card = f'<div class="qh"><h3>{e(p["name"])}</h3><span>{e(p["role"])}</span><em>{len(items)}</em></div>{body}'
        if k == d["me"]:
            mine = f'<section class="qmine" aria-label="Your actions"><p class="bysec" style="margin:0 0 6px">Your actions</p>{card}</section>'
        else:
            others += f'<section class="qcard">{card}</section>'
    opts = "".join(f'<option value="{k}">{e(v["name"])}</option>' for k, v in d["people"].items()) + \
        '<option value="shared">Ravi + Ryan + Jeff (shared)</option>'
    done = "".join(f'<div>&#10003; {e(x["title"])}{(" &middot; <b>" + e(x["decision"]) + "</b>") if x.get("decision") else ""}'
                   f'{(": " + e(x["notes"][-1]["text"][:160])) if x.get("notes") and x["notes"][-1].get("text") else ""} <span>({e(x.get("done_by") or d["people"].get(x["owner"], {}).get("name", ""))}, {e((x.get("done_at") or "")[5:16])})</span> '
                   f'<a href="#" data-undo="{e(x["id"])}">undo</a></div>' for x in d["done"])
    total = sum(len(v) for v in d["queue"].values())
    return (f'<div class="ovw"><div class="ovhead"><h2>Where we are</h2><span>Live from Everflow, Ringba, the sites and Partner onboarding. Updated {e(d["made"][5:16])}.</span></div>'
            f'{lanes}{mine}'
            f'<div class="ovhead" style="margin-top:16px"><h2>Who does what</h2><span>{total} open actions. Dashed circles clear themselves when the step is done; '
            f'tick the others when you finish them.</span></div><div class="qgrid">{others}</div>'
            f'<form class="qadd" id="qadd"><select name="o" aria-label="Owner">{opts}</select><input name="t" placeholder="Add an action" aria-label="Action">'
            f'<input name="d" placeholder="Due (e.g. Fri 4 Dec)" aria-label="Due"><button class="btn" type="submit">{ico("check")}Add</button></form>'
            + (f'<div class="qdone"><b>Recently done</b>{done}</div>' if done else "") + "</div>"
            + """<script>(function(){
document.querySelectorAll('[data-done]').forEach(function(c){c.onchange=function(){c.disabled=true;post('/api/overview/done',{id:c.getAttribute('data-done'),done:true}).then(function(r){if(r.ok){toast('Done',true);setTimeout(function(){location.reload()},500);}else{toast(r.j.error||'Could not save',false);c.disabled=false;c.checked=false;}});};});
document.querySelectorAll('[data-reply]').forEach(function(b){b.onclick=function(){var t=b.closest('details').querySelector('textarea');
 b.disabled=true;post('/api/overview/reply',{id:b.getAttribute('data-reply'),decision:b.getAttribute('data-dec'),text:t.value}).then(function(r){
 if(r.ok){toast('Saved',true);setTimeout(function(){location.reload()},500);}else{toast(r.j.error||'Could not save',false);b.disabled=false;}});};});
document.querySelectorAll('[data-undo]').forEach(function(a){a.onclick=function(ev){ev.preventDefault();post('/api/overview/done',{id:a.getAttribute('data-undo'),done:false}).then(function(){location.reload()});};});
var f=document.getElementById('qadd');if(f){f.onsubmit=function(ev){ev.preventDefault();post('/api/overview/add',{owner:f.o.value,title:f.t.value,due:f.d.value}).then(function(r){if(r.ok){location.reload();}else{toast(r.j.error||'Could not add',false);}});};}
})();</script>""")
