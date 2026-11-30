"""Monetisation pages (action item 11): extra ways to earn from visitors who do not call.

1. /quote: the white-label "See my quote" flow. Three short questions in the brand's look (what cover, ZIP, age), then the result:
   - life and final expense: live QuinStreet quote listings (NextInsure widget, publisher src 715769, the same ID US Saving Center's term-life
     page uses). Each listing click pays us; the Everflow click ID rides along as trn_id so QuinStreet's payouts can be matched to the click.
   - health, auto, home: a "your quote is ready" screen with the call button, because QuinStreet's listings under 715769 only cover life
     (tested 30 Nov 2026: other inventory types fall back to life). Swap in a click buyer here when one is signed.
   The call number (Ringba pool) stays on every step: calls are the first conversion for every brand.
2. /tips: add-on tips content for the brand's cover types, each tip ending in "See my quotes" and the call button.

Pages are written into each built site folder by build_sites.py (write_pages), next to the legal pages, and use the site's own footer."""
import html
import json
import re

e = html.escape

LISTING = {"life": "generic-life-incontent", "final": "generic-life-incontent"}
LABEL = {"life": "Life insurance", "final": "Final expense", "health": "Health insurance", "auto": "Auto insurance", "home": "Home insurance"}
BLURB = {"life": "Protect the people who count on you", "final": "Cover final costs so family is not left with the bill",
         "health": "Coverage for doctor visits and prescriptions", "auto": "Compare car insurance rates", "home": "Protect your home and belongings"}
PRODUCTS = {
    "patriot-insurance": ["life", "auto", "home", "health"],
    "christian-insurance": ["life", "health", "auto", "home"],
    "final-expense-store": ["final"],
    "senior-s-guide": ["final", "health"],
    "aca-doctor": ["health"],
    "prime-health-clinic": ["health"],
    "home-savers": ["auto", "home"],
}
QS_SRC = "715769"

TIPS = {
    "life": [("Work out how much cover you need", "A common starting point is enough to replace several years of income and clear large debts such as a mortgage. An insurance agent can help you test the number against your own budget."),
             ("Term or whole life", "Term life covers a set number of years and usually costs less. Whole life lasts your lifetime and builds cash value, at a higher price. Many families start with term."),
             ("Buy sooner rather than later", "Prices are based partly on age and health, so the same policy often costs more each year you wait."),
             ("Be accurate on the application", "Answer health and lifestyle questions honestly. Wrong answers can delay a claim or cancel the policy."),
             ("Review your cover after big life events", "Marriage, a new baby or a new home are good moments to check that your cover and beneficiaries are still right.")],
    "final": [("Know what final expenses cost", "Funerals, burial or cremation and small debts can add up quickly. A final expense policy is sized to cover those costs."),
              ("Look for simple applications", "Many final expense plans ask a few health questions instead of a medical exam. Check what the plan asks before you apply."),
              ("Check when full cover starts", "Some plans pay the full amount from day one, others phase it in over the first years. Ask an agent which applies to you."),
              ("Lock in a price that fits your budget", "Pick a monthly amount you can keep paying. Premiums on many plans stay the same for life."),
              ("Tell your family about the policy", "Make sure your beneficiary knows the policy exists and where to find it.")],
    "health": [("Check the enrollment dates", "Most plans can only be bought during open enrollment, unless you have a qualifying life event such as moving or losing other cover."),
               ("See if you qualify for savings", "Depending on income and household size, you may pay less each month for a marketplace plan. An agent can check for you."),
               ("Compare more than the monthly price", "Look at the deductible, copays and the out-of-pocket maximum, not only the premium."),
               ("Check your doctors and medicines", "Make sure your doctors are in the plan's network and your prescriptions are covered."),
               ("Keep your information up to date", "Report changes in income or household so your cover and costs stay correct.")],
    "auto": [("Compare quotes every year", "Prices change, and the insurer that was cheapest last year may not be this year."),
             ("Ask about discounts", "Bundling home and auto, a clean driving record, safety features and paying in full can all lower the price."),
             ("Pick a deductible you can afford", "A higher deductible lowers the premium, but you pay more if you claim."),
             ("Do not buy less than your state requires", "Every state sets minimum liability limits. Many drivers choose more than the minimum for better protection."),
             ("Keep your record clean", "Tickets and accidents usually raise rates for several years.")],
    "home": [("Insure the cost to rebuild", "Cover should match what it would cost to rebuild your home, which can differ from its market value."),
             ("Check what is not covered", "Floods and earthquakes are usually excluded from standard policies and need separate cover."),
             ("Make a home inventory", "Photos or a video of your belongings make a claim much easier."),
             ("Bundle with auto", "Many insurers lower the price when home and auto are on one account."),
             ("Small upgrades can lower your price", "Smoke detectors, deadbolts and a newer roof can earn discounts with some insurers.")],
}

