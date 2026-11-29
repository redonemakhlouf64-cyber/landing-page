#!/usr/bin/env python3
"""Render the GitHub Pages landing site from the current shared catalog.

This is a local build-time fallback. After the Cloudflare content API is approved
and deployed, assets/js/app.js can re-render the same sections live at runtime.
"""
from pathlib import Path
from urllib.parse import urlparse
import html
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path.home() / "aliexpress-affiliate-platform" / ".data" / "db.json"
SITE = ROOT / "site"
BASE = "https://redonemakhlouf64-cyber.github.io/landing-page/"
ANNOUNCEMENT = "Independent affiliate publication — checkout happens on AliExpress."
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def https_url(value, allowed_hosts=None):
    """Return a trustworthy absolute HTTPS URL or an empty string."""
    try:
        parsed = urlparse(str(value or ""))
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not host or parsed.username or parsed.password:
            return ""
        if allowed_hosts and not any(host == h or host.endswith("." + h) for h in allowed_hosts):
            return ""
        if parsed.port and parsed.port != 443:
            return ""
    except (TypeError, ValueError):
        return ""
    return str(value).strip()


def safe_slug(value):
    slug = str(value or "")
    return slug if SLUG_RE.fullmatch(slug) else ""


def finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) else None


def non_negative_integer(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def safe_string(value):
    return value if isinstance(value, str) else ""


def safe_variants(value):
    """Keep only structurally valid variant groups and option labels."""
    if not isinstance(value, list):
        return []
    clean = []
    for variant in value:
        if not isinstance(variant, dict):
            continue
        name = safe_string(variant.get("name"))
        options_raw = variant.get("options")
        if not name or not isinstance(options_raw, list):
            continue
        options = []
        for option in options_raw:
            if not isinstance(option, dict) or not isinstance(option.get("label"), str) or not option["label"]:
                continue
            option_clean = {"label": option["label"]}
            delta = finite_number(option.get("priceDelta"))
            if delta is not None:
                option_clean["priceDelta"] = delta
            options.append(option_clean)
        if options:
            clean.append({"name": name, "options": options})
    return clean


def safe_internal_href(value):
    """Map a known internal path to a local static page; reject everything else."""
    raw = str(value or "").strip()
    if not raw or raw.startswith("//") or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
        return ""
    parsed = urlparse(raw)
    if parsed.netloc or parsed.scheme or parsed.fragment in {"javascript"}:
        return ""
    path = parsed.path.rstrip("/") or "/"
    mapping = {
        "/": "index.html",
        "/deals": "deals.html",
        "/products": "products.html",
        "/categories": "categories.html",
        "/about": "about.html",
        "/contact": "contact.html",
        "/search": "search.html",
    }
    filename = mapping.get(path)
    if not filename:
        return ""
    query = ("?" + parsed.query) if parsed.query and all(
        re.fullmatch(r"[a-zA-Z0-9_-]+=[a-zA-Z0-9_%-]*", part) for part in parsed.query.split("&")
    ) else ""
    return filename + query


SITE.mkdir(parents=True, exist_ok=True)
(SITE / "assets" / "css").mkdir(parents=True, exist_ok=True)
(SITE / "assets" / "js").mkdir(parents=True, exist_ok=True)
(SITE / "data").mkdir(parents=True, exist_ok=True)

DB = json.loads(DB_PATH.read_text(encoding="utf-8"))
SETTINGS = DB.get("settings", {})
SITE_NAME = SETTINGS.get("siteName") or "Dealora"
TAGLINE = SETTINGS.get("tagline") or "Smarter finds, better prices"
CATEGORIES = [
    category
    for category in DB.get("categories", [])
    if not re.search(r"smoke|test", f"{category.get('slug', '')} {category.get('name', '')}", re.I)
]
LINKS = DB.get("links", [])
# Static pages must not publish local demo banners or invented campaign claims.
BANNERS = []

# A product is publishable on the public static site only when it carries an
# official AliExpress source identity and a trustworthy HTTPS destination.
# The local JSON seed contains editorial demo records without that provenance,
# so it is deliberately excluded here instead of being presented as real data.
def is_verified_product(product):
    tags = [str(tag) for tag in product.get("tags", [])]
    has_import_provenance = any(tag.startswith("import:") for tag in tags)
    return bool(
        product.get("status") == "published"
        and product.get("sourceProductId")
        and https_url(product.get("sourceUrl"), {"aliexpress.com"})
        and https_url(product.get("affiliateUrl"), {"aliexpress.com"})
        and has_import_provenance
        and isinstance(product.get("price"), (int, float))
        and not isinstance(product.get("price"), bool)
        and math.isfinite(product.get("price"))
        and product.get("price") > 0
        and isinstance(product.get("currency"), str)
        and len(product.get("currency")) == 3
        and safe_slug(product.get("slug"))
    )


PRODUCTS = [p for p in DB.get("products", []) if is_verified_product(p)]

CAT_BY_ID = {c.get("id"): c for c in CATEGORIES}
DATA_STATUS = "verified_official_import" if PRODUCTS else "awaiting_official_import"


def h(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def money(value, currency):
    try:
        return f"{value:,.2f} {currency}"
    except (TypeError, ValueError):
        return f"{value} {currency}"


def discount(product):
    original = product.get("originalPrice")
    price = product.get("price")
    if not original or not price or original <= price:
        return 0
    return round((1 - price / original) * 100)


def affiliate_url(product):
    """Use only the validated source/affiliate URL; never invent a fallback."""
    for link in LINKS:
        if link.get("productId") == product.get("id") and link.get("url"):
            return https_url(link["url"], {"aliexpress.com"})
    return https_url(product.get("affiliateUrl"), {"aliexpress.com"})


def category_slug(product):
    cat = CAT_BY_ID.get(product.get("categoryId"))
    return cat.get("slug", "") if cat else ""


def public_product(product):
    """Publish only fields grounded in an official import.

    Ratings, sales counts, shipping claims, store names and discounts are
    excluded unless they are supplied as explicitly reviewed fields with valid
    types and ranges. The local seed has no such provenance, so none of those
    claims reach public pages.
    """
    reviewed_input = set(product.get("reviewedFields") or [])
    reviewed = set()
    price = finite_number(product.get("price"))

    original = finite_number(product.get("originalPrice")) if "originalPrice" in reviewed_input else None
    if original is not None and price is not None and original > price:
        reviewed.add("originalPrice")

    rating = finite_number(product.get("rating")) if "rating" in reviewed_input else None
    if rating is not None and 0 <= rating <= 5:
        reviewed.add("rating")

    review_count = non_negative_integer(product.get("reviewCount")) if "reviewCount" in reviewed_input else None
    if review_count is not None:
        reviewed.add("reviewCount")

    sold_count = non_negative_integer(product.get("soldCount")) if "soldCount" in reviewed_input else None
    if sold_count is not None:
        reviewed.add("soldCount")

    shipping = safe_string(product.get("shipping")) if "shipping" in reviewed_input else ""
    if "shipping" in reviewed_input:
        reviewed.add("shipping")

    store_name = safe_string(product.get("storeName")) if "storeName" in reviewed_input else ""
    if "storeName" in reviewed_input:
        reviewed.add("storeName")

    variants = safe_variants(product.get("variants")) if "variants" in reviewed_input else []
    if variants:
        reviewed.add("variants")

    images = []
    for url in product.get("images", [])[:4]:
        clean = https_url(url)
        if clean:
            images.append(clean)

    return {
        "id": product.get("id"),
        "slug": safe_slug(product.get("slug")),
        "title": safe_string(product.get("title")),
        "shortDescription": safe_string(product.get("shortDescription")),
        "description": safe_string(product.get("description")),
        "price": price,
        "originalPrice": original if "originalPrice" in reviewed else None,
        "discount": discount({"price": price, "originalPrice": original}) if "originalPrice" in reviewed and price else 0,
        "currency": product.get("currency"),
        "categoryId": product.get("categoryId"),
        "categorySlug": category_slug(product),
        "images": images,
        "rating": rating if "rating" in reviewed else None,
        "reviewCount": review_count if "reviewCount" in reviewed else None,
        "soldCount": sold_count if "soldCount" in reviewed else None,
        "shipping": shipping if "shipping" in reviewed else "",
        "storeName": store_name if "storeName" in reviewed else "",
        "tags": [str(tag) for tag in product.get("tags", []) if not str(tag).startswith("import:")],
        "variants": variants if "variants" in reviewed else [],
        "reviewedFields": sorted(reviewed),
        "featured": bool(product.get("featured")),
        "trending": bool(product.get("trending")),
        "affiliateUrl": affiliate_url(product),
        "sourceUrl": https_url(product.get("sourceUrl"), {"aliexpress.com"}),
        "sourceProductId": product.get("sourceProductId"),
        "createdAt": product.get("createdAt"),
    }


PUB_PRODUCTS = [public_product(p) for p in PRODUCTS]


def schema_script(payload):
    return '<script type="application/ld+json">' + json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def sprite():
    return """<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">
  <symbol id="i-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="m5 12 4 4L19 6"/></symbol>
  <symbol id="i-globe" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/></symbol>
  <symbol id="i-shield" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3 5 6v6c0 4.6 3 8.2 7 9 4-.8 7-4.4 7-9V6z"/><path d="m9 12 2 2 4-4"/></symbol>
  <symbol id="i-tag" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12V4h8l9 9-8 8z"/><circle cx="8" cy="8" r="1.5"/></symbol>
</svg>"""


def icon(name, cls=""):
    return f'<svg class="{cls}" width="18" height="18" aria-hidden="true"><use href="#i-{name}"></use></svg>'


def header(active=""):
    nav_items = [
        ("index.html", "Home", "navHome"),
        ("deals.html", "Deals", "navDeals"),
        ("categories.html", "Categories", "navCategories"),
        ("best-selling.html", "Best sellers", "navBestselling"),
        ("about.html", "About", "navAbout"),
    ]
    nav = "".join(
        f'<a href="{href}" data-i18n="{key}"' + (' aria-current="page"' if active == key else "") + f'>{label}</a>'
        for href, label, key in nav_items
    )
    mobile = "".join(
        f'<a href="{href}" data-i18n="{key}"' + (' aria-current="page"' if active == key else "") + f'>{label}</a>'
        for href, label, key in nav_items
    )
    return f"""{sprite()}
<a class="skip-link" href="#main" data-i18n="skipContent">Skip to content</a>
<div class="announcement" data-i18n="announcement">{h(ANNOUNCEMENT)}</div>
<header class="site-header">
  <div class="container header-inner">
    <a class="brand" href="index.html" aria-label="{h(SITE_NAME)} home" data-i18n="brandName">
      <span class="brand-mark" aria-hidden="true">D</span>
      <span class="brand-text">{h(SITE_NAME)}</span>
    </a>
    <nav class="nav" aria-label="Primary navigation">{nav}</nav>
    <form class="header-search" data-search-form role="search">
      <label for="header-q" class="sr-only" data-i18n="searchLabel">Search products</label>
      {icon('search')}
      <input id="header-q" type="search" name="q" placeholder="Search products" data-i18n="search" aria-label="Search products">
      <button type="submit" hidden>Search</button>
    </form>
    <div class="header-actions">
      <button class="icon-btn" type="button" data-lang-toggle aria-label="Switch language">ع</button>
      <button class="menu-btn" type="button" data-menu-btn aria-expanded="false" aria-controls="mobile-menu" data-i18n="openMenu" aria-label="Open menu">{icon('menu')}</button>
    </div>
  </div>
  <div class="mobile-panel" id="mobile-menu" data-mobile-panel hidden>
    <div class="container">
      <form data-search-form role="search">
        <input class="mobile-search" type="search" name="q" placeholder="Search products" aria-label="Search products" data-i18n="search">
        <button type="submit" hidden>Search</button>
      </form>
      {mobile}
      <a href="affiliate-disclosure.html" data-i18n="footerAffiliateDisclosure">Affiliate disclosure</a>
      <a href="privacy.html" data-i18n="footerPrivacyPolicy">Privacy</a>
      <a href="terms.html" data-i18n="footerTerms">Terms</a>
    </div>
  </div>
</header>"""


def footer():
    return """<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-col">
        <a class="brand" href="index.html" data-i18n="brandName"><span class="brand-mark" aria-hidden="true">D</span><span class="brand-text">Dealora</span></a>
        <p class="footer-note" data-i18n="footerNote">An independent AliExpress affiliate publication. We help you find products; AliExpress handles checkout, payment and fulfillment.</p>
        <p class="footer-note" data-i18n="footerAffiliateNote">Some links are affiliate links. We may earn a commission at no additional cost to you.</p>
      </div>
      <div class="footer-col">
        <h3 data-i18n="footerExplore">Explore</h3>
        <a href="deals.html" data-i18n="footerTodaysDeals">Today's deals</a>
        <a href="flash-deals.html" data-i18n="footerFlashDeals">Flash deals</a>
        <a href="best-selling.html" data-i18n="footerBestselling">Best sellers</a>
        <a href="categories.html" data-i18n="footerCategories">Categories</a>
        <a href="products.html" data-i18n="footerAllProducts">All products</a>
      </div>
      <div class="footer-col">
        <h3 data-i18n="footerCompany">Company</h3>
        <a href="about.html" data-i18n="navAbout">About</a>
        <a href="contact.html" data-i18n="navContact">Contact</a>
        <a href="search.html" data-i18n="footerSearch">Search</a>
      </div>
      <div class="footer-col">
        <h3 data-i18n="footerPolicies">Policies</h3>
        <a href="affiliate-disclosure.html" data-i18n="footerAffiliateDisclosure">Affiliate disclosure</a>
        <a href="privacy.html" data-i18n="footerPrivacyPolicy">Privacy policy</a>
        <a href="terms.html" data-i18n="footerTerms">Terms and conditions</a>
      </div>
    </div>
    <div class="footer-bottom">
      <p data-i18n="footerCopyright">© 2026 Dealora. Independent affiliate publication.</p>
      <p data-i18n="footerNotAliExpress">Not an AliExpress-owned website. Product data is sourced from available affiliate feeds.</p>
    </div>
  </div>
</footer>"""


def crumbs(items):
    links = ['<a href="index.html" data-i18n="breadcrumbHome">Home</a>']
    for label, href in items:
        if href:
            links.append(f'<a href="{h(href)}">{h(label)}</a>')
        else:
            links.append(f'<span aria-current="page">{h(label)}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(links) + "</nav>"


def product_card(product):
    d = discount(product)
    image = product["images"][0] if product["images"] else ""
    badges = ""
    if d:
        badges += f'<span class="discount">-{d}%</span>'
    if product["trending"]:
        badges += '<span class="discount" data-i18n="badgeTrending">Trending</span>'
    meta = []
    if product["rating"]:
        meta.append(f'<span aria-label="Rating {h(product["rating"])} out of 5">★ {h(product["rating"])}</span>')
    if product["reviewCount"]:
        meta.append(f'<span data-i18n="metaReviews">{h(format(product["reviewCount"], ","))} reviews</span>')
    if product["soldCount"]:
        meta.append(f'<span data-i18n="metaSold">{h(format(product["soldCount"], ","))} sold</span>')
    href = h(product["affiliateUrl"])
    return f"""<article class="product-card">
  <div class="card-media">
    {f'<img src="{h(image)}" alt="{h(product["title"])}" loading="lazy">' if image else ''}
    <div class="card-badges">{badges}</div>
  </div>
  <div class="card-body">
    <h3 class="card-title"><a href="product-{h(product['slug'])}.html">{h(product['title'])}</a></h3>
    {f'<div class="meta-row">{"".join(meta)}</div>' if meta else ''}
    <div class="card-price">
      <span class="price">{h(money(product['price'], product['currency']))}</span>
      {f'<span class="original">{h(money(product["originalPrice"], product["currency"]))}</span>' if product['originalPrice'] else ''}
    </div>
    <div class="card-foot">
      <span>{h(product['shipping'] or '')}</span>
      <a href="{href}" rel="nofollow noopener sponsored" target="_blank" data-i18n="ctaViewDeal">View deal →</a>
    </div>
  </div>
</article>"""


def grid(products, empty="No published products are available for this section yet.", key="all"):
    if not products:
        return f'<div data-live-grid="{h(key)}"><p class="notice" data-i18n="sectionEmpty">{h(empty)}</p></div>'
    return f'<div class="grid-products" data-live-grid="{h(key)}">' + "".join(product_card(p) for p in products) + "</div>"


def promo(banner):
    href = safe_internal_href(banner.get("href"))
    if not href:
        return ""
    return f"""<article class="promo">
  <div class="promo-media"><img src="{h(banner.get('image'))}" alt="{h(banner.get('title'))}" loading="lazy"></div>
  <div class="promo-body">
    <span class="eyebrow" data-i18n="promoEyebrow">Featured campaign</span>
    <h3>{h(banner.get('title'))}</h3>
    <p>{h(banner.get('subtitle'))}</p>
    <a class="card-link" href="{h(href)}" data-i18n="ctaExploreEdit">Explore this edit →</a>
  </div>
</article>"""


def website_schema():
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "alternateName": "Dealora AliExpress affiliate finds",
        "url": BASE,
        "description": TAGLINE,
        "inLanguage": ["en", "ar"],
    }


def breadcrumb_schema(items):
    elems = [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE}]
    for i, (label, href) in enumerate(items, start=2):
        url = BASE + (href or "index.html")
        elems.append({"@type": "ListItem", "position": i, "name": label, "item": url})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elems}


