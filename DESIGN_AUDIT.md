# Unslop design audit — public landing page

Applied to `site/` during implementation.

## Audit findings and fixes

| Finding | Fix applied |
| --- | --- |
| Original page was an unrelated Arabic SaaS template with floating 3D cubes, orbit rings, glow and Tailwind CDN | Replaced with a purpose-built editorial affiliate design; no CDN CSS runtime |
| Generic gradient/blob/glass language | Removed; surfaces are paper-white with hairline borders and one restrained shadow step |
| Emoji/3D icon language | Replaced with a small inline Lucide SVG symbol set (`search`, `menu`, `check`, `globe`, `shield`, `tag`) |
| Repetitive identical promo cards | Even promo cards reverse media/text order on desktop and use a red structural rule instead of another badge |
| Fake social proof / invented stats | Demo catalogue records without official provenance are excluded; product sections show an explicit empty state and retired product URLs are `noindex` |
| Hover lift/scale and decorative motion | Removed; only instant color/focus changes and an 8px scroll behavior |
| Weak price hierarchy | Prices use mono numerals, a short red rule, struck original price, and calculated discount only when source data exists |
| Inconsistent card states | Shared product-card component for all grids; empty states are explicit notices |
| Mobile navigation ambiguity | Sticky header collapses to a focus-managed panel with Escape-to-close and mobile search |
| Accessibility | Skip link, semantic landmarks, single `h1` per page, visible focus rings, alt text from real titles, reduced-motion support, logical properties for RTL |
| SEO duplication | Search, 404, and retired product URLs are `noindex,follow`; canonical URLs, sitemap, robots, OG metadata, and product schema use only verified fields |
| Unsafe dynamic destinations | `href`/`src` values are allowlisted or HTTPS-validated in both the renderer and runtime JavaScript |

## Remaining watch items

- Product photography is externally hosted and inherited from the catalog; optimize/self-host after media management is approved.
- Current product detail URLs are retained only as unavailable notices until an official verified import is published.
- The private admin repository exists as a README-only placeholder; no cross-repo interface audit has been performed.
- Validation is enforced by `scripts/validate-landing.py` in the Pages workflow before any future upload.

No changes were committed, pushed, or deployed.
