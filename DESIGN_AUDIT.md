# Unslop design audit — public landing page

Applied to `site/` during implementation.

## Audit findings and fixes

| Finding | Fix applied |
| --- | --- |
| Original page was an unrelated Arabic SaaS template with floating 3D cubes, orbit rings, glow and Tailwind CDN | Replaced with a purpose-built editorial affiliate design; no CDN CSS runtime |
| Generic gradient/blob/glass language | Removed; surfaces are paper-white with hairline borders and one restrained shadow step |
| Emoji/3D icon language | Replaced with a small inline Lucide SVG symbol set (`search`, `menu`, `check`, `globe`, `shield`, `tag`) |
| Repetitive identical promo cards | Even promo cards reverse media/text order on desktop and use a red structural rule instead of another badge |
| Fake social proof / invented stats | None rendered; trust row states only verifiable policies |
| Hover lift/scale and decorative motion | Removed; only instant color/focus changes and an 8px scroll behavior |
| Weak price hierarchy | Prices use mono numerals, a short red rule, struck original price, and calculated discount only when source data exists |
| Inconsistent card states | Shared product-card component for all grids; empty states are explicit notices |
| Mobile navigation ambiguity | Sticky header collapses to a focus-managed panel with Escape-to-close and mobile search |
| Accessibility | Skip link, semantic landmarks, single `h1` per page, visible focus rings, alt text from real titles, reduced-motion support, logical properties for RTL |
| SEO duplication | Search and 404 are `noindex,follow`; canonical URLs, sitemap, robots, OG metadata, and product schema use only verified fields |

## Remaining watch items

- Product photography is externally hosted and inherited from the catalog; optimize/self-host after media management is approved.
- Product detail pages intentionally omit customer reviews when the feed does not supply them.
- The private admin has not been created, so no cross-repo design audit has been performed yet.

No changes were committed, pushed, or deployed.
