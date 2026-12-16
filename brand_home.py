"""Per-brand homepage rewrites that the shared page template can't express.

build_sites.build runs apply_to_folder() on every folder it builds, so a rebuild keeps the changes. Run it by hand on an already-built
folder in ../sites-deploy to update a live site without regenerating its copy: python brand_home.py <slug> <folder>.

final-expense-store: Ryan's redlines of 15 Dec 2026 (FinalExpense_Store_Website_Redlines_2026-12-15__RD.docx). The lead form is removed, so the
page offers inbound calls and the separate online click-out tool only."""
import os
import re
import sys


def _ico(name):
    return f'<svg class="i"><use href="#i-{name}"/></svg>'


def _sub(pattern, repl, html, label):
    new, n = re.subn(pattern, lambda m: repl, html, count=1, flags=re.S)
    if n != 1:
        raise ValueError(f"brand_home: section not found: {label}")
    return new


FEE = "We may earn a fee when you call or click a partner&rsquo;s offer."


def _final_expense_store(html):
    if 'id="fes-options"' in html:  # already patched
        return html
    num = re.search(r'<span class="ringba-number">([^<]*)</span>', html)
    tel = re.search(r'href="tel:([^"]+)"', html)
    if not (num and tel):
        raise ValueError("brand_home: phone number not found")
    phone, href = num.group(1), tel.group(1)
    call = f'<a class="btn" href="tel:{href}">{_ico("phone")}<span>Call <span class="ringba-number">{phone}</span></span></a>'
    css = ("<style>.fes-opts{display:grid;grid-template-columns:1fr 1fr;gap:22px}.fes-opts .panel p{font-size:18px;margin:0 0 28px}"
           ".fes-opts .panel.good p{color:rgba(255,255,255,.82)}.fes-note{font-size:14px;color:var(--mut);margin:14px 0 0}"
           ".hero .fes-lead{font-size:19px;color:var(--mut);margin:0 0 22px;max-width:560px}.hero .fes-hours{font-size:15px;color:var(--mut);margin:16px 0 0}"
           ".close .fes-sub{margin:18px 0 0;opacity:.85;font-size:15px}.close .box{grid-template-columns:1fr}"
           "@media(max-width:760px){.fes-opts{grid-template-columns:1fr}}</style>")
    html = html.replace("</head>", css + "</head>", 1)

    # 1. Hero: name the product and the site's referral role
    words = "What could final expense insurance cover?".split()
    h1 = ('<h1 aria-label="What could final expense insurance cover?">'
          + " ".join(f'<span class="w" style="--i:{i}">{w if i < 3 else "<em>" + w + "</em>"}</span>' for i, w in enumerate(words)) + "</h1>")
    html = _sub(r'<span class="eyebrow rise" style="--i:0">.*?</span><h1 .*?</h1>',
                '<span class="eyebrow rise" style="--i:0">Final expense life insurance</span>' + h1, html, "hero heading")
    pts = "".join(f'<li>{_ico("check")}<div><span>{t}</span></div></li>' for t in (
        "Ask about funeral and burial expenses.", "Find out what the monthly premium could be.", "Decide whether you want to apply."))
    html = _sub(r'<ul class="points rise" style="--i:5">.*?</ul>',
                '<p class="fes-lead rise" style="--i:4">Final Expense Store is a marketing site. We can connect you with a licensed insurance agent who can explain coverage and costs.</p>'
                f'<ul class="points rise" style="--i:5">{pts}</ul>', html, "hero points")
    html = _sub(r'<div class="cta-row rise" style="--i:6">.*?</div>',
                f'<div class="cta-row rise" style="--i:6">{call}<a class="btn ghost" href="#easy">Explore your options</a></div>'
                '<p class="fes-hours rise" style="--i:7">Monday through Friday, 9 a.m. to 6 p.m. ET. Agent availability varies.</p>', html, "hero buttons")
    html = re.sub(r'<span class="chip c[12]">.*?</span>', "", html, flags=re.S)

    # 2. Comparison becomes the two ways to start: call first, online tool second
    html = _sub(r'<section id="easy">.*?</section>',
                '<section id="easy"><div class="wrap"><div class="head"><span class="eyebrow reveal">Your options</span>'
                '<h2 class="reveal" style="--i:1">How would you like to start?</h2></div><div class="fes-opts" id="fes-options">'
                f'<article class="panel good reveal"><h3>Talk by phone</h3><p>Call to ask a licensed insurance agent about coverage, costs and waiting periods. Agent availability varies.</p>{call.replace("btn", "btn light", 1)}</article>'
                '<article class="panel bad reveal" style="--i:1"><h3>Explore online</h3><p>Use our online tool to see available options. If you select an offer, you may leave Final Expense Store for a partner&rsquo;s website.</p>'
                f'<a class="btn ghost" href="quote">Explore online options</a><p class="fes-note">{FEE}</p></article></div></div></section>', html, "comparison")

    # 3. Seven cards become questions for the agent
    cards = [("Coverage amount", "How much would the policy pay my beneficiary?"),
             ("Monthly cost", "How much would I pay each month? Could my premium change?"),
             ("When coverage starts", "Is there a waiting period before the full benefit is available?"),
             ("Eligibility", "What health questions would I need to answer?"),
             ("Exclusions", "When might the policy pay less or pay nothing?"),
             ("Beneficiaries", "Who can I name to receive the benefit?"),
             ("Next steps", "How can I review the policy before I decide?")]
    m = re.search(r'<section style="padding-top:0"><div class="wrap"><div class="head">.*?</section>', html, flags=re.S)
    if not m:
        raise ValueError("brand_home: section not found: cards")
    sec = m.group(0)
    sec = re.sub(r'<span class="eyebrow reveal">.*?</span><h2 class="reveal" style="--i:1">.*?</h2>',
                 '<span class="eyebrow reveal">Questions for a licensed insurance agent</span><h2 class="reveal" style="--i:1">What should you ask before you apply?</h2>', sec, count=1, flags=re.S)
    it = iter(cards)
    sec = re.sub(r'<h3>[^<]*</h3><p>[^<]*</p>', lambda _m: "<h3>{}</h3><p>{}</p>".format(*next(it)), sec)
    html = html.replace(m.group(0), sec, 1)

    # 4. Four steps: informational, the insurer decides
    steps = [("Start the call", "Call Final Expense Store to request a connection with a licensed insurance agent."),
             ("Explain your goals", "Tell the agent what expenses you would like to cover and what you can afford each month."),
             ("Review available options", "Ask about premiums, benefits, exclusions and any waiting period."),
             ("Decide whether to apply", "You choose whether to apply. The insurer decides whether to approve an application and when coverage begins.")]
    m = re.search(r'<section class="how".*?</section>', html, flags=re.S)
    if not m:
        raise ValueError("brand_home: section not found: steps")
    sec = re.sub(r'<span class="eyebrow reveal">.*?</span><h2 class="reveal" style="--i:1">.*?</h2>',
                 '<span class="eyebrow reveal">How it works</span><h2 class="reveal" style="--i:1">What happens when you call?</h2>', m.group(0), count=1, flags=re.S)
    it = iter(steps)
    sec = re.sub(r'<h3>[^<]*</h3><p>[^<]*</p>', lambda _m: "<h3>{}</h3><p>{}</p>".format(*next(it)), sec)
    html = html.replace(m.group(0), sec, 1)

    # 5. Phone support without promises
    topics = "".join(f'<div class="no">{_ico("check")}{t}</div>' for t in ("Coverage amounts", "Monthly premiums", "Waiting periods", "Exclusions"))
    html = _sub(r'<section class="free">.*?</section>',
                '<section class="free"><div class="wrap"><div><span class="eyebrow">Phone support</span><h2>Questions about a policy?</h2>'
                '<p class="lead">A licensed insurance agent can explain what a policy covers, when benefits begin and what you would pay. Connections depend on availability.</p>'
                f'{call.replace("btn", "btn light", 1)}</div><div class="nos">{topics}</div></div></section>', html, "phone support")

    # 6. FAQ
    faq = [("When can I call?", "Call Monday through Friday, 9 a.m. to 6 p.m. ET. Connections to licensed insurance agents depend on availability."),
           ("What should I have ready when I call?", "Bring your questions about coverage and costs. It may help to know which expenses you want to cover and how much you can afford each month."),
           ("Who will I speak with when I call?", "Final Expense Store helps connect callers with licensed insurance agents. An available agent can discuss policies offered in your area."),
           ("Can I ask about a specific policy?", "Yes. Ask a licensed insurance agent about premiums, eligibility, waiting periods and exclusions. The policy documents explain the benefits and limits that apply.")]
    for i, (q, a) in enumerate(faq):
        html = re.sub(rf'(<button class="q" id="q{i}"[^>]*><span>)[^<]*(</span>)', lambda mm: mm.group(1) + q + mm.group(2), html, count=1)
        html = re.sub(rf'(<div class="a" id="a{i}"[^>]*><div><p>)[^<]*(</p>)', lambda mm: mm.group(1) + a + mm.group(2), html, count=1)

    # 7. Closing panel: the lead form is gone, one call button stays
    html = _sub(r'<section class="close".*?</section>',
                '<section class="close" style="padding-top:40px"><div class="wrap"><div class="box"><div>'
                '<h2>Talk about final expense insurance <em>by phone.</em></h2><p>Call Monday through Friday, 9 a.m. to 6 p.m. ET.</p>'
                f'<a class="bigphone" href="tel:{href}">Call <span class="ringba-number">{phone}</span></a>'
                f'<p class="fes-sub">We can connect you with a licensed insurance agent, subject to availability.</p><p class="fes-sub">{FEE}</p></div></div></div></section>',
                html, "closing panel")
    html = re.sub(r"\s*var f=document.getElementById\('lead-form'\);\s*if\(f\)\{.*?\}\);\}", "", html, count=1, flags=re.S)

    # 8. Click-out widget entry: same destination and tracking, no 30-second or quote promise
    html = re.sub(r'(<section id="bw-quote-band"[^>]*>)<p([^>]*)>.*?</p><a href="quote"([^>]*)>.*?</a>',
                  lambda mm: (mm.group(1) + '<p style="margin:0 0 4px;font:600 19px Inter,system-ui,sans-serif">Prefer to explore online?</p>'
                              + f'<p{mm.group(2)}>You can view final expense insurance options online. Selecting an offer may take you to a partner&rsquo;s website, where its privacy policy and terms apply.</p>'
                              + f'<a href="quote"{mm.group(3)}>Explore online options</a>'), html, count=1, flags=re.S)
    html = html.replace('</a></section><footer>', f'</a><p style="margin:14px 0 0;font:400 13.5px Inter,system-ui,sans-serif;opacity:.75">{FEE} '
                        '<a href="privacy.html#notice-at-collection">Notice at Collection</a></p></section><footer>', 1)
    return html


