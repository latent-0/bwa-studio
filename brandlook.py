"""Brand look editor: the logo and the two brand colours, edited in the studio next to the wording.

Colours are the brand's primary_color and accent_color (brands.csv, mirrored to the database like every brand setting).
The logo is kept in data/logos/<slug>.json as {mime, b64, hide_name, by, ts} (mirrored by persist.py) and written into the page as a data URI,
so the studio preview, the deployed sites and the extra pages all show it without copying files. hide_name hides the brand name next to the
logo when the logo already contains it (the name stays for screen readers)."""
import base64
import json
import re
import time

import core

DIR = core.DATA / "logos"
MAX_BYTES = 400 * 1024
MIMES = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/svg+xml": "svg"}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _file(slug):
    return DIR / f"{slug}.json"


def get(slug):
    f = _file(slug)
    try:
        d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except Exception:
        d = {}
    uri = f'data:{d["mime"]};base64,{d["b64"]}' if d.get("b64") and d.get("mime") in MIMES else ""
    return {"logo": uri, "hide_name": bool(d.get("hide_name")) and bool(uri), "by": d.get("by", ""), "ts": d.get("ts", "")}


def _write(slug, d):
    DIR.mkdir(parents=True, exist_ok=True)
    _file(slug).write_text(json.dumps(d), encoding="utf-8")


def save_logo(slug, data_url, hide_name, who):
    core.get_brand(slug)
    m = re.match(r"^data:([a-z/+.-]+);base64,(.+)$", data_url or "", re.S)
    if not m or m.group(1) not in MIMES:
        raise ValueError("Use a PNG, JPG, WebP or SVG image.")
    raw = base64.b64decode(m.group(2))
    if len(raw) > MAX_BYTES:
        raise ValueError(f"The logo is {len(raw) // 1024} KB. Keep it under {MAX_BYTES // 1024} KB (a PNG about 400 px wide is plenty).")
    if m.group(1) == "image/svg+xml" and re.search(rb"(?i)<script|on\w+\s*=|javascript:", raw):
        raise ValueError("This SVG contains scripts. Export it again without scripts, or use a PNG.")
    _write(slug, {"mime": m.group(1), "b64": base64.b64encode(raw).decode(), "hide_name": bool(hide_name), "by": who, "ts": time.strftime("%Y-%m-%d %H:%M:%S")})


def set_hide_name(slug, hide_name, who):
    f = _file(slug)
    if not f.exists():
        return
    d = json.loads(f.read_text(encoding="utf-8"))
    d.update(hide_name=bool(hide_name), by=who, ts=time.strftime("%Y-%m-%d %H:%M:%S"))
    _write(slug, d)


def remove_logo(slug):
    f = _file(slug)
    if f.exists():
        f.unlink()


def set_colors(slug, primary, accent):
    core.get_brand(slug)
    for label, v in (("Primary", primary), ("Accent", accent)):
        if v and not HEX.match(v):
            raise ValueError(f"{label} colour must look like #1A2B3C.")
    if primary:
        core.set_brand_field(slug, "primary_color", primary.lower())
    if accent:
        core.set_brand_field(slug, "accent_color", accent.lower())


def nav_logo_html(slug, name_html, fallback_icon_html):
    """The brand mark for a page header: the uploaded logo (with or without the name), or the generated icon and the name."""
    look = get(slug)
    if not look["logo"]:
        return f'<span class="logo">{fallback_icon_html}</span>{name_html}'
    name = f'<span class="sr-only">{name_html}</span>' if look["hide_name"] else name_html
    return f'<span class="logo img"><img src="{look["logo"]}" alt=""></span>{name}'


LOGO_CSS = (".brand .logo.img{width:auto;height:34px;background:none;border-radius:0;padding:0}.brand .logo.img img{height:34px;width:auto;max-width:190px;"
            "display:block;object-fit:contain}.brand:hover .logo.img{transform:none}"
            ".sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}")


# ---------------------------------------------------------------- live look for the deployed brand sites
# The lp./lpb. sites are static and deployed separately, so each page loads /look/<slug>.js from the studio. It applies the brand colours and
# logo saved here, so an edit in the studio shows on the live sites within a few minutes, with no rebuild.

def logo_bytes(slug):
    f = _file(slug)
    if not f.exists():
        return None, None
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("mime") not in MIMES or not d.get("b64"):
        return None, None
    return base64.b64decode(d["b64"]), d["mime"]