# ZIP3 ranges to state codes for the listing widget (checked in order; first match wins)
ZIP3 = [("VA", 201, 201), ("MA", 55, 55), ("AL", 350, 369), ("AK", 995, 999), ("AZ", 850, 865), ("AR", 716, 729), ("CA", 900, 961), ("CO", 800, 816),
        ("CT", 60, 69), ("DE", 197, 199), ("DC", 200, 205), ("FL", 320, 349), ("GA", 300, 319), ("GA", 398, 399), ("HI", 967, 968), ("ID", 832, 838),
        ("IL", 600, 629), ("IN", 460, 479), ("IA", 500, 528), ("KS", 660, 679), ("KY", 400, 427), ("LA", 700, 714), ("ME", 39, 49), ("MD", 206, 219),
        ("MA", 10, 27), ("MI", 480, 499), ("MN", 550, 567), ("MS", 386, 397), ("MO", 630, 658), ("MT", 590, 599), ("NE", 680, 693), ("NV", 889, 898),
        ("NH", 30, 38), ("NJ", 70, 89), ("NM", 870, 884), ("NY", 5, 5), ("NY", 100, 149), ("NC", 270, 289), ("ND", 580, 588), ("OH", 430, 459),
        ("OK", 730, 749), ("OR", 970, 979), ("PA", 150, 196), ("RI", 28, 29), ("SC", 290, 299), ("SD", 570, 577), ("TN", 370, 385), ("TX", 750, 799),
        ("TX", 885, 885), ("UT", 840, 847), ("VT", 50, 59), ("VA", 220, 246), ("WA", 980, 994), ("WV", 247, 268), ("WI", 530, 549), ("WY", 820, 831)]

