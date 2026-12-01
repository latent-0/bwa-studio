"""Tracking links page (/links): every publisher's tracking link, their go-live status, and the message to send them, ready to copy."""
import golive
import links
import ui
from ui import e, ico, shell

ui.CSS = ui.CSS + """
.lkintro{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin-bottom:18px;font-size:13.5px;line-height:1.6}
.lkintro ol{margin:6px 0 0;padding-left:20px}
.lkgrid{display:grid;gap:14px}
.lkc{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.lkc.live{border-color:color-mix(in srgb,var(--ok) 45%,var(--line))}.lkc.hold{border-color:color-mix(in srgb,var(--bad) 35%,var(--line))}
.lkh{display:flex;align-items:flex-start;gap:12px;flex-wrap:wrap}.lkh h3{margin:0;font:600 16px var(--fb)}.lkh small{display:block;color:var(--mut);font-size:12px;margin-top:2px}
.lkh .chip2{margin-left:auto}
.lkrow{display:flex;gap:8px;align-items:center;margin-top:12px;flex-wrap:wrap}
.lkurl{flex:1 1 320px;font:500 13px var(--fm);background:var(--surface2);border:1px solid var(--line);border-radius:9px;padding:9px 11px;overflow-x:auto;white-space:nowrap}
.lkmeta{font-size:12.5px;color:var(--mut);margin-top:10px;line-height:1.5}.lkmeta b{color:var(--ink)}
.lkmsg{width:100%;min-height:150px;margin-top:10px;font:13px/1.5 var(--fb);padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--ink);resize:vertical}
.lkwarn{margin-top:10px;padding:10px 12px;border-radius:10px;background:color-mix(in srgb,var(--bad) 9%,transparent);color:var(--bad);font-size:13px}
.lkmake{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.lkmake select{height:36px;min-width:200px;flex:1 1 200px}
details.lkd summary{cursor:pointer;font-size:13px;color:var(--accent);margin-top:10px}
"""