def layout(filename, title, description, body, *, active="", canonical="index.html", structured=None, noindex=False, lang="en"):
    canonical_url = BASE if filename == "index.html" else BASE + canonical
    dir_attr = "rtl" if lang == "ar" else "ltr"
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    schemas = [website_schema()]
    if structured:
        schemas.extend(structured)
    head = f"""<!doctype html>
<html lang="{lang}" dir="{dir_attr}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{h(title)}</title>
  <meta name="description" content="{h(description)}">
  <meta name="theme-color" content="#c8102e">
  <meta name="dealora-api" content="">
  {robots}
  <link rel="canonical" href="{h(canonical_url)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{h(SITE_NAME)}">
  <meta property="og:title" content="{h(title)}">
  <meta property="og:description" content="{h(description)}">
  <meta property="og:url" content="{h(canonical_url)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{h(title)}">
  <meta name="twitter:description" content="{h(description)}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Instrument+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/css/style.css">
  {"".join(schema_script(s) for s in schemas)}
  <script src="assets/js/app.js" defer></script>
</head>
<body>
  {header(active)}
  <main id="main">
{body}
  </main>
  {footer()}
</body>
</html>
"""
    cleaned = "\n".join(line.rstrip() for line in head.splitlines()) + "\n"
    (SITE / filename).write_text(cleaned, encoding="utf-8")