CSS = """
*{box-sizing:border-box}body{margin:0;font:16px/1.55 Inter,system-ui,Segoe UI,Arial,sans-serif;color:#14171c;background:#f6f4ef}
a{color:inherit}.wrap{max-width:760px;margin:0 auto;padding:0 18px}
.top{background:#fff;border-bottom:1px solid #e7e3da}.top .wrap{display:flex;align-items:center;justify-content:space-between;height:64px;gap:12px}
.brand{font:600 18px Poppins,Inter,sans-serif;color:var(--p);text-decoration:none}
.call{display:inline-flex;align-items:center;gap:8px;background:var(--a);color:#fff;text-decoration:none;font:600 15px Inter,sans-serif;padding:10px 16px;border-radius:999px;white-space:nowrap}
.call:hover{filter:brightness(1.08)}
h1{font:600 clamp(26px,5vw,36px)/1.2 Poppins,Inter,sans-serif;margin:34px 0 8px;color:var(--p)}h2{font:600 22px/1.3 Poppins,Inter,sans-serif;margin:0 0 6px;color:var(--p)}
.lead{color:#545b66;margin:0 0 22px}
.card{background:#fff;border:1px solid #e7e3da;border-radius:16px;padding:24px;margin-bottom:18px}
.bar{height:6px;background:#ece8df;border-radius:9px;overflow:hidden;margin-bottom:22px}.bar b{display:block;height:100%;width:0;background:var(--a);transition:width .35s}
.step{display:none}.step.on{display:block;animation:in .3s ease}@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:14px}
.opt{border:1.5px solid #ddd8cd;background:#fff;border-radius:12px;padding:14px;text-align:left;font:500 15px Inter,sans-serif;cursor:pointer;color:#14171c}
.opt small{display:block;color:#6b7280;font-size:12.5px;margin-top:3px}.opt:hover,.opt:focus-visible{border-color:var(--a);outline:none}
.zip{display:flex;gap:10px;margin-top:14px;flex-wrap:wrap}.zip input{flex:1 1 180px;height:50px;border:1.5px solid #ddd8cd;border-radius:12px;padding:0 14px;font:500 18px Inter,sans-serif;letter-spacing:.08em}
.zip input:focus{border-color:var(--a);outline:none}.go{height:50px;border:0;border-radius:12px;background:var(--p);color:#fff;font:600 16px Inter,sans-serif;padding:0 22px;cursor:pointer}
.err{color:#b42318;font-size:13.5px;min-height:20px;margin-top:6px}.back{background:none;border:0;color:#6b7280;font-size:14px;cursor:pointer;padding:0;margin-top:14px}
.ready{text-align:center}.ready .call{font-size:18px;padding:14px 26px;margin:10px 0 4px}
.talk{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;background:color-mix(in srgb,var(--a) 8%,#fff);border:1px solid color-mix(in srgb,var(--a) 25%,#fff);border-radius:14px;padding:14px 18px;margin:0 0 18px}
.talk p{margin:0;font-weight:500}.disc{font-size:12.5px;color:#6b7280;margin:10px 0 0}
#qsWidgetContainer{min-height:120px}
.tip{display:grid;grid-template-columns:38px 1fr;gap:14px;padding:16px 0;border-top:1px solid #eee9df}.tip:first-of-type{border-top:0}
.tip i{font-style:normal;width:38px;height:38px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--a) 12%,#fff);color:var(--a);font:600 15px Poppins,sans-serif}
.tip h3{margin:0 0 4px;font:600 16.5px Inter,sans-serif}.tip p{margin:0;color:#4b5260}
.ctas{display:flex;gap:10px;flex-wrap:wrap;margin-top:6px}.see{display:inline-flex;align-items:center;height:44px;padding:0 18px;border-radius:999px;border:1.5px solid var(--p);color:var(--p);text-decoration:none;font-weight:600}
footer{margin-top:40px;padding:26px 0;border-top:1px solid #e7e3da;font-size:13px;color:#6b7280}footer .links{display:flex;flex-wrap:wrap;gap:6px 14px;margin-bottom:10px}footer a{color:#6b7280}
@media(max-width:520px){.call span.t{display:none}.top .wrap{height:58px}}
"""


def _phone_link(phone):
    d = re.sub(r"\D", "", phone or "")
    d = d if len(d) == 11 else "1" + d
    return f"tel:+{d}"


def _footer(site_html):
    m = re.search(r"<footer>.*?</footer>", site_html or "", re.S)
    return m.group(0) if m else ""


def _shell(brand, title, desc, body, head_extra, footer, script=""):
    p, a = brand.get("primary_color") or "#0b2a5b", brand.get("accent_color") or "#b4521e"
    phone = brand.get("phone") or ""
    call = (f'<a class="call" href="{_phone_link(phone)}" aria-label="Call {e(brand["name"])}">&#9742; <span class="t">Call&nbsp;</span>'
            f'<span class="ringba-number">{e(phone)}</span></a>') if phone else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)} | {e(brand["name"])}</title><meta name="description" content="{e(desc)}">'
            '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Poppins:wght@500;600&display=swap" rel="stylesheet">'
            f'<style>:root{{--p:{p};--a:{a}}}{CSS}</style>{head_extra}</head><body>'
            f'<header class="top"><div class="wrap"><a class="brand" href="/">{e(brand["name"])}</a>{call}</div></header>'
            f'<main class="wrap">{body}</main><div class="wrap">{footer}</div>{script}</body></html>')


