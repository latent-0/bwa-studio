# Monetisation pages (action item 11)

Extra ways to earn from visitors who do not call. The call stays the first goal on every page: the tracked Ringba number is on every step.
Live on 7 insurance brands, versions A (`lp.`) and B (`lpb.`): Patriot Insurance, Christian Insurance, Final Expense Store, Senior's Guide,
ACA Doctor, Prime Health Clinic, Home Savers. Built by `studio/monetise.py` every time a site is built with `build_sites.py`.

| Page | What it does | Example |
|---|---|---|
| `/quote` | The white-label "See my quote" flow. Three questions (cover, ZIP, age), then the result. | https://lp.finalexpense.store/quote |
| `/tips` | Five tips per cover type, each ending in "See my quote" and the call button. | https://lp.patriotinsurance.ai/tips |
| `/game` | "Myth or fact?", a 30-second quiz (5 cards). Ends in "See my quote" and the call button. | https://lp.homessavers.com/game |
| `/embed.js` | Puts the game on any publisher's own site. | see below |

Each landing page also has a small "Not ready to call?" section above the footer, linking to all three.

## How the quote flow earns

- **Life and final expense:** the result is live QuinStreet quote listings (NextInsure widget, publisher ID **715769**, the ID US Saving Center's
  term-life page uses). We are paid when a visitor clicks a listing. The Everflow click ID (`everflow_transaction_id`) is sent as `trn_id`, so
  QuinStreet's payouts can be matched to the click that brought the visitor.
- **Health, auto and home:** QuinStreet's listings under 715769 only cover life (tested 30 Nov 2026). These visitors get a "your quote is ready"
  screen with the call button, so they still become calls. When we sign a click buyer for these, it goes in the same place.

## Embedding the game on a publisher's site

Give the publisher these two lines. They paste them where the game should appear:

    <div data-bw-game data-topic="final"></div>
    <script src="https://lp.finalexpense.store/embed.js" async></script>

- Swap the domain for the brand you want (any `lp.` or `lpb.` domain above).
- `data-topic` picks the first deck: `life`, `final`, `health`, `auto` or `home` (only the brand's own cover types work). Leave it out for the default.
- The game sizes itself, has its own white card, and opens "See my quote" and the call on the brand's site.

## Notes

- No "licensed" wording until legal clears it (Jeff, 18 Nov). Pages say "insurance agent" or "insurance professional".
- The pages are noindex, like the landing pages, until Jeff approves them.
- Do not add `lp_url` to the QuinStreet settings: listings stop loading when it is set.
