"""Fixed phone numbers for traffic with no click (action item 18, as agreed with Jeff on 30 Nov 2026).

Click traffic (search, push, pop, native, email) needs no fixed numbers: the Ringba ring pool gives each visitor their own number tied to the
Everflow click ID, so every call is credited to its publisher, campaign and sub IDs. Split those channels with Everflow campaign IDs or sub IDs.
Fixed numbers are only for calls with no click:
- the brand's main number (brands.csv "phone"), for the homepage, direct and organic calls;
- a CTV number (DID), shown on screen in the ad. A CTV viewer who visits the page with ?ch=ctv sees the same number.

Config: data/snippets/<slug>/channels.json, {"dni": "<the DNI script tag>", "channels": {"ctv": {"number": "(888) 555-0100", "ready": true}}}.
A channel goes on the page only once "ready" is true (its number is attached to the campaign in Ringba and tested); until then every visitor
gets the ring-pool number, so no one is shown a number that does not ring. Run `python channels.py <slug>` to rewrite ringba_snippet.html."""
import json
import re
import sys

import paths

CHANNELS = {  # traffic with no click; click traffic is split in Everflow instead
    "ctv": ("CTV", ("ctv", "ott", "tv", "streaming")),
}


def path(slug):
    return paths.SRC / "data" / "snippets" / slug / "channels.json"


def load(slug):
    f = path(slug)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _digits(n):
    d = re.sub(r"\D", "", n or "")
    return d if len(d) == 11 else ("1" + d if len(d) == 10 else "")


def snippet(cfg):
    """The head snippet: channel number for tagged visitors, the DNI tag for everyone else."""
    if not any(v.get("ready") and _digits(v.get("number")) for v in cfg.get("channels", {}).values()):
        return cfg.get("dni", "").strip() + "\n"  # no channel number is live yet: the plain ring-pool tag, exactly as before
    dni = re.search(r'src="([^"]+)"', cfg.get("dni", ""))
    dni_src = dni.group(1) if dni else ""
    ready = {k: _digits(v["number"]) for k, v in cfg.get("channels", {}).items() if v.get("ready") and _digits(v.get("number")) and k in CHANNELS}
    alias = {a: k for k, (_, words) in CHANNELS.items() if k in ready for a in words}
    js = ("(function(){var N=" + json.dumps(ready) + ",A=" + json.dumps(alias) + ",D=" + json.dumps(dni_src) + ",c='';"
          "try{var q=new URLSearchParams(location.search),v=(q.get('ch')||q.get('utm_medium')||'').toLowerCase();c=A[v]||'';"
          "if(c){sessionStorage.setItem('bw_ch',c);}else{c=sessionStorage.getItem('bw_ch')||'';if(!N[c])c='';}}catch(e){}"
          "if(!c||!N[c]){if(D){var s=document.createElement('script');s.src=D;s.async=true;document.head.appendChild(s);}return;}"
          "var d=N[c],t='('+d.substr(1,3)+') '+d.substr(4,3)+'-'+d.substr(7);"
          "function put(){document.querySelectorAll('a[href^=\"tel:\"]').forEach(function(a){a.href='tel:+'+d;});"
          "document.querySelectorAll('.ringba-number').forEach(function(x){x.textContent=t;});document.documentElement.setAttribute('data-channel',c);}"
          "if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',put);}else{put();}})();")
    return f"<!-- Phone numbers by channel: built by studio/channels.py from channels.json. Edit that file, not this one. -->\n<script>{js}</script>\n"


def write(slug):
    cfg = load(slug)
    if not cfg:
        raise SystemExit(f"No channels.json for {slug}")
    out = path(slug).with_name("ringba_snippet.html")
    out.write_text(snippet(cfg), encoding="utf-8")
    return out


if __name__ == "__main__":
    for s in sys.argv[1:]:
        print("wrote", write(s))