def quote_page(brand, head_extra="", footer=""):
    slug = brand["slug"]
    prods = PRODUCTS.get(slug, [])
    phone = brand.get("phone") or ""
    call_btn = (f'<a class="call" href="{_phone_link(phone)}">&#9742; Call <span class="ringba-number">{e(phone)}</span></a>') if phone else ""
    opts = "".join(f'<button class="opt" type="button" data-p="{k}">{e(LABEL[k])}<small>{e(BLURB[k])}</small></button>' for k in prods)
    ages = "".join(f'<button class="opt" type="button" data-age="{v}">{lab}</button>' for v, lab in
                   (("22", "Under 25"), ("30", "25 to 34"), ("40", "35 to 44"), ("50", "45 to 54"), ("60", "55 to 64"), ("70", "65 to 74"), ("78", "75 or over")))
    body = (f'<h1>See my quote</h1><p class="lead">Answer three quick questions. It takes about 30 seconds and there is no obligation.</p>'
            f'<div class="talk"><p>Prefer to talk it through? A real person can help right now.</p>{call_btn}</div>'
            f'<div class="card"><div class="bar"><b id="bar"></b></div>'
            f'<section class="step" data-s="1"><h2>What would you like a quote for?</h2><div class="opts">{opts}</div></section>'
            f'<section class="step" data-s="2"><h2>What is your ZIP code?</h2><p class="lead" style="margin:0">So we only show options available where you live.</p>'
            f'<form class="zip" id="zipf"><input id="zip" inputmode="numeric" autocomplete="postal-code" maxlength="5" placeholder="ZIP code" aria-label="ZIP code">'
            f'<button class="go" type="submit">Next</button></form><div class="err" id="ziperr" role="alert"></div><button class="back" type="button">&larr; Back</button></section>'
            f'<section class="step" data-s="3"><h2>How old are you?</h2><div class="opts">{ages}</div><button class="back" type="button">&larr; Back</button></section>'
            f'<section class="step" data-s="4" id="res"></section></div>'
            f'<p class="disc">We are a marketing site, not an insurer. We may be paid by the companies shown when you click an offer or call. '
            f'Rates and availability depend on your details and location.</p>')
    cfg = {"src": QS_SRC, "listing": {k: LISTING[k] for k in prods if k in LISTING}, "labels": {k: LABEL[k] for k in prods}, "zip3": ZIP3,
           "phone": phone, "tel": _phone_link(phone) if phone else "", "brand": brand["name"]}
    script = ("<script>(function(){var C=" + json.dumps(cfg) + r""";
var A={p:null,zip:'',state:'',age:''},cur=1,steps=document.querySelectorAll('.step'),total=3;
function q(k){try{return new URLSearchParams(location.search).get(k)||''}catch(e){return ''}}
function tr(){var t={};try{t=JSON.parse(sessionStorage.getItem('bwa_tracking')||'{}')}catch(e){}
 ['everflow_transaction_id','_ef_transaction_id','eftid','everflow_source_id','everflow_sub1','sub1','affid'].forEach(function(k){var v=q(k);if(v)t[k]=v;});
 try{sessionStorage.setItem('bwa_tracking',JSON.stringify(t))}catch(e){}return t;}
var T=tr();
function show(n){cur=n;steps.forEach(function(s){s.classList.toggle('on',+s.getAttribute('data-s')===n)});document.getElementById('bar').style.width=Math.min(100,Math.round(100*(n-1)/total))+'%';
 var f=document.querySelector('.step.on button, .step.on input');if(f&&n>1)f.focus();}
function stateOf(z){var n=parseInt(z.slice(0,3),10);for(var i=0;i<C.zip3.length;i++){if(n>=C.zip3[i][1]&&n<=C.zip3[i][2])return C.zip3[i][0];}return '';}
document.querySelectorAll('[data-p]').forEach(function(b){b.onclick=function(){A.p=b.getAttribute('data-p');show(2);};});
document.querySelectorAll('.back').forEach(function(b){b.onclick=function(){var n=cur-1;if(n<2&&Object.keys(C.labels).length===1)n=2;show(Math.max(1,n));};});
document.getElementById('zipf').onsubmit=function(ev){ev.preventDefault();var z=document.getElementById('zip').value.replace(/\D/g,'');var s=stateOf(z);
 if(z.length!==5||!s){document.getElementById('ziperr').textContent='Please enter a valid 5-digit US ZIP code.';return;}
 document.getElementById('ziperr').textContent='';A.zip=z;A.state=s;try{sessionStorage.setItem('user_zip',z)}catch(e){}show(3);};
document.querySelectorAll('[data-age]').forEach(function(b){b.onclick=function(){A.age=b.getAttribute('data-age');result();};});
function callBtn(){return C.tel?'<a class="call" href="'+C.tel+'">&#9742; Call <span class="ringba-number">'+C.phone+'</span></a>':'';}
function result(){var r=document.getElementById('res'),it=C.listing[A.p];show(4);document.getElementById('bar').style.width='100%';
 if(window.BWA_PHONE){C.phone=window.BWA_PHONE;}
 var shown=document.querySelector('.top .ringba-number');if(shown&&shown.textContent)C.phone=shown.textContent;
 if(!it){r.innerHTML='<div class="ready"><h2>Your '+C.labels[A.p].toLowerCase()+' quote is ready</h2><p class="lead">An insurance professional can go through your options for ZIP '+A.zip+' and give you real prices on the phone. Calls are free and there is no obligation.</p>'+callBtn()+'<p class="disc">Mention you came from '+C.brand+'.</p></div>';return;}
 r.innerHTML='<h2>Your '+C.labels[A.p].toLowerCase()+' quotes for ZIP '+A.zip+'</h2><p class="lead">Click an offer to see your free quote, or call to talk to someone now.</p><div id="qsWidgetContainer"></div><div class="talk" style="margin-top:16px"><p>Rather talk to a person?</p>'+callBtn()+'</div>';
 var txn=T.everflow_transaction_id||T._ef_transaction_id||T.eftid||'';
 var cfg={src:C.src,inventorytype:it,originwidgetinstanceid:'',zipcode:A.zip,statecode:A.state,age:A.age,tobacco:'0',
  trn_id:txn,var1:T.everflow_source_id||T.affid||'',var2:T.everflow_sub1||T.sub1||'',leadid:txn,ext_click_id:txn,session_ref:document.referrer||''};  // no lp_url: QuinStreet returns no listings when it is set off their allowed domains
 function add(src,cb){var s=document.createElement('script');s.src=src;s.async=true;s.onload=cb;s.onerror=fail;document.head.appendChild(s);}
 function fail(){document.getElementById('qsWidgetContainer').innerHTML='<div class="ready"><p class="lead">Quotes could not load right now. Call and we will find your rate.</p>'+callBtn()+'</div>';}
 // the order QuinStreet's own pages use: loader, then the listing script, then initialise once the library is ready
 function init(){var n=0,t=setInterval(function(){n++;if(window.sh&&sh.initialize){clearInterval(t);try{sh.initialize(cfg,'qsWidgetContainer');}catch(e){fail();}}else if(n>75){clearInterval(t);fail();}},200);}
 add('https://www.nextinsure.com/listingdisplay/loader/sh',function(){add('https://www.nextinsure.com/ListingDisplay/widget?src='+C.src+'&idx=0&it='+it,function(){});init();});}
var pre=q('p');var keys=Object.keys(C.labels);if(pre&&C.labels[pre]){A.p=pre;show(2);}else if(keys.length===1){A.p=keys[0];show(2);document.querySelector('.step[data-s="2"] .back').style.display='none';}else{show(1);}
})();</script>""")
    return _shell(brand, "See my quote", f"Get a free {LABEL[prods[0]].lower()} quote from {brand['name']} in about 30 seconds.", body, head_extra, footer, script)