def page_hero(title, text, items=None):
    return f"""<section class="page-hero">
  <div class="container">
    {crumbs(items or [])}
    <h1>{h(title)}</h1>
    <p class="lede">{h(text)}</p>
  </div>
</section>"""


# --------------------------- homepage ---------------------------
featured = PUB_PRODUCTS[0] if PUB_PRODUCTS else None
latest = sorted(PUB_PRODUCTS, key=lambda p: p["createdAt"] or "", reverse=True)[:4]
trending = [p for p in PUB_PRODUCTS if p["trending"]][:4]
bestselling = sorted([p for p in PUB_PRODUCTS if p["soldCount"]], key=lambda p: p["soldCount"], reverse=True)[:4]
discounted = sorted([p for p in PUB_PRODUCTS if discount(p) > 0], key=lambda p: discount(p), reverse=True)[:8]
campaigns_section = ""
if BANNERS:
    campaigns_section = """<section class="section" aria-labelledby="promo-title">
  <div class="container">
    <div class="section-head"><div><h2 id="promo-title">Current campaigns</h2><p>Configured promotional edits, not guessed discounts.</p></div></div>
    <div class="promo-grid" data-live-promos>""" + "".join(promo(b) for b in BANNERS) + "</div>\n  </div>\n</section>"

if featured:
    hero_visual = f"""<aside class="hero-card" aria-label="Featured product">
  <div class="hero-media"><img src="{h(featured['images'][0] if featured['images'] else '')}" alt="{h(featured['title'])}" fetchpriority="high" decoding="async"></div>
  <div class="hero-meta">
    <span class="label">Featured find</span>
    <h2>{h(featured['title'])}</h2>
    <div class="price-line">
      <span class="price">{h(money(featured['price'], featured['currency']))}</span>
      {f'<span class="original">{h(money(featured["originalPrice"], featured["currency"]))}</span>' if featured['originalPrice'] else ''}
      {f'<span class="discount">-{discount(featured)}%</span>' if discount(featured) else ''}
    </div>
    <a class="card-link" href="{h(featured['affiliateUrl'])}" rel="nofollow noopener sponsored" target="_blank">View deal on AliExpress →</a>
  </div>
</aside>"""
else:
    hero_visual = '<aside class="hero-card"><p class="notice">No published products are available yet.</p></aside>'

