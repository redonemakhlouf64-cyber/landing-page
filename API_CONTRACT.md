# Public content API contract (prepared, not deployed)

This contract is prepared for the future Cloudflare Worker that will let the private admin publish content to the public site without a rebuild. **No Cloudflare resource has been created or deployed.**

## Read endpoint

```http
GET {API_BASE}/content
```

Response `200 application/json`:

```json
{
  "siteName": "Dealora",
  "tagline": "Smarter finds, better prices",
  "currency": "USD",
  "categories": [
    { "id": "cat_audio", "name": "Audio", "slug": "audio", "description": "...", "image": "https://..." }
  ],
  "banners": [
    { "title": "Black Friday, curated", "subtitle": "...", "image": "https://...", "href": "/deals" }
  ],
  "products": [
    {
      "id": "prd_anc_headphones",
      "slug": "aurora-anc-wireless-headphones",
      "title": "Aurora ANC Wireless Headphones",
      "shortDescription": "...",
      "description": "...",
      "price": 49.9,
      "originalPrice": 89,
      "currency": "USD",
      "categorySlug": "audio",
      "images": ["https://..."],
      "rating": 4.8,
      "reviewCount": 2341,
      "soldCount": 18400,
      "shipping": "Free shipping · 7–12 days",
      "storeName": "Example store",
      "tags": ["ANC"],
      "variants": [],
      "featured": true,
      "trending": true,
      "affiliateUrl": "https://www.aliexpress.com/item/...?tracking=...",
      "createdAt": "2026-09-02T10:00:00.000Z"
    }
  ]
}
```

Rules:

- Only `status: "published"` items are returned.
- `affiliateUrl` is returned verbatim; the public site never rewrites or drops query parameters.
- Optional fields are omitted or null when unavailable; the public renderer hides them.
- `Cache-Control: public, max-age=60` is suitable for normal content. Admin writes should call the Worker's revalidation endpoint or purge the cached `/content` response.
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

1. Approve creation of a Cloudflare Worker + KV/D1-backed content source.
2. Approve the private admin repository and its Cloudflare Access protection.
3. Approve DNS/domain changes, if a custom domain is used.
4. Deploy the Worker, set the meta API base, then verify live sync end-to-end.