def tips_page(brand, head_extra="", footer=""):
    prods = PRODUCTS.get(brand["slug"], [])
    phone = brand.get("phone") or ""
    call_btn = (f'<a class="call" href="{_phone_link(phone)}">&#9742; Call <span class="ringba-number">{e(phone)}</span></a>') if phone else ""
    secs = ""
    for k in prods:
        tips = "".join(f'<div class="tip"><i>{i + 1}</i><div><h3>{e(t)}</h3><p>{e(d)}</p></div></div>' for i, (t, d) in enumerate(TIPS[k]))
        secs += (f'<div class="card" id="{k}"><h2>{e(LABEL[k])}: {len(TIPS[k])} tips before you buy</h2>{tips}'
                 f'<div class="ctas"><a class="see" href="quote?p={k}">See my {e(LABEL[k].lower())} quote</a>{call_btn}</div></div>')
    jump = " &middot; ".join(f'<a href="#{k}">{e(LABEL[k])}</a>' for k in prods) if len(prods) > 1 else ""
    body = (f'<h1>Tips from {e(brand["name"])}</h1><p class="lead">Plain answers to the questions people ask most, so you can buy with confidence.'
            f'{(" Jump to: " + jump) if jump else ""}</p>{secs}'
            f'<p class="disc">General information only, not financial or legal advice. Talk to an insurance professional about your own situation.</p>')
    return _shell(brand, "Tips", f"Helpful tips from {brand['name']} before you buy {LABEL[prods[0]].lower()}.", body, head_extra, footer)