category_cards = []
for cat in CATEGORIES:
    count = sum(1 for p in PUB_PRODUCTS if p["categorySlug"] == cat.get("slug"))
    category_cards.append(f"""<a class="category-card" href="products.html?category={h(cat.get('slug'))}">
  <div class="category-media"><img src="{h(cat.get('image'))}" alt="{h(cat.get('name'))} products" loading="lazy"></div>
  <strong>{h(cat.get('name'))}</strong>
  <small>{count} published</small>
</a>""")

home_lede = (
    "This static site publishes catalogue data imported from the official AliExpress "
    "integration. Checkout happens on AliExpress."
    if DATA_STATUS == "verified_official_import" and PUB_PRODUCTS
    else "This static site publishes only catalogue data imported from the official "
    "AliExpress integration. No verified products are published yet; the catalogue and "
    "deal sections will stay empty rather than show invented offers. Checkout happens "
    "on AliExpress."
)

home_body = f"""<section class="hero">
  <div class="container hero-grid">
    <div>
      <span class="eyebrow">{h(TAGLINE)}</span>
      <h1>AliExpress finds, <em>edited for real life.</em></h1>
      <p class="lede">{h(home_lede)}</p>
      <div class="actions">
        <a class="btn btn-primary" href="deals.html">Shop today's deals</a>
        <a class="btn btn-secondary" href="categories.html">Browse categories</a>
      </div>
      <div class="trust-row">
        <span>{icon('check')} {'Verified data fields only' if DATA_STATUS == 'verified_official_import' else 'Catalogue awaiting official import'}</span>
        <span>{icon('shield')} Clear affiliate disclosure</span>
        <span>{icon('globe')} International shopping</span>
      </div>
    </div>
    {hero_visual}
  </div>
</section>

<section class="section" aria-labelledby="categories-title">
  <div class="container">
    <div class="section-head">
      <div><h2 id="categories-title">Shop by category</h2><p>Start where your interest is.</p></div>
      <a href="categories.html">All categories →</a>
    </div>
    <div class="categories" data-live-categories>{''.join(category_cards)}</div>
  </div>
</section>

{campaigns_section}

<section class="section" aria-labelledby="deals-title">
  <div class="container">
    <div class="section-head">
      <div><h2 id="deals-title">Today's deals</h2><p>Products with verified original prices and a calculated discount.</p></div>
      <a href="deals.html">See all deals →</a>
    </div>
    {grid(discounted, 'No discounted products are published yet.', 'discounted')}
  </div>
</section>

<section class="section" aria-labelledby="popular-title">
  <div class="container">
    <div class="section-head">
      <div><h2 id="popular-title">Popular right now</h2><p>Items marked as trending in the catalog.</p></div>
      <a href="products.html">All products →</a>
    </div>
    {grid(trending, 'No trending products are published yet.', 'trending')}
  </div>
</section>

<section class="section" aria-labelledby="best-title">
  <div class="container">
    <div class="section-head">
      <div><h2 id="best-title">Best selling</h2><p>Ranked only where order-count data is available.</p></div>
      <a href="best-selling.html">Full ranking →</a>
    </div>
    {grid(bestselling, 'Reliable sales-count data is not available yet.', 'bestselling')}
  </div>
</section>

<section class="section" aria-labelledby="latest-title">
  <div class="container">
    <div class="section-head">
      <div><h2 id="latest-title">Recently added</h2><p>The newest published products in the feed.</p></div>
      <a href="products.html">Browse all →</a>
    </div>
    {grid(latest, key='latest')}
  </div>
</section>

<section class="info-band">
  <div class="container info-grid">
    <div class="info-item">{icon('globe')}<div><strong>International by design</strong><p>English and Arabic layouts, with prices shown in the catalog currency.</p></div></div>
    <div class="info-item">{icon('tag')}<div><strong>Tracking stays intact</strong><p>Outbound links use the configured affiliate URLs without rewriting their parameters.</p></div></div>
    <div class="info-item">{icon('shield')}<div><strong>AliExpress handles checkout</strong><p>Payment, shipping and fulfillment happen on AliExpress, not here.</p></div></div>
  </div>
</section>
"""
layout("index.html", f"{SITE_NAME} — Curated AliExpress finds", f"{TAGLINE}. Browse verified product data, current deals and categories with clear affiliate disclosure.", home_body, active="home")


