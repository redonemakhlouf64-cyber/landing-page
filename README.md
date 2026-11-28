# Landing Page — Dealora

Standalone, static AliExpress affiliate landing site deployed from `site/` to GitHub Pages.

It is intentionally isolated from the storefront and the future private admin repository. It contains no checkout, no payment integration, no server-side code, and no secrets.

> Existing Pages base URL: https://redonemakhlouf64-cyber.github.io/landing-page/
>
> The local redesign in this working tree has **not** been committed, pushed, or deployed.

## What changed

- Replaced the unrelated Nova Pro SaaS page with a red/white editorial affiliate design.
- Added 23 static pages: homepage, deals, flash deals, best sellers, categories, product listing, 10 product detail pages, search, about, contact, privacy, disclosure, terms, and 404.
- Added shared design system in `site/assets/css/style.css` and behavior in `site/assets/js/app.js`.
- Added public catalog subset in `site/data/catalog.json`, generated from the current real shared catalog in `aliexpress-affiliate-platform/.data/db.json`.
- Added `sitemap.xml`, `robots.txt`, canonical URLs, Open Graph metadata, and verified-field-only structured data.
- Added English/Arabic + LTR/RTL UI switching. Product fields are not translated or localized.
- Added a runtime content API hook for future live admin-to-site synchronization. No Cloudflare resource is configured yet.

## Design rules

- Red is used as a price rule, sale marker, and focus accent — not as a full-page gradient.
- No fake stats, no fabricated prices/ratings/reviews/shipping, no blob shapes, glassmorphism, or hover lift.
- Product images come from configured catalog URLs; affiliate links are used verbatim so tracking parameters are preserved.

## Local preview

```sh
cd site
python3 -m http.server 4173
```

Open `http://localhost:4173/`.

Regenerate static pages after the shared catalog changes:

```sh
python3 scripts/render.py
```

## Live content synchronization

`site/assets/js/app.js` reads `<meta name="dealora-api" content="">`. When a Cloudflare content Worker is approved and deployed, set that meta content to the Worker base URL (for example `https://api.example.com`) or inject it at deploy time. The page will then fetch `${base}/content` and re-render product grids, categories, promo banners, search results, and catalog filters without a rebuild.

See `API_CONTRACT.md` for the exact contract. Until that API exists, the bundled static data is the fallback.

## Deploy

Any push to `main` runs `.github/workflows/deploy.yml`, uploading `site/` as the Pages artifact. GitHub Pages is configured with the "GitHub Actions" build source. No push has been performed for the redesign.

## Related repositories

- Storefront/shared backend: `redonemakhlouf64-cyber/aliexpress-affiliate-platform`
- Private admin: not created yet; requires explicit approval before repository creation.