def head_snippets(site_html):
    """The tracking tags from the built page's head (Ringba number insertion, Everflow) so the extra pages track the same way."""
    head = (site_html or "").split("</head>", 1)[0]
    tags = re.findall(r'<script[^>]*b-js\.ringba\.com[^>]*></script>|<!-- Phone numbers by channel.*?</script>|<script[^>]*everflow[^>]*></script>', head, re.S)
    return "\n".join(tags)


def write_pages(brand, dest):
    """Called by build_sites.py after a site is built. Writes quote.html and tips.html for brands with monetisation products."""
    import os
    if brand["slug"] not in PRODUCTS:
        return []
    site = open(os.path.join(dest, "index.html"), encoding="utf-8").read()
    head = '<meta name="robots" content="noindex,nofollow">' + head_snippets(site)
    footer = _footer(site)
    from cookie_banner import BANNER
    banner = BANNER if 'id="bw-consent"' in site else ""
    out = []
    for name, fn in (("quote.html", quote_page), ("tips.html", tips_page)):
        page = fn(brand, head, footer)
        if banner:
            page = page.replace("</body>", banner + "</body>", 1)
        open(os.path.join(dest, name), "w", encoding="utf-8").write(page)
        out.append(name)
    # a quiet second path on the landing page for visitors who will not call: after the page content, before the footer
    prods = PRODUCTS[brand["slug"]]
    band = (f'<section id="bw-quote-band" style="padding:34px 18px;text-align:center;background:color-mix(in srgb,var(--p,#0b2a5b) 6%,#fff)">'
            f'<p style="margin:0 0 12px;font:500 17px Inter,system-ui,sans-serif">Not ready to call? See your {e(LABEL[prods[0]].lower())} options online in 30 seconds.</p>'
            f'<a href="quote" style="display:inline-block;padding:12px 22px;border-radius:999px;border:1.5px solid currentColor;font:600 15px Inter,system-ui,sans-serif;text-decoration:none">See my quote</a>'
            f'<a href="tips" style="display:inline-block;margin-left:14px;font:500 15px Inter,system-ui,sans-serif">Read our tips</a></section>')
    if 'id="bw-quote-band"' not in site and "<footer>" in site:
        site = site.replace("<footer>", band + "<footer>", 1)
        open(os.path.join(dest, "index.html"), "w", encoding="utf-8").write(site)
    return out