FOOTER_LINKS = [("privacy.html", "Privacy Policy"), ("terms.html", "Terms &amp; Conditions"), ("ccpa.html", "California Privacy Rights"),
                ("opt-out.html", "Do Not Sell or Share My Personal Information"), ("aup.html", "Acceptable Use Policy"),
                ("cookies.html", "Cookie Policy"), ("partners.html", "Marketing Partners"), ("privacy.html#notice-at-collection", "Notice at Collection")]
FOOTER_TEXT = ("<p>&copy; 2026 Blue Wing Ads, LLC. All rights reserved.</p>"
               "<p>Final Expense Store is a marketing site operated by Blue Wing Ads, LLC. We connect visitors with licensed insurance agents and provide links "
               "to partner websites. We do not issue insurance policies. Coverage, premiums and availability vary by insurer, location and eligibility.</p>")


def _fes_footer(html):
    links = "".join(f'<a href="{h}">{t}</a>' for h, t in FOOTER_LINKS)
    return re.sub(r'<footer><div class="wrap"><div class="links">.*?</div>.*?</div></footer>',
                  lambda _m: f'<footer><div class="wrap"><div class="links">{links}</div>{FOOTER_TEXT}</div></footer>', html, count=1, flags=re.S)


PATCHED = {"final-expense-store"}  # brands whose deploy folders this module rewrites


