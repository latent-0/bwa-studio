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