# --------------------------- deals ---------------------------
layout(
    "deals.html",
    "Today's deals — " + SITE_NAME,
    "Products with a verified price reduction calculated from current and original catalog prices.",
    page_hero("Today's deals", "Every discount below is calculated from a current price and an original price present in the catalog. No discounts are invented.", [("Deals", "")])
    + '<section class="section"><div class="container">' + grid(discounted, "No discounted products are published yet.", "discounted") + "</div></section>",
    active="deals",
    canonical="deals.html",
    structured=[breadcrumb_schema([("Deals", "deals.html")])],
)

layout(
    "flash-deals.html",
    "Flash deals — " + SITE_NAME,
    "Time-limited campaign status depends on official affiliate data availability.",
    page_hero("Flash deals", "Flash deals require verified start/end times and campaign status from the affiliate feed. That data is not available in the current catalog, so no flash countdowns are shown.", [("Deals", "deals.html"), ("Flash deals", "")])
    + '<section class="section"><div class="container"><p class="notice">No active flash-deal campaign data has been supplied. The products below are simply currently discounted, not confirmed flash deals.</p>'
    + grid(discounted[:4], "No discounted products are published yet.", "discounted")
    + "</div></section>",
    active="deals",
    canonical="flash-deals.html",
    structured=[breadcrumb_schema([("Deals", "deals.html"), ("Flash deals", "flash-deals.html")])],
)