def patch(slug, page):
    if slug == "final-expense-store":
        if 'class="hero"' in page and 'id="bw-quote-band"' in page:
            page = _final_expense_store(page)
            if f"{FEE}</p></section><footer>" in page:  # pages patched before the Notice at Collection link existed
                page = page.replace(f"{FEE}</p></section><footer>", f'{FEE} <a href="privacy.html#notice-at-collection">Notice at Collection</a></p></section><footer>', 1)
        if "<footer>" in page:
            page = _fes_footer(page)
    return page


def _legal_page(slug, key, h):
    """Swap a built compliance page's body for the brand's own text in legal/<slug>/<key>.html, with the brand's page title from settings.json."""
    import core
    own = core.legal_override(slug, key)
    if own is None:
        return h
    title = (core.legal_settings(slug).get("titles") or {}).get(key)
    if title:
        h = re.sub(r"<title>[^|<]*\|", f"<title>{title} |", h, count=1)
    m = re.search(r'(<a class="back"[^>]*>.*?</a>).*?(</div>\s*(?:<div id="bw-consent"|</body>))', h, flags=re.S)  # the cookie banner may already follow the page
    if not m:
        raise ValueError(f"brand_home: legal page layout not found: {key}")
    h1 = title or re.search(r"<h1>(.*?)</h1>", h, flags=re.S).group(1)
    return h[:m.start()] + m.group(1) + f"<h1>{h1}</h1>" + own + m.group(2) + h[m.end():]


def apply_to_folder(slug, folder):
    """Patch an already-built ../sites-deploy folder in place: homepage rewrite, the brand's own legal pages, cookie banner. Returns the files changed."""
    import core
    changed = []
    if slug not in PATCHED:
        return changed
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".html"):
            continue
        p = os.path.join(folder, f)
        h = open(p, encoding="utf-8").read()
        key = f[:-5]
        n = _legal_page(slug, key, h) if key in core.COMPLIANCE_PAGES else h
        n = patch(slug, n)
        if core.legal_settings(slug).get("cookie_banner") and 'id="bw-consent"' not in n:
            from cookie_banner import BANNER
            n = n.replace("</body>", BANNER + "\n</body>", 1)
        if n != h:
            open(p, "w", encoding="utf-8").write(n)
            changed.append(f)
    return changed


if __name__ == "__main__":
    print(apply_to_folder(sys.argv[1], sys.argv[2]))
