# Web performance audit — public landing page

## Measurement status

- **Core Web Vitals trace:** not collected. No Chrome DevTools performance MCP is available, and Browser Run cannot reach the Termux-local preview server.
- **Accessibility tree snapshot:** not collected for the same reason; static structural checks were run instead.
- **Network/codebase analysis:** completed against the local preview at `http://127.0.0.1:4173/`.

## Payload (homepage)

| Asset | Raw | Gzip |
| --- | ---: | ---: |
| `index.html` | 32,709 B | 4,987 B |
| `assets/css/style.css` | 14,927 B | 3,393 B |
| `assets/js/app.js` | 12,283 B | 3,597 B |
| `data/catalog.json` | 15,654 B | 3,592 B |

Total first-party critical path is roughly 12 KB gzipped. JavaScript is loaded with `defer`; there is no framework, bundler, Tailwind CDN, or client-side hydration framework.

## Findings

1. **Render-blocking CSS is small and necessary** — 3.4 KB gzip. No action.
2. **Hero image is the likely LCP element.** Added `fetchpriority="high"` and `decoding="async"`; its container uses a fixed aspect ratio to prevent CLS.
3. **Below-fold images are `loading="lazy"`** and come from the configured catalog. They are not dimensioned individually, but each sits in an aspect-ratio container, so layout shift is contained.
4. **Fonts load from Google Fonts with `display=swap` and preconnects.** This is a third-party dependency; self-hosting is a follow-up once media handling is approved.
5. **External origins in use:** `fonts.googleapis.com`, `fonts.gstatic.com`, `images.unsplash.com`, `www.aliexpress.com`. No unnecessary preconnect was added.
6. **Local preview sends no cache headers.** GitHub Pages will supply its own; the future Worker should send `Cache-Control: public, max-age=60` for `/content`.
7. **No fake or oversized hero visual.** The hero uses a real catalog image at `w=1000`, already compressed by the image host.

## Static checks passed

- All 23 HTML pages have `<title>`, meta description, canonical, OG title, `<main>`, and exactly one `<h1>`.
- All internal relative links resolve.
- No fabricated stats text found.
- Reduced-motion rule present; focus-visible rings present.
- Search and 404 are `noindex,follow`.

## Not verified without a browser trace

LCP, INP, CLS, TTFB, FCP, Speed Index, and Lighthouse score. These must be measured after deployment on the real GitHub Pages URL using Chrome DevTools or Lighthouse.
