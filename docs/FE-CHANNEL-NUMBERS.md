# Final Expense: phone numbers by channel (action item 18)

Owners: Ravi Palla, Kunal Achintya Reddy. Updated 30 Nov 2026 after Jeff's review.

## Goal

Keep the static-bid buyers on Final Expense. Be able to see the calls, revenue and price of each traffic channel.

## The setup agreed with Jeff

**Click traffic needs no fixed numbers.** This covers search, push, pop, native and email. The Ringba ring pool gives each visitor their own number,
tied to the Everflow click ID. Every call is then credited to the publisher, campaign and sub IDs of the click that brought the visitor.
To split channels, give each push, pop or native campaign its own Everflow campaign ID or sub ID (see item 12: pop-unders on their own campaign IDs).

**Fixed numbers only where there is no click.**

| Number | Use | Status |
|---|---|---|
| (888) 874-0469 | Main number: homepage, direct and organic calls | Live, already on the campaign |
| (888) 865-1054 | CTV: shown on screen in the ad (a DID viewers dial directly) | Already owned, unassigned in Ringba, quiet since Dec 2025. Attach, test, then switch on |

No new numbers need buying for Final Expense.

## The one thing to prove: the click ID reaches Ringba

Attribution of click traffic depends on the ring pool passing the Everflow click ID (`everflow_transaction_id`) to Ringba with each call. The first
test call from each publisher proves it:

1. Click the publisher's Everflow tracking link and land on https://lp.finalexpense.store.
2. Call the number shown.
3. In Ringba, the call shows under the right campaign with the click ID as a tag.
4. In Everflow, the conversion posts back against that publisher's click.

## Switching the CTV number on

1. In Ringba, attach (888) 865-1054 to the campaign *Final Expense Store - Final Expense* as its own publisher (*BWA FE - CTV*). Place a test call.
2. In `studio/data/snippets/final-expense-store/channels.json`, set `"ready": true` for `ctv`.
3. Run `python channels.py final-expense-store`, then rebuild and deploy the site (`build_sites.py`, `deploy_sites.py`).
4. Check: open https://lp.finalexpense.store/?ch=ctv. The call buttons show (888) 865-1054. Any other visitor still gets a ring-pool number.

Use the same number in the CTV creative. For a vanity link in the ad, use `?ch=ctv` (also read from `utm_medium=ctv`, `ott` or `tv`).

## Other brands

The same rule applies to every brand: one fixed main number (the `phone` column in `brands.csv`), plus a CTV number only when a brand runs CTV.
All click traffic goes through the brand's ring pool.
