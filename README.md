# Landing Page

Standalone marketing landing page deployed to GitHub Pages.

The design and Arabic content are preserved byte-for-byte from the original
`blogger-automation/index.html`. This repository contains **only** the landing
page — no storefront, catalog, or admin code.

Live URL: https://redonemakhlouf64-cyber.github.io/landing-page/

## Deploy

Any push to `main` runs `.github/workflows/deploy.yml`, which uploads `site/`
as a Pages artifact and deploys it. GitHub Pages is configured with the
"GitHub Actions" build source.

## Links to the other applications

- Storefront: https://github.com/redonemakhlouf64-cyber/aliexpress-affiliate-platform
- Admin dashboard: https://github.com/redonemakhlouf64-cyber/aliexpress-admin-dashboard

The landing page is intentionally isolated; it only links out if explicitly
configured in `site/index.html`.
