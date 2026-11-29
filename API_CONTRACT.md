# Public content API contract (prepared, not deployed)

This contract is prepared for a future Cloudflare Worker that would let the private admin publish content to the public site without a rebuild. **No Cloudflare resource has been created or deployed.** The example below is a schema shape with placeholders only; it contains no live product data.

## Read endpoint

```http
GET {API_BASE}/content
```

Response `200 application/json`:

```json
{
  "siteName": "<configured site name>",
  "tagline": "<configured tagline>",
  "currency": "<ISO currency code>",
  "dataStatus": "verified_official_import",
  "publishedProductCount": 0,
  "categories": [
    {
      "id": "<category id>",
      "name": "<category name>",
      "slug": "<category slug>",
      "description": "<category description>",
      "image": "https://<allowed image host>/<path>"
    }
  ],
  "banners": [],
  "products": []
}
```

A published product entry, when verified data exists, has this shape. Numeric literals below only illustrate the required JSON types; production values must come from the official import and satisfy the publication gates.

```json
{
  "id": "<product id>",
  "slug": "<lowercase-hyphenated-slug>",
  "title": "<title supplied by the official import>",
  "shortDescription": "<description supplied by the official import>",
  "description": "<description supplied by the official import>",
  "price": 1,
  "currency": "<ISO currency code>",
  "categorySlug": "<category slug>",
  "images": ["https://<allowed image host>/<path>"],
  "tags": ["import:<official-source-tag>", "<non-provenance tag>"],
  "reviewedFields": [],
  "featured": false,
  "trending": false,
  "affiliateUrl": "https://www.aliexpress.com/<verified-path>",
  "sourceUrl": "https://www.aliexpress.com/<verified-path>",
  "sourceProductId": "<official source product id>",
  "createdAt": "<ISO-8601 timestamp>"
}
```

Rules:

- A product is published only when `sourceProductId`, a validated AliExpress `sourceUrl`, a validated HTTPS `affiliateUrl`, and at least one `import:` provenance tag are present. Numeric values must arrive as JSON numbers, not strings.
- The static renderer accepts `awaiting_official_import` as an honest empty-state status. Runtime live sync publishes products only when the response reports `verified_official_import`; any other status leaves the static catalogue unchanged.
- The static renderer and the runtime live-sync client both ignore products that fail those checks. The live client builds an explicit allowlisted object, keeps the reviewed static `categories` and `banners` collections, and does not replace them from `/content` until a separate live-content contract is verified.
- `affiliateUrl` is returned verbatim; the public site never rewrites or drops query parameters.
- Ratings, review counts, sales counts, shipping promises, store names, original prices, and variants are emitted only after explicit field review. Valid reviewed field names are listed in `reviewedFields`; unreviewed fields remain omitted or null and are hidden by the renderer and by the live client's `sanitizeLiveProduct()` equivalent.
- `Cache-Control: public, max-age=60` is suitable for normal content. Admin writes must revalidate or purge the cached `/content` response.
- CORS must allow the GitHub Pages origin only.
- The endpoint is read-only and contains no secrets, admin data, import logs, or click analytics.

## Admin write endpoints (on the separate private admin backend)

These are not implemented in this repository. They are listed so the admin and Worker contracts stay aligned.

```http
POST   /admin/products
PATCH  /admin/products/:id
DELETE /admin/products/:id
POST   /admin/categories
PATCH  /admin/categories/:id
PATCH  /admin/banners/:id
POST   /admin/publish
```

All admin endpoints require an authenticated, authorized session plus server-side validation. Tokens stay in Cloudflare Secrets and are never bundled into this public site.

## Deployment steps requiring approval

1. Approve creation of a Cloudflare Worker + D1-backed content source.
2. Approve the private admin repository and its Cloudflare Access protection.
3. Approve DNS/domain changes, if a custom domain is used.
4. Deploy the Worker, set the meta API base, then verify live sync end-to-end.
