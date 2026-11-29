# Landing Page — Dealora

Static GitHub Pages affiliate site generated from `site/`. It has no backend, checkout, payment processing, secrets, or admin access.

> Existing Pages base URL: https://redonemakhlouf64-cyber.github.io/landing-page/
>
> Local changes have **not** been committed, pushed, or deployed.

## Current data policy

The public site publishes only products that carry an official AliExpress source identity (`sourceProductId`, `sourceUrl`), a validated HTTPS destination, and an `import:` provenance tag. The local JSON fallback contains editorial demo records without that provenance, so they are excluded. Product sections therefore show an honest empty state instead of invented prices, discounts, ratings, reviews, sales counts, shipping promises, or affiliate URLs.

Earlier generated product URLs are retained as `noindex` "Product unavailable" pages so inbound links do not break while false product claims are removed.

## Site structure

- 23 static pages: homepage, deals, flash deals, best sellers, categories, product listing, 10 retired product URLs, search, about, contact, privacy, disclosure, terms, and 404.
- Shared design system in `site/assets/css/style.css` and behavior in `site/assets/js/app.js`.
- Public catalog in `site/data/catalog.json` with `dataStatus` set to `awaiting_official_import`.
- `sitemap.xml`, `robots.txt`, canonical URLs, and Open Graph metadata. Product structured data is emitted only for verified products; none are currently published.
- English/Arabic fixed chrome copy and LTR/RTL document direction via `?lang=ar` / `?lang=en`, saved preference in localStorage, then document language. `?lang=` is preserved on internal navigation. Stored catalogue content is not translated. RTL layout uses logical CSS properties; browser-level visual RTL verification is not performed locally.
- Runtime content API hook for a future approved Cloudflare Worker. No Cloudflare resource is configured or deployed.

## Safety rules

- Red is an accent, not a full-page decorative gradient.
- Product facts are never invented. Unverified fields are omitted, not guessed.
- Internal destinations are allowlisted to local pages. External destinations must be HTTPS; affiliate links are used verbatim so tracking parameters are preserved.
- Dynamic rendering escapes text and validates every `href`, `src`, slug, and category value before insertion.

## Local preview and verification

```sh
cd site && python3 -m http.server 4173
python3 scripts/render.py
python3 scripts/validate-landing.py
```

`validate-landing.py` checks catalog provenance, link safety, noindex state on retired product pages, sitemap consistency, absence of fabricated product claims, and static accessibility basics (`lang`/`dir`, one `h1`, skip link, unique IDs, image alt text, named buttons/inputs, no placeholder links). The deploy workflow runs it before uploading the Pages artifact.

## Live content synchronization

`site/assets/js/app.js` reads `<meta name="dealora-api" content="">`. When an approved Cloudflare content Worker is deployed, set that meta content to the Worker base URL. The page will fetch `${base}/content`, filter to verified products, and re-render grids, categories, promos, search, and filters without a rebuild.

See `API_CONTRACT.md` for the prepared contract. Until that API exists, the bundled static data is the fallback.

## Related repositories

- Canonical storefront/backend: `redonemakhlouf64-cyber/aliexpress-affiliate-platform` (private).
- Private admin placeholder: `redonemakhlouf64-cyber/aliexpress-admin-dashboard` (private, README-only; not a second source of truth).