def look_js(slug, base_url):
    b = core.get_brand(slug)
    look = get(slug)
    cfg = {"p": b.get("primary_color") or "", "a": b.get("accent_color") or "", "hide": look["hide_name"],
           "tags": [{"id": t["id"], "cat": t["category"], "code": t["code"]} for t in tags(slug) if t.get("on")],
           "logo": f"{base_url}/look/{slug}/logo?v={(look['ts'] or '').replace(' ', 'T')}" if look["logo"] else ""}
    return ("/* Brand look from Brand Studio: colours and logo for this brand, kept in step with the studio. */\n(function(){var L=" + json.dumps(cfg) + r""";
var r=document.documentElement;if(/^#[0-9a-fA-F]{6}$/.test(L.p))r.style.setProperty('--p',L.p);if(/^#[0-9a-fA-F]{6}$/.test(L.a))r.style.setProperty('--a',L.a);
function apply(){if(!L.logo)return;document.querySelectorAll('.nav .brand, header.top .brand').forEach(function(b){if(b.getAttribute('data-bwlook'))return;b.setAttribute('data-bwlook','1');
 var old=b.querySelector('.logo');if(old)old.remove();var oi=b.querySelector('img');if(oi)oi.remove();
 var img=document.createElement('img');img.src=L.logo;img.alt='';img.style.cssText='height:34px;width:auto;max-width:190px;display:block;object-fit:contain';
 b.insertBefore(img,b.firstChild);b.style.display='inline-flex';b.style.alignItems='center';b.style.gap='10px';
 [].slice.call(b.childNodes).forEach(function(n){var t=n.nodeType===3?n.textContent:(n.nodeType===1&&n.tagName==='SPAN'?n.textContent:'');
  if(n!==img&&t.trim()){var s=document.createElement('span');s.textContent=t.trim();if(L.hide)s.style.cssText='position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)';n.replaceWith(s);}});});}
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',apply);}else{apply();}""" + TAGS_JS + r"""})();
""")


# ---------------------------------------------------------------- cookies and tracking tags
# Per-brand tags (Meta pixel, Google Analytics, GTM, any snippet), added in the studio and delivered to the live brand sites through look.js,
# so they go live with no rebuild. Each tag has a cookie category: necessary loads always; analytics and marketing wait for the visitor's
# consent where the site has the cookie banner (window.bwConsent / the "bw:consent" event), and load straight away where it has none.
TAGS_DIR = core.DATA / "tags"
CATEGORIES = {"necessary": "Necessary", "analytics": "Analytics", "marketing": "Marketing"}
MAX_TAG = 20000


def _tags_file(slug):
    return TAGS_DIR / f"{slug}.json"


def tags(slug):
    f = _tags_file(slug)
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    except Exception:
        return []


def _save_tags(slug, t):
    TAGS_DIR.mkdir(parents=True, exist_ok=True)
    _tags_file(slug).write_text(json.dumps(t), encoding="utf-8")


def add_tag(slug, name, category, code, who):
    core.get_brand(slug)
    name, code = (name or "").strip()[:80], (code or "").strip()
    if not name:
        raise ValueError("Give the tag a name, e.g. Meta pixel.")
    if category not in CATEGORIES:
        raise ValueError("Pick a cookie category.")
    if not code:
        raise ValueError("Paste the tag's code.")
    if len(code) > MAX_TAG:
        raise ValueError("That code is too long (20,000 characters at most).")
    if "<" not in code:
        raise ValueError("Paste the full snippet, including its <script> or <img> tags.")
    t = tags(slug)
    t.append({"id": f"t{int(time.time() * 1000)}", "name": name, "category": category, "code": code, "on": True, "by": who,
              "ts": time.strftime("%Y-%m-%d %H:%M:%S")})
    _save_tags(slug, t)


def set_tag(slug, tid, on=None, remove=False):
    t = tags(slug)
    if not any(x["id"] == tid for x in t):
        raise ValueError("That tag is no longer here. Refresh the page.")
    t = [x for x in t if not (remove and x["id"] == tid)]
    for x in t:
        if x["id"] == tid and on is not None:
            x["on"] = bool(on)
    _save_tags(slug, t)


TAGS_JS = r"""
var T=L.tags||[];if(T.length){var done={};
 function ok(c){if(c==='necessary')return true;var k=window.bwConsent;if(!k)return !document.getElementById('bw-consent');return !!k[c];}
 function load(){T.forEach(function(t){if(done[t.id]||!ok(t.cat))return;done[t.id]=1;try{var f=document.createRange().createContextualFragment(t.code);(document.body||document.head).appendChild(f);}catch(e){}});}
 window.addEventListener('bw:consent',load);if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){setTimeout(load,0);});}else{setTimeout(load,0);}}
"""