best = sorted([p for p in PUB_PRODUCTS if p["soldCount"]], key=lambda p: p["soldCount"], reverse=True)
layout(
    "best-selling.html",
    "Best-selling products — " + SITE_NAME,
    "Best sellers ranked by available order-count data only.",
    page_hero("Best-selling products", "A ranking is shown only when reliable order-count data is available from an official import. No ranking is published yet.", [("Best sellers", "")])
    + '<section class="section"><div class="container">' + grid(best, "Reliable sales-count data is not available yet.", "bestselling") + "</div></section>",
    active="bestselling",
    canonical="best-selling.html",
    structured=[breadcrumb_schema([("Best sellers", "best-selling.html")])],
)


# --------------------------- categories ---------------------------
cat_cards = []
for cat in CATEGORIES:
    count = sum(1 for p in PUB_PRODUCTS if p["categorySlug"] == cat.get("slug"))
    cat_cards.append(f"""<a class="category-card" href="products.html?category={h(cat.get('slug'))}">
  <div class="category-media"><img src="{h(cat.get('image'))}" alt="{h(cat.get('name'))} products" loading="lazy"></div>
  <strong>{h(cat.get('name'))}</strong>
  <small>{count} published</small>
</a>""")
layout(
    "categories.html",
    "Categories — " + SITE_NAME,
    "Browse published products by category.",
    page_hero("Categories", "Pick a category to narrow the catalog. Counts reflect only currently published products.", [("Categories", "")])
    + '<section class="section"><div class="container"><div class="categories" data-live-categories>' + "".join(cat_cards) + "</div></div></section>",
    active="categories",
    canonical="categories.html",
    structured=[breadcrumb_schema([("Categories", "categories.html")])],
)


# --------------------------- products listing ---------------------------
category_options = "".join(f'<option value="{h(c.get("slug"))}">{h(c.get("name"))}</option>' for c in CATEGORIES)
products_body = page_hero("All products", "Every currently published product in the catalog.", [("Products", "")])
products_body += f"""<section class="section"><div class="container">
  <form class="filters" id="catalog-filters" role="search">
    <label class="sr-only" for="catalog-q">Filter products</label>
    <input id="catalog-q" type="search" data-catalog-q placeholder="Filter by title or tag">
    <select data-catalog-category aria-label="Filter by category"><option value="">All categories</option>{category_options}</select>
  </form>
  <p class="result-count" data-result-count>{len(PUB_PRODUCTS)} results</p>
  <div data-catalog-grid>{grid(PUB_PRODUCTS)}</div>
  <noscript><p class="notice">JavaScript is disabled; the full product list above is still available.</p></noscript>
</div></section>"""
layout("products.html", "All products — " + SITE_NAME, "Browse all published AliExpress affiliate products.", products_body, active="", canonical="products.html", structured=[breadcrumb_schema([("Products", "products.html")])])


# --------------------------- product details ---------------------------
for product in PUB_PRODUCTS:
    cat = CAT_BY_ID.get(product["categoryId"])
    cat_name = cat.get("name") if cat else "Products"
    images = product["images"] or []
    main_image = images[0] if images else ""
    thumbs = "".join(
        f'<button type="button" data-gallery-thumb="{h(img)}" aria-label="Show image {i + 1}"><img src="{h(img)}" alt=""></button>'
        for i, img in enumerate(images[:4])
    )
    rating_bits = []
    if product["rating"]:
        rating_bits.append(f'<li><span>Rating</span><span>{h(product["rating"])} / 5</span></li>')
    if product["reviewCount"]:
        rating_bits.append(f'<li><span>Reviews</span><span>{h(format(product["reviewCount"], ","))}</span></li>')
    if product["soldCount"]:
        rating_bits.append(f'<li><span>Orders</span><span>{h(format(product["soldCount"], ","))}</span></li>')
    if product["shipping"]:
        rating_bits.append(f'<li><span>Shipping</span><span>{h(product["shipping"])}</span></li>')
    if product["storeName"]:
        rating_bits.append(f'<li><span>Store</span><span>{h(product["storeName"])}</span></li>')
    variant_bits = ""
    if product["variants"]:
        groups = []
        for v in product["variants"]:
            options = " ".join(f'<span class="chip">{h(o.get("label"))}</span>' for o in v.get("options", []))
            groups.append(f'<h3>{h(v.get("name"))}</h3><div class="chip-row">{options}</div>')
        variant_bits = '<section class="section"><div class="container prose"><h2>Options</h2>' + "".join(groups) + "</div></section>"
    tags = "".join(f'<span class="chip">{h(t)}</span>' for t in product["tags"])
    detail_body = f"""<section class="page-hero"><div class="container">
    {crumbs([(cat_name, "products.html?category=" + (cat.get("slug") if cat else "")), (product["title"], "")])}
  </div></section>
<section class="section"><div class="container detail-grid">
  <div class="gallery">
    <figure><img data-gallery-main src="{h(main_image)}" alt="{h(product['title'])}"></figure>
    {thumbs}
  </div>
  <aside class="detail-panel">
    <span class="eyebrow">{h(cat_name)}</span>
    <h1>{h(product['title'])}</h1>
    <div class="price-line">
      <span class="price">{h(money(product['price'], product['currency']))}</span>
      {f'<span class="original">{h(money(product["originalPrice"], product["currency"]))}</span>' if product['originalPrice'] else ''}
      {f'<span class="discount">-{discount(product)}%</span>' if discount(product) else ''}
    </div>
    <ul class="detail-list">{''.join(rating_bits)}</ul>
    <div class="chip-row">{tags}</div>
    <a class="btn btn-primary" href="{h(product['affiliateUrl'])}" rel="nofollow noopener sponsored" target="_blank">View deal on AliExpress →</a>
    <p class="footer-note" style="margin-top:1rem;font-size:.78rem">Affiliate link. We may earn a commission if you buy through this link. You pay AliExpress' listed price.</p>
  </aside>
</div></section>
<section class="section"><div class="container prose">
  <h2>About this product</h2>
  <p>{h(product['description'] or product['shortDescription'])}</p>
  <p class="notice">Detailed customer reviews are not included in the available affiliate data. The rating and review count above are shown only when supplied.</p>
</div></section>
{variant_bits}"""
    product_schema = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product["title"],
        "description": product["description"] or product["shortDescription"],
        "image": product["images"],
        "brand": {"@type": "Brand", "name": product["storeName"]} if product["storeName"] else None,
        "offers": {
            "@type": "Offer",
            "price": product["price"],
            "priceCurrency": product["currency"],
            "url": product["affiliateUrl"],
        },
    }
    if product["rating"] and product["reviewCount"]:
        product_schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": product["rating"],
            "reviewCount": product["reviewCount"],
        }
    product_schema = {k: v for k, v in product_schema.items() if v is not None}
    slug = product["slug"]
    layout(
        f"product-{slug}.html",
        f"{product['title']} — {SITE_NAME}",
        (product["shortDescription"] or product["description"] or product["title"])[:155],
        detail_body,
        canonical=f"product-{slug}.html",
        structured=[breadcrumb_schema([(cat_name, "products.html?category=" + (cat.get("slug") if cat else "")), (product["title"], f"product-{slug}.html")]), product_schema],
    )


