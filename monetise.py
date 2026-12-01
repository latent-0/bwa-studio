"""Monetisation pages (action item 11): extra ways to earn from visitors who do not call.

1. /quote: the white-label "See my quote" flow. Three short questions in the brand's look (what cover, ZIP, age), then the result:
   - life and final expense: live QuinStreet quote listings (NextInsure widget, publisher src 715769, the same ID US Saving Center's term-life
     page uses). Each listing click pays us; the Everflow click ID rides along as trn_id so QuinStreet's payouts can be matched to the click.
   - health, auto, home: a "your quote is ready" screen with the call button, because QuinStreet's listings under 715769 only cover life
     (tested 30 Nov 2026: other inventory types fall back to life). Swap in a click buyer here when one is signed.
   The call number (Ringba pool) stays on every step: calls are the first conversion for every brand.
2. /tips: add-on tips content for the brand's cover types, each tip ending in "See my quotes" and the call button.
3. /game: "Myth or fact?", a 30-second quiz game (5 cards per cover type) that ends in "See my quote" and the call button.
   /embed.js puts the game on any publisher's site: <div data-bw-game></div><script src="https://lp.<brand domain>/embed.js" async></script>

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
            f'<header class="top"><div class="wrap"><a class="brand" href="/">{_brand_mark(brand)}</a>{call}</div></header>'
            f'<main class="wrap">{body}</main><div class="wrap">{footer}</div>{script}</body></html>')


def _brand_mark(brand):
    import brandlook
    look = brandlook.get(brand["slug"])
    if not look["logo"]:
        return e(brand["name"])
    name = f'<span style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)">{e(brand["name"])}</span>' if look["hide_name"] else e(brand["name"])
    return f'<img src="{look["logo"]}" alt="" style="height:32px;width:auto;max-width:170px;vertical-align:middle;margin-right:8px">{name}'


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
            f'<div class="talk"><p>Think you know it all? Try our 30-second myth or fact quiz.</p><a class="see" href="game">Play myth or fact</a></div>'
            f'<p class="disc">General information only, not financial or legal advice. Talk to an insurance professional about your own situation.</p>')
    return _shell(brand, "Tips", f"Helpful tips from {brand['name']} before you buy {LABEL[prods[0]].lower()}.", body, head_extra, footer)


# ---------------------------------------------------------------- embeddable game: Myth or Fact
# Each card: (statement, is_fact, short explanation). Kept to general, well-established points; no prices, promises or guarantees.
CARDS = {
    "life": [("Term life usually costs less than whole life for the same amount of cover.", True, "Term covers a set number of years, so it is usually the cheaper way to get a large amount of cover."),
             ("Every life insurance policy needs a medical exam.", False, "Many policies only ask health questions, with no exam."),
             ("Your age affects the price of life insurance.", True, "Prices are based partly on age, so the same policy often costs more the longer you wait."),
             ("Only parents need life insurance.", False, "Anyone with a mortgage, debts or someone who relies on their income can benefit."),
             ("A wrong answer on the application can cause problems with a claim.", True, "Answer honestly. Mistakes can delay a claim or cancel the policy.")],
    "final": [("Final expense cover is meant to pay for funeral and end-of-life costs.", True, "That is what it is sized for, so family is not left with the bill."),
              ("Every final expense plan needs a medical exam.", False, "Many plans ask a few health questions instead of an exam."),
              ("On many plans, the monthly price stays the same for life.", True, "Many final expense plans lock the premium in. Check the plan you choose."),
              ("Some plans phase in full cover over the first years.", True, "Some pay in full from day one, others phase it in. Ask which applies."),
              ("Your family will automatically know your policy exists.", False, "Tell your beneficiary about the policy and where to find it.")],
    "health": [("You can usually only buy a marketplace plan during open enrollment.", True, "Outside open enrollment you need a qualifying life event, such as moving."),
               ("The monthly premium is the only cost that matters.", False, "Deductibles, copays and the out-of-pocket maximum matter too."),
               ("Moving to a new area can let you enroll outside open enrollment.", True, "A move is one of the life events that can open a special enrollment period."),
               ("Every health plan covers every doctor.", False, "Plans have networks. Check your doctors before you choose."),
               ("Your income can affect what you pay for a marketplace plan.", True, "Depending on income and household size, you may pay less each month.")],
    "auto": [("Last year's cheapest insurer is always the cheapest this year.", False, "Prices change. It pays to compare every year."),
             ("A higher deductible usually lowers your premium.", True, "You pay less each month, but more if you make a claim."),
             ("Red cars cost more to insure.", False, "Insurers price on the car, the driver and the area, not the paint colour."),
             ("Bundling home and auto can lower the price with many insurers.", True, "Many insurers discount when both policies are on one account."),
             ("A speeding ticket can raise your rate for several years.", True, "Tickets and accidents usually affect rates for a few years.")],
    "home": [("Standard home insurance usually covers flood damage.", False, "Flood cover is normally a separate policy."),
             ("Your cover should match the cost to rebuild, not the market value.", True, "Rebuilding can cost more or less than the home would sell for."),
             ("A home inventory makes a claim easier.", True, "Photos or a video of your belongings speed claims up."),
             ("Smoke detectors and deadbolts can earn discounts with some insurers.", True, "Safety features can lower the price with some insurers."),
             ("Earthquake damage is included in most standard policies.", False, "Earthquakes are usually excluded and need separate cover.")],
}

GAME_CSS = """
.gwrap{max-width:560px;margin:0 auto}.gtop{display:flex;justify-content:space-between;align-items:center;margin:4px 0 12px;font-size:14px;color:#6b7280}
.gtabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}.gtabs button{border:1.5px solid #ddd8cd;background:#fff;border-radius:999px;padding:7px 14px;font:500 14px Inter,sans-serif;cursor:pointer}
.gtabs button.on{border-color:var(--p);background:var(--p);color:#fff}
.gcard{position:relative;background:#fff;border:1px solid #e7e3da;border-radius:20px;padding:28px 24px;min-height:230px;box-shadow:0 10px 30px -18px rgba(0,0,0,.35);transition:transform .25s,opacity .25s}
.gcard.out{transform:translateX(-30px) rotate(-3deg);opacity:0}.gq{font:600 21px/1.35 Poppins,Inter,sans-serif;color:#14171c;margin:0 0 18px}
.gbtns{display:grid;grid-template-columns:1fr 1fr;gap:10px}.gbtns button{height:54px;border-radius:14px;border:0;font:600 17px Inter,sans-serif;cursor:pointer;transition:transform .15s}
.gbtns button:active{transform:scale(.97)}.gm{background:#fde7e7;color:#a61b1b}.gf{background:#e2f5ea;color:#11643a}
.gfb{display:none;margin-top:14px;padding:12px 14px;border-radius:12px;font-size:15px}.gfb.ok{display:block;background:#e2f5ea;color:#11643a}.gfb.no{display:block;background:#fff4e0;color:#7a4a00}
.gnext{margin-top:12px;height:46px;border:0;border-radius:12px;background:var(--p);color:#fff;font:600 15px Inter,sans-serif;padding:0 20px;cursor:pointer;display:none}
.gdots{display:flex;gap:6px}.gdots i{width:9px;height:9px;border-radius:50%;background:#e2ddd2}.gdots i.ok{background:#1f9d5a}.gdots i.no{background:#e0a100}.gdots i.cur{outline:2px solid var(--p);outline-offset:1px}
.gend{text-align:center;display:none}.gend .big{font:600 52px/1 Poppins,sans-serif;color:var(--p);margin:6px 0}
.gend .ctas{justify-content:center}.burst{position:absolute;inset:0;pointer-events:none;overflow:hidden;border-radius:20px}
.burst b{position:absolute;width:8px;height:12px;top:-12px;animation:fall 1.4s ease-in forwards}@keyframes fall{to{transform:translateY(320px) rotate(540deg);opacity:0}}
@media(prefers-reduced-motion:reduce){.gcard,.burst b{transition:none;animation:none}}
html:has(body.embed){background:transparent}body.embed{background:#fff;border-radius:18px;margin:0;color-scheme:light}body.embed main{padding:14px 4px}
"""

GAME_JS = r"""
var embed=/[?&]embed=1/.test(location.search);
if(embed){document.body.classList.add('embed');var h=document.querySelector('header.top');if(h)h.style.display='none';var f=document.querySelector('footer');if(f)f.style.display='none';var g=document.getElementById('gh');g.style.fontSize='26px';g.style.marginTop='6px';}
var topic=Object.keys(C.cards)[0],deck=[],i=0,score=0,res=[];
function $(x){return document.getElementById(x)}
function shuffle(a){for(var j=a.length-1;j>0;j--){var k=Math.floor(Math.random()*(j+1)),t=a[j];a[j]=a[k];a[k]=t;}return a;}
function size(){if(embed&&parent!==window){var m=document.querySelector('main');parent.postMessage({bwGame:1,h:Math.ceil(m.getBoundingClientRect().bottom+window.scrollY+12)},'*');}}
function dots(){$('gdots').innerHTML=deck.map(function(_,n){return '<i class="'+(res[n]===true?'ok':res[n]===false?'no':n===i?'cur':'')+'"></i>'}).join('');$('gscore').textContent='Score '+score;}
function start(t){topic=t||topic;deck=shuffle(C.cards[topic].slice()).slice(0,5);i=0;score=0;res=[];
 document.querySelectorAll('#gtabs button').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-t')===topic)});
 $('gl').textContent='Five quick cards. Tap Myth or Fact and see how much you know about '+C.labels[topic].toLowerCase()+'.';
 $('gend').style.display='none';$('gplay').style.display='';show();}
function show(){var c=deck[i];$('gq').textContent=c[0];$('gfb').className='gfb';$('gfb').textContent='';$('gnext').style.display='none';
 document.querySelectorAll('.gbtns button').forEach(function(b){b.disabled=false;b.style.opacity=1});dots();size();}
function burst(){var b=$('burst'),cs=getComputedStyle(document.documentElement),cols=['#1f9d5a','#e0a100',cs.getPropertyValue('--a'),cs.getPropertyValue('--p')];b.innerHTML='';
 for(var n=0;n<28;n++){var x=document.createElement('b');x.style.left=(Math.random()*100)+'%';x.style.background=cols[n%4];x.style.animationDelay=(Math.random()*.4)+'s';b.appendChild(x);}setTimeout(function(){b.innerHTML=''},2000);}
document.querySelectorAll('.gbtns button').forEach(function(b){b.onclick=function(){var c=deck[i],ok=(b.getAttribute('data-a')==='1')===c[1];res[i]=ok;if(ok){score++;}
 document.querySelectorAll('.gbtns button').forEach(function(x){x.disabled=true;x.style.opacity=x===b?1:.45});
 $('gfb').className='gfb '+(ok?'ok':'no');$('gfb').textContent=(ok?'Right! ':'Not quite. ')+(c[1]?'It is a fact. ':'It is a myth. ')+c[2];
 $('gnext').textContent=i<deck.length-1?'Next card →':'See my score';$('gnext').style.display='inline-block';dots();size();};});
$('gnext').onclick=function(){if(i<deck.length-1){$('gcard').classList.add('out');setTimeout(function(){i++;show();$('gcard').classList.remove('out')},250);}else{end();}};
function end(){$('gplay').style.display='none';$('gend').style.display='block';$('gfinal').textContent=score+' / '+deck.length;
 $('gmsg').textContent=score===deck.length?'Perfect score. You know your stuff. See what cover would cost you.':score>=3?'Nice work. Now see what real cover would cost you.':'Plenty of people get these wrong. A quick quote or call clears it up.';
 $('gquote').href=C.base+'quote?p='+topic;if(score>=3)burst();dots();size();}
document.querySelectorAll('#gtabs button').forEach(function(b){b.onclick=function(){start(b.getAttribute('data-t'))}});
$('gagain').onclick=function(){start(topic)};
var pre=(location.search.match(/[?&]t=([a-z]+)/)||[])[1];start(C.cards[pre]?pre:topic);window.addEventListener('resize',size);window.addEventListener('load',size);
"""


def game_page(brand, head_extra="", footer=""):
    prods = PRODUCTS.get(brand["slug"], [])
    phone = brand.get("phone") or ""
    cards = {k: [[t, f, x] for t, f, x in CARDS[k]] for k in prods}
    cfg = {"cards": cards, "labels": {k: LABEL[k] for k in prods}, "base": ""}
    tabs = "".join(f'<button type="button" data-t="{k}">{e(LABEL[k])}</button>' for k in prods) if len(prods) > 1 else ""
    call = (f'<a class="call" target="_top" href="{_phone_link(phone)}">&#9742; Call <span class="ringba-number">{e(phone)}</span></a>') if phone else ""
    body = (f'<div class="gwrap"><h1 id="gh">Myth or fact?</h1><p class="lead" id="gl"></p>'
            f'<div class="gtabs" id="gtabs">{tabs}</div>'
            f'<div class="gtop"><div class="gdots" id="gdots"></div><span id="gscore">Score 0</span></div>'
            f'<div class="gcard" id="gcard"><div class="burst" id="burst"></div><div id="gplay"><p class="gq" id="gq"></p>'
            f'<div class="gbtns"><button class="gm" type="button" data-a="0">Myth</button><button class="gf" type="button" data-a="1">Fact</button></div>'
            f'<div class="gfb" id="gfb" role="status"></div><button class="gnext" id="gnext" type="button">Next card</button></div>'
            f'<div class="gend" id="gend"><p style="margin:0;color:#6b7280">You scored</p><div class="big" id="gfinal"></div><p class="lead" id="gmsg"></p>'
            f'<div class="ctas"><a class="see" id="gquote" target="_top" href="quote">See my quote</a>{call}</div>'
            f'<button class="back" id="gagain" type="button" style="margin-top:16px">Play again</button></div></div>'
            f'<p class="disc">General information only. {e(brand["name"])} is a marketing site, not an insurer.</p></div>')
    script = "<script>(function(){var C=" + json.dumps(cfg) + ";" + GAME_JS + "})();</script>"
    page = _shell(brand, "Myth or fact", f"Myth or fact? A 30-second quiz about {LABEL[prods[0]].lower()} from {brand['name']}.", body, head_extra, footer, script)
    return page.replace("</style>", GAME_CSS + "</style>", 1)


EMBED_JS = r"""/* Myth or Fact game embed. Put <div data-bw-game></div> where the game should appear, then this script. Optional: data-topic="life" */
(function(){var s=document.currentScript,base=s&&s.src?s.src.replace(/\/embed\.js.*$/,''):'';if(!base)return;
var spots=document.querySelectorAll('[data-bw-game]');if(!spots.length){var d=document.createElement('div');d.setAttribute('data-bw-game','');s.parentNode.insertBefore(d,s);spots=[d];}
Array.prototype.forEach.call(spots,function(el){if(el.getAttribute('data-bw-ready'))return;el.setAttribute('data-bw-ready','1');var f=document.createElement('iframe');
 var t=el.getAttribute('data-topic');f.src=base+'/game?embed=1'+(t?'&t='+encodeURIComponent(t):'');f.title='Myth or fact quiz';f.loading='lazy';
 f.style.cssText='width:100%;max-width:600px;height:520px;border:0;display:block;margin:0 auto;border-radius:18px;background:#fff';el.appendChild(f);
 window.addEventListener('message',function(ev){if(ev.source===f.contentWindow&&ev.data&&ev.data.bwGame&&ev.data.h){f.style.height=Math.min(1200,Math.max(380,ev.data.h))+'px';}});});
})();
"""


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
    head = ('<meta name="robots" content="noindex,nofollow">' if 'name="robots" content="noindex' in site else "") + head_snippets(site)
    footer = _footer(site)
    from cookie_banner import BANNER
    banner = BANNER if 'id="bw-consent"' in site else ""
    out = []
    for name, fn in (("quote.html", quote_page), ("tips.html", tips_page), ("game.html", game_page)):
        page = fn(brand, head, footer)
        if banner:
            page = page.replace("</body>", banner + "</body>", 1)
        open(os.path.join(dest, name), "w", encoding="utf-8").write(page)
        out.append(name)
    open(os.path.join(dest, "embed.js"), "w", encoding="utf-8").write(EMBED_JS)
    out.append("embed.js")
    # a quiet second path on the landing page for visitors who will not call: after the page content, before the footer
    prods = PRODUCTS[brand["slug"]]
    band = (f'<section id="bw-quote-band" style="padding:34px 18px;text-align:center;background:color-mix(in srgb,var(--p,#0b2a5b) 6%,#fff)">'
            f'<p style="margin:0 0 12px;font:500 17px Inter,system-ui,sans-serif">Not ready to call? See your {e(LABEL[prods[0]].lower())} options online in 30 seconds.</p>'
            f'<a href="quote" style="display:inline-block;padding:12px 22px;border-radius:999px;border:1.5px solid currentColor;font:600 15px Inter,system-ui,sans-serif;text-decoration:none">See my quote</a>'
            f'<a href="tips" style="display:inline-block;margin-left:14px;font:500 15px Inter,system-ui,sans-serif">Read our tips</a>'
            f'<a href="game" style="display:inline-block;margin-left:14px;font:500 15px Inter,system-ui,sans-serif">Play myth or fact</a></section>')
    if 'id="bw-quote-band"' not in site and "<footer>" in site:
        site = site.replace("<footer>", band + "<footer>", 1)
        open(os.path.join(dest, "index.html"), "w", encoding="utf-8").write(site)
    return out
