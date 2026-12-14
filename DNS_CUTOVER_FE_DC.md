# DNS cutover: finalexpense.store and debt.center (6 Dec 2026)

Jeff approved on 3 Dec: point both main domains at the new studio pages (Vercel projects bw-final-expense-store-a, bw-debt-center-a).
DNS is at Namecheap (Advanced DNS). Neither domain has MX, TXT or email records.

## Before (rollback = put these back)

Both domains had the same records:

| Type  | Host | Value                  |
|-------|------|------------------------|
| A     | @    | 162.159.140.166        |
| CNAME | www  | sites.ludicrous.cloud. |
| CNAME | lp   | cname.vercel-dns.com.  |
| CNAME | lpb  | cname.vercel-dns.com.  |

## After

| Domain             | Type  | Host | Value                                  |
|--------------------|-------|------|----------------------------------------|
| finalexpense.store | A     | @    | 216.198.79.1                           |
| finalexpense.store | CNAME | www  | e8fcf4711cd94948.vercel-dns-017.com.   |
| debt.center        | A     | @    | 216.198.79.1                           |
| debt.center        | CNAME | www  | 78c394518f7c41dd.vercel-dns-017.com.   |

lp and lpb are unchanged and keep working as backups.
The old GoHighLevel pages remain in GoHighLevel; pointing the records back restores them.

# DNS cutover: homeservice.live (14 Dec 2026)

Kunal approved on 14 Dec (Ryan asked for the new site on the 11 Dec call). Points the main domain at the new studio page (Vercel project bw-home-service-live-a).
Before the switch, the new page was given the client page's exact tracking: AWIN mastertag, awc / order_ref / awc_check / awin_publisher_id, Everflow ids, then the same Ringba campaign (data/snippets/home-service-live/ringba_snippet.html). awc_check decides which Ringba conversion pixel fires.

Only two records changed. Every other record stays as it was: the category subdomains (bathroom, flooring, hvac, kitchen, pest-control, plumbing, roofing, solar, windows -> sites.ludicrous.cloud.), quote -> custom.growform.co., lp and lpb -> cname.vercel-dns.com., and the TXT activeprospect-domain-verification record.

| Type  | Host | Before (rollback)       | After                                  |
|-------|------|-------------------------|----------------------------------------|
| A     | @    | 162.159.140.166         | 216.198.79.1                           |
| CNAME | www  | sites.ludicrous.cloud.  | d26485fc815d4bb8.vercel-dns-017.com.   |

Checked after the switch: SSL issued for homeservice.live and www; both return the new page with the tracking; the AWIN Everflow link lands on homeservice.live with everflow_transaction_id; roofing.homeservice.live still serves the GoHighLevel page.