# Statically generated product files from the earlier demo catalogue must not
# keep serving invented product data. Keep the URLs as honest unavailable pages.
expected_product_files = {f"product-{p['slug']}.html" for p in PUB_PRODUCTS}
for stale_file in sorted(SITE.glob("product-*.html")):
    if stale_file.name in expected_product_files:
        continue
    unavailable_body = page_hero("Product unavailable", "This page is no longer backed by verified official affiliate data.", [("Products", "products.html"), ("Unavailable", "")])
    unavailable_body += """<section class="section"><div class="container prose">
  <p class="notice">The earlier sample product data on this page was not sourced from the official AliExpress integration and has been removed. No price, rating, review count, sales count, shipping promise or affiliate URL is published here.</p>
  <p><a class="btn btn-primary" href="products.html">Browse the current catalogue</a></p>
</div></section>"""
    layout(stale_file.name, "Product unavailable — " + SITE_NAME, "This product is not available because no verified official catalogue data is published.", unavailable_body, canonical=stale_file.name, noindex=True)


# --------------------------- search ---------------------------
search_body = page_hero("Search", "Search the published catalog by title, tag or description.", [("Search", "")])
search_body += """<section class="section"><div class="container">
  <form class="filters" data-search-form role="search">
    <input type="search" name="q" placeholder="Search products" aria-label="Search products" data-i18n="search">
    <button class="btn btn-primary" type="submit">Search</button>
  </form>
  <p class="result-count" data-result-count>Loading catalog…</p>
  <div data-search-results><p class="notice">Product results are rendered from the current catalog when JavaScript is enabled.</p></div>
</div></section>"""
layout("search.html", "Search — " + SITE_NAME, "Search published AliExpress affiliate products.", search_body, canonical="search.html", noindex=True)


# --------------------------- editorial / legal ---------------------------
about_body = page_hero("About " + SITE_NAME, "A curated layer over AliExpress affiliate data.", [("About", "")])
about_body += """<section class="section"><div class="container prose">
  <h2>What this site is</h2>
  <p>Dealora is an independent affiliate publication. We organise product and deal information from available affiliate data into a clearer browsing experience. We do not sell, ship, or fulfill products.</p>
  <h2>How purchasing works</h2>
  <p>When you choose a product, you leave this site and complete your purchase on AliExpress. AliExpress handles payment, shipping, returns and customer service according to its own terms.</p>
  <h2>How we make money</h2>
  <p>Some links are affiliate links. If you make a purchase through them, we may receive a commission at no additional cost to you. Prices and availability are controlled by AliExpress sellers and can change.</p>
  <h2>Data accuracy</h2>
  <p>We show product fields only when they are present in a verified official import. We do not invent prices, discounts, ratings, review counts, sales counts or shipping promises. When no verified catalogue has been published, product sections remain empty.</p>
</div></section>"""
layout("about.html", "About — " + SITE_NAME, "Learn how this independent AliExpress affiliate publication works.", about_body, active="about", canonical="about.html", structured=[breadcrumb_schema([("About", "about.html")])])

