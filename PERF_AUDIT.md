# Web performance audit — public landing page

## Measurement status

- **Core Web Vitals trace:** not collected. No Chrome DevTools performance MCP is available, and Browser Run cannot reach the Termux-local preview server.
- **Accessibility tree snapshot:** not collected for the same reason; static structural checks were run instead.
- **Network/codebase analysis:** completed against the local preview at `http://127.0.0.1:4173/`.

## Payload (homepage)

| Asset | Raw | Gzip |
| --- | ---: | ---: |
| `index.html` | 13,087 B | 3,487 B |
| `assets/css/style.css` | 14,927 B | 3,393 B |
| `assets/js/app.js` | 21,335 B | 5,690 B |
| `data/catalog.json` | 1,949 B | 743 B |

Total first-party critical path is roughly 13 KB gzipped. JavaScript is loaded with `defer`; there is no framework, bundler, Tailwind CDN, or client-side hydration framework. Sizes were remeasured after the stricter provenance, link-safety, numeric-field and live-sync sanitisation gates.

## Findings

1. **Render-blocking CSS is small and necessary** — 3.4 KB gzip. No action.
2. **Hero copy is now the likely LCP element.** With no verified products, the homepage renders no featured image. When a verified import is published, the hero image uses `fetchpriority="high"` and `decoding="async"` inside a fixed-aspect container to prevent CLS.
3. **Below-fold images are `loading="lazy"`** and come from the configured catalog. They are not dimensioned individually, but each sits in an aspect-ratio container, so layout shift is contained.
4. **Fonts load from Google Fonts with `display=swap` and preconnects.** This is a third-party dependency; self-hosting is a follow-up once media handling is approved.
5. **External origins in use:** `fonts.googleapis.com`, `fonts.gstatic.com`, and `images.unsplash.com`. `www.aliexpress.com` is allowlisted for future verified live products but is not loaded by the current generated pages. No unnecessary preconnect was added.
6. **Local preview sends no cache headers.** GitHub Pages will supply its own; the future Worker should send `Cache-Control: public, max-age=60` for `/content`.
7. **No fake or oversized hero visual.** The current homepage has no product image; future images must come from verified imports and are limited to four per product.

## Static checks passed

- All 23 HTML pages have `<title>`, meta description, canonical, OG title, `<main>`, and exactly one `<h1>`.
- All internal relative links resolve.
- No fabricated stats text found.
- Reduced-motion rule present; focus-visible rings present.
- Search, 404, and retired product pages are `noindex,follow`.
- `scripts/validate-landing.py` PASS after regeneration.

## Not verified without a browser trace

LCP, INP, CLS, TTFB, FCP, Speed Index, and Lighthouse score. These must be measured after deployment on the real GitHub Pages URL using Chrome DevTools or Lighthouse.