def links_page():
    rows, errors, made = links.rows()
    names = dict(golive.STEPS)
    cards = ""
    for i, r in enumerate(rows):
        live = r["blocker"] is None
        hold = r["blocker"] in ("signed", "page", "postback")
        chip = ('<span class="chip2 ok">Live</span>' if live else
                f'<span class="chip2 {"" if hold else "warn"}">Step {[k for k, _ in golive.STEPS].index(r["blocker"]) + 1} of 6: {e(names.get(r["blocker"], ""))}</span>')
        url = r.get("link") or ""
        msg = links.message(r)
        body = ""
        if url:
            body += (f'<div class="lkrow"><div class="lkurl" id="u{i}">{e(url)}</div>'
                     f'<button class="btn" type="button" data-copy="u{i}">{ico("copy")}Copy link</button>'
                     f'<a class="btn" href="{e(url)}" target="_blank" rel="noopener">{ico("ext")}Test click</a></div>')
        else:
            body += f'<div class="lkwarn"><b>No link yet.</b> {e(r.get("link_error") or "Everflow did not return a link.")}</div>'
        if hold:
            body += f'<div class="lkwarn"><b>Do not send yet.</b> {e(r["checks"][r["blocker"]]["detail"])}. Fix first: {e(r["action"])}</div>'
        body += (f'<div class="lkmeta"><b>Next:</b> {e(r["action"])}<br>{e(r["checks"]["click"]["detail"])} &middot; {e(r["checks"]["call"]["detail"])}'
                 f' &middot; Lands on <a href="{e(r["landing"])}" target="_blank" rel="noopener">{e(r["landing"])}</a></div>')
        if msg and url:
            body += (f'<details class="lkd"{" open" if not live and i < 3 else ""}><summary>Message to send {e(r["publisher"])}</summary>'
                     f'<textarea class="lkmsg" id="m{i}" aria-label="Message for {e(r["publisher"])}">{e(msg)}</textarea>'
                     f'<div class="lkrow"><button class="btn" type="button" data-copy="m{i}">{ico("copy")}Copy message</button>'
                     + (f'<a class="btn" href="/buyers#p-{e(r["partner_id"])}">Partner onboarding</a>' if r.get("partner_id") else "")
                     + '</div></details>')
        cards += (f'<article class="lkc{" live" if live else " hold" if hold else ""}"><div class="lkh"><div><h3>{e(r["publisher"])}</h3>'
                  f'<small>{e(r["brand"])} &middot; Offer {e(r["offer_id"])}: {e(r["offer"])}{(" &middot; Contact: " + e(r["contact"])) if r.get("contact") else ""}</small></div>{chip}</div>{body}</article>')
    if not cards:
        cards = '<div class="empty">No signed publishers found. Check Everflow on the Integrations page.</div>'
    errs = "".join(f'<p class="note2" style="margin-bottom:12px">{e(x)}</p>' for x in errors)
    try:
        affs, offs = links.affiliates(), links.offers()
    except Exception:
        affs, offs = {}, {}
    aopts = "".join(f'<option value="{aid}">{e(n)}</option>' for n, aid in sorted(affs.items(), key=lambda x: x[0].lower()))
    oopts = "".join(f'<option value="{oid}">{e(n)} ({oid})</option>' for oid, n in sorted(offs.items(), key=lambda x: x[1].lower()))
    body = (f'<div class="pagehead"><div><h1>Tracking links</h1><p>Every publisher\'s tracking link in one place, with where they are on the road to live and '
            f'the message to send them. Copy, paste into their thread, done.</p></div></div>{errs}'
            f'<div class="lkintro"><b>How to use this page</b><ol>'
            f'<li>Find the publisher. Red cards are not ready: fix the issue shown first.</li>'
            f'<li>Open "Message to send", check it, and copy it into their Telegram, email or Slack thread. It already has their link and the test-call steps.</li>'
            f'<li>When they do the test call, watch their card on the <a href="/golive">Publisher go-live</a> board move to Live.</li></ol></div>'
            f'<div class="lkgrid">{cards}</div>'
            f'<section class="lkc" style="margin-top:18px"><h3 style="margin:0 0 4px;font:600 16px var(--fb)">Make a link for another publisher or offer</h3>'
            f'<p class="mut" style="margin:0 0 10px;font-size:13px">The publisher must already have access to the offer in Everflow.</p>'
            f'<div class="lkmake"><select id="lka" aria-label="Publisher">{aopts}</select><select id="lko" aria-label="Offer">{oopts}</select>'
            f'<button class="btn primary" id="lkgo" type="button">Make link</button></div><div class="lkrow" id="lkout" hidden><div class="lkurl" id="lknew"></div>'
            f'<button class="btn" type="button" data-copy="lknew">{ico("copy")}Copy link</button></div></section>'
            f'<p class="pbnote">Status checked from Everflow, Ringba and the landing pages at {e(made[5:16])}. Links come from Everflow and never change once made.</p>')
    js = """<script>(function(){
function copy(id){var el=document.getElementById(id);var t=el.value!==undefined&&el.tagName==='TEXTAREA'?el.value:el.textContent;
 (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){toast('Copied',true)},function(){var r=document.createRange();r.selectNodeContents(el);var s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');toast('Copied',true)});}
document.addEventListener('click',function(ev){var b=ev.target.closest('[data-copy]');if(b){copy(b.getAttribute('data-copy'));}});
var go=document.getElementById('lkgo');if(go){go.onclick=function(){go.disabled=true;post('/api/links/make',{affiliate:document.getElementById('lka').value,offer:document.getElementById('lko').value}).then(function(r){go.disabled=false;
 if(r.ok&&r.j.url){document.getElementById('lknew').textContent=r.j.url;document.getElementById('lkout').hidden=false;toast('Link ready',true);}else{toast((r.j&&r.j.error)||'Could not make the link',false);}},function(){go.disabled=false;toast('Could not make the link',false);});};}
})();</script>"""
    return shell("Tracking links", body, "links", "<b>Tracking links</b>", js)