contact_body = page_hero("Contact", "Get in touch about the publication.", [("Contact", "")])
contact_body += """<section class="section"><div class="container prose">
  <div class="contact-card">
    <h2>Contact details</h2>
    <p>A public contact email has not been configured in the catalog yet. Contact details can be added from the private admin dashboard once it is deployed.</p>
    <p>For order, payment, shipping or return questions, contact AliExpress directly through the order page on AliExpress.</p>
  </div>
</div></section>"""
layout("contact.html", "Contact — " + SITE_NAME, "Contact information for the Dealora affiliate publication.", contact_body, canonical="contact.html", structured=[breadcrumb_schema([("Contact", "contact.html")])])

disclosure_body = page_hero("Affiliate disclosure", "How affiliate links work on this site.", [("Affiliate disclosure", "")])
disclosure_body += """<section class="section"><div class="container prose">
  <h2>Disclosure</h2>
  <p>Some links on this site are affiliate links. If you click them and make a purchase, we may earn a commission from AliExpress at no additional cost to you.</p>
  <h2>What this means</h2>
  <p>Affiliate commissions help fund the site. They do not change the price you pay on AliExpress. We do not place orders, process payments or ship products.</p>
  <h2>Independence</h2>
  <p>This site is not owned or operated by AliExpress. Product names, images and prices belong to their respective sellers and AliExpress.</p>
</div></section>"""
layout("affiliate-disclosure.html", "Affiliate disclosure — " + SITE_NAME, "Our affiliate relationship with AliExpress and how it affects you.", disclosure_body, canonical="affiliate-disclosure.html", structured=[breadcrumb_schema([("Affiliate disclosure", "affiliate-disclosure.html")])])

privacy_body = page_hero("Privacy policy", "What this static public site does and does not do.", [("Privacy", "")])
privacy_body += """<section class="section"><div class="container prose">
  <h2>Information on this site</h2>
  <p>This GitHub Pages site is static. It does not operate a checkout, require an account, or collect payment information.</p>
  <h2>External links</h2>
  <p>When you follow an affiliate link, AliExpress may set cookies or collect information under its own privacy policy. We do not control those practices.</p>
  <h2>Language preference</h2>
  <p>Your language choice is stored locally in your browser to keep the interface in English or Arabic. It is not sent to a server by this site.</p>
  <h2>Contact</h2>
  <p>No public contact email is configured yet. Once configured in the private admin, it will be published here.</p>
</div></section>"""
layout("privacy.html", "Privacy policy — " + SITE_NAME, "Privacy practices for the static public affiliate site.", privacy_body, canonical="privacy.html", structured=[breadcrumb_schema([("Privacy", "privacy.html")])])

terms_body = page_hero("Terms and conditions", "Terms for using this affiliate publication.", [("Terms", "")])
terms_body += """<section class="section"><div class="container prose">
  <h2>No store or checkout</h2>
  <p>This site is a product discovery and affiliate publication. It is not an independent online store. Purchases are made on AliExpress.</p>
  <h2>Product information</h2>
  <p>We publish product fields only when supplied by the available catalog. Prices, discounts, ratings and availability can change on AliExpress without notice.</p>
  <h2>Affiliate links</h2>
  <p>Outbound links may be affiliate links. You should review AliExpress terms before making a purchase.</p>
  <h2>Intellectual property</h2>
  <p>Product names, images and trademarks belong to their respective owners. This site uses them for affiliate product discovery.</p>
</div></section>"""
layout("terms.html", "Terms and conditions — " + SITE_NAME, "Terms for using this AliExpress affiliate publication.", terms_body, canonical="terms.html", structured=[breadcrumb_schema([("Terms", "terms.html")])])

layout("404.html", "Page not found — " + SITE_NAME, "The requested page was not found.", page_hero("Page not found", "The page you requested is not available. Try the homepage or browse the catalog.", [("Not found", "")]) + '<section class="section"><div class="container"><a class="btn btn-primary" href="index.html">Go home</a></div></section>', canonical="404.html", noindex=True)


# --------------------------- public data + discovery ---------------------------
public_catalog = {
    "siteName": SITE_NAME,
    "tagline": TAGLINE,
    "currency": SETTINGS.get("currency") or "USD",
    "dataStatus": DATA_STATUS,
    "publishedProductCount": len(PUB_PRODUCTS),
    "categories": [
        {"id": c.get("id"), "name": c.get("name"), "slug": c.get("slug"), "description": c.get("description"), "image": c.get("image")}
        for c in CATEGORIES
    ],
    "banners": BANNERS,
    "products": PUB_PRODUCTS,
}
(SITE / "data" / "catalog.json").write_text(json.dumps(public_catalog, ensure_ascii=False, indent=2), encoding="utf-8")

pages = [
    ("", "1.0"),
    ("deals.html", "0.8"),
    ("best-selling.html", "0.7"),
    ("categories.html", "0.8"),
    ("products.html", "0.9"),
    ("about.html", "0.5"),
    ("contact.html", "0.4"),
    ("affiliate-disclosure.html", "0.5"),
    ("privacy.html", "0.3"),
    ("terms.html", "0.3"),
]
pages += [(f"product-{p['slug']}.html", "0.6") for p in PUB_PRODUCTS]
urls = "".join(
    f'  <url><loc>{BASE}{path}</loc><priority>{priority}</priority></url>\n'
    for path, priority in pages
)
(SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n", encoding="utf-8")
(SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /data/\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")

print(f"Rendered {len(list(SITE.glob('*.html')))} HTML pages and {len(PUB_PRODUCTS)} published products.")
