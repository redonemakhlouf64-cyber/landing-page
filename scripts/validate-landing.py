#!/usr/bin/env python3
"""Validate the static landing site's honesty and link safety.

This is a local quality gate. It does not deploy or contact external services.
"""
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter
import json
import math
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://redonemakhlouf64-cyber.github.io/landing-page/"
ALLOWED_SR_ONLY = {"Search products", "Filter products"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SENSITIVE_FIELDS = {
    "originalPrice",
    "rating",
    "reviewCount",
    "soldCount",
    "shipping",
    "storeName",
    "variants",
}

failures = []


def check(condition, message):
    if not condition:
        failures.append(message)


def lowered_for(value):
    return value.lower()


def is_aliexpress_https(value):
    try:
        parsed = urlparse(str(value or ""))
        if parsed.username or parsed.password or parsed.port not in (None, 443):
            return False
    except (TypeError, ValueError):
        return False
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host:
        return False
    return host == "aliexpress.com" or host.endswith(".aliexpress.com")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def is_non_negative_integer(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def valid_variants(value):
    if not isinstance(value, list) or not value:
        return False
    for variant in value:
        if not isinstance(variant, dict) or not isinstance(variant.get("name"), str) or not variant["name"]:
            return False
        if not isinstance(variant.get("options"), list):
            return False
        for option in variant["options"]:
            if not isinstance(option, dict) or not isinstance(option.get("label"), str) or not option["label"]:
                return False
            if "priceDelta" in option and not is_number(option["priceDelta"]):
                return False
    return True


catalog = json.loads((SITE / "data" / "catalog.json").read_text(encoding="utf-8"))
check(isinstance(catalog, dict), "catalog root must be an object")
catalog = catalog if isinstance(catalog, dict) else {}
products = catalog.get("products", [])
check(isinstance(products, list), "catalog products must be a list")
products = products if isinstance(products, list) else []
check(
    catalog.get("dataStatus") in {"verified_official_import", "awaiting_official_import"},
    "catalog dataStatus is missing or unknown",
)
check(
    isinstance(catalog.get("publishedProductCount"), int)
    and not isinstance(catalog.get("publishedProductCount"), bool)
    and catalog.get("publishedProductCount") == len(products),
    "publishedProductCount does not match products length",
)

for product in products:
    check(isinstance(product, dict), "catalog product entry must be an object")
    if not isinstance(product, dict):
        continue
    product_id = product.get("id") or "<unknown>"
    check(bool(product.get("sourceProductId")), f"product {product_id} has no sourceProductId")
    check(is_aliexpress_https(product.get("sourceUrl")), f"product {product_id} has an unverified sourceUrl")
    check(is_aliexpress_https(product.get("affiliateUrl")), f"product {product_id} has an unsafe affiliateUrl")
    check(is_number(product.get("price")) and product["price"] > 0, f"product {product_id} has no positive finite price")
    check(isinstance(product.get("currency"), str) and len(product["currency"]) == 3, f"product {product_id} has no 3-letter currency")
    check(bool(SLUG_RE.fullmatch(str(product.get("slug") or ""))), f"product {product_id} has no safe slug")

    reviewed = product.get("reviewedFields", [])
    check(isinstance(reviewed, list), f"product {product_id} reviewedFields must be a list")
    reviewed = set(reviewed) if isinstance(reviewed, list) else set()
    check(reviewed <= SENSITIVE_FIELDS, f"product {product_id} has unknown reviewedFields")

    for field in sorted(SENSITIVE_FIELDS):
        value = product.get(field)
        if value is None or value == "" or value == []:
            continue
        check(field in reviewed, f"product {product_id} publishes unreviewed field {field}")
        if field == "originalPrice":
            check(is_number(value) and value > product.get("price", 0), f"product {product_id} has an invalid originalPrice")
        elif field == "rating":
            check(is_number(value) and 0 <= value <= 5, f"product {product_id} has an out-of-range rating")
        elif field in {"reviewCount", "soldCount"}:
            check(is_non_negative_integer(value), f"product {product_id} has an invalid {field}")
        elif field == "variants":
            check(valid_variants(value), f"product {product_id} has invalid variants")
        else:
            check(isinstance(value, str), f"product {product_id} has invalid {field}")

html_files = sorted(SITE.glob("*.html"))
for path in html_files:
    text = path.read_text(encoding="utf-8")
    lowered = text.lower()
    for pattern in ("href=\"javascript:", "href='javascript:", "href=\"data:", "href='data:", " onmouseover=", " onerror="):
        check(pattern not in lowered, f"{path.name} contains unsafe markup: {pattern}")
    for claim in ("★", " reviews<", " sold<", "Free shipping", "Up to 60%", "from $24", "Verified 4."):
        check(claim not in text, f"{path.name} contains an unverifiable product claim: {claim}")

    check(
        re.search(r'<html[^>]*\blang="(?:en|ar)"', text) is not None,
        f"{path.name} is missing an explicit supported html lang",
    )
    check(
        re.search(r'<html[^>]*\bdir="(?:ltr|rtl)"', text) is not None,
        f"{path.name} is missing an explicit html direction",
    )
    check(
        'class="skip-link" href="#main"' in text and '<main id="main">' in text,
        f"{path.name} has a broken or missing skip link",
    )
    check(len(re.findall(r"<h1\b", text)) == 1, f"{path.name} must have exactly one h1")
    check('href="#"' not in text, f"{path.name} contains a placeholder link")

    canonical = re.findall(r'<link\b[^>]*rel="canonical"[^>]*href="([^"]+)"', text)
    check(len(canonical) == 1, f"{path.name} must have exactly one canonical link")
    if canonical:
        expected = BASE if path.name == "index.html" else BASE + path.name
        check(canonical[0] == expected, f"{path.name} has an unexpected canonical URL")
        parsed = urlparse(canonical[0])
        check(
            parsed.scheme == "https" and not parsed.query and not parsed.fragment,
            f"{path.name} canonical must be a clean absolute HTTPS URL",
        )
        og_urls = re.findall(r'<meta\b[^>]*property="og:url"[^>]*content="([^"]+)"', text)
        check(
            len(og_urls) == 1 and og_urls[0] == canonical[0],
            f"{path.name} og:url must match its canonical URL",
        )

    for hidden_text in re.findall(r'<[^>]*class="sr-only"[^>]*>(.*?)</', text, re.S):
        visible = re.sub(r"<[^>]+>", "", hidden_text).strip()
        check(
            visible in ALLOWED_SR_ONLY,
            f"{path.name} contains undisclosed visually hidden text: {visible!r}",
        )

    ids = re.findall(r'\bid="([^"]+)"', text)
    duplicate_ids = [value for value, count in Counter(ids).items() if count > 1]
    check(not duplicate_ids, f"{path.name} has duplicate ids: {', '.join(sorted(duplicate_ids))}")

    for image_tag in re.findall(r"<img\b[^>]*>", text):
        check("alt=" in image_tag, f"{path.name} has an image without alt text")
    for button_tag in re.findall(r"<button\b[^>]*>.*?</button>", text, re.S):
        visible_name = re.sub(r"<[^>]+>", "", button_tag).strip()
        check(
            "aria-label=" in button_tag or bool(visible_name),
            f"{path.name} has an unnamed button",
        )

    labelled = set(re.findall(r'<label\b[^>]*\bfor="([^"]+)"[^>]*>', text))
    hidden_labels = set(
        re.findall(r'<label\b[^>]*\bfor="([^"]+)"[^>]*\bhidden\b[^>]*>', text)
    )
    for input_tag in re.findall(r"<input\b[^>]*>", text):
        input_id = re.search(r'\bid="([^"]+)"', input_tag)
        accessible_name = "aria-label=" in input_tag or (
            bool(input_id) and input_id.group(1) in labelled - hidden_labels
        )
        check(accessible_name, f"{path.name} has an input without an accessible label")

sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
if not products:
    check("/product-" not in sitemap, "sitemap lists product pages while no verified products are published")

expected_product_files = {
    f"product-{product['slug']}.html"
    for product in products
    if isinstance(product, dict) and SLUG_RE.fullmatch(str(product.get("slug") or ""))
}
for path in SITE.glob("product-*.html"):
    if path.name in expected_product_files:
        continue
    text = path.read_text(encoding="utf-8")
    check('content="noindex,follow"' in text, f"{path.name} must be noindex while unverified")
    check('"@type": "Product"' not in text, f"{path.name} must not emit Product structured data")
    check('<span class="price">' not in lowered_for(text), f"{path.name} still contains price markup")
    check('"pricecurrency"' not in lowered_for(text), f"{path.name} still contains offer structured data")

app_js = (SITE / "assets" / "js" / "app.js").read_text(encoding="utf-8")
for helper in (
    "function safeHref",
    "function safeImageUrl",
    "function safeLocalPage",
    "function isAliExpressUrl",
    "function finiteNumber",
    "REVIEWED_FIELDS =",
    "function safeReviewedFields",
    "function safeVariants",
    "function sanitizeLiveProduct",
    'URLSearchParams(window.location.search)',
    'params.get("lang")',
    "awaiting_official_import",
    "if (!catalogFiltersInitialised)",
    "function preserveLang",
):
    check(helper in app_js, f"app.js is missing {helper}")

css = (SITE / "assets" / "css" / "style.css").read_text(encoding="utf-8")
check("[dir=\"rtl\"]" in css, "style.css must define [dir=\"rtl\"] rules for RTL layout")
render_py = (ROOT / "scripts" / "render.py").read_text(encoding="utf-8")
check("def layout(filename, title, description, body, *, active=\"\", canonical=\"index.html\", structured=None, noindex=False, lang=\"en\")" in render_py,
      "render.py layout() must accept a lang parameter to vary html lang/dir per locale")

# Every data-i18n key used in HTML must exist in both en and ar blocks of app.js I18N.
used_keys = set()
for path in SITE.glob("*.html"):
    used_keys.update(re.findall(r'data-i18n="([^"]+)"', path.read_text(encoding="utf-8")))

def i18n_block(locale):
    pattern = locale + r":\s*\{"
    m = re.search(pattern, app_js)
    if not m:
        return ""
    start = m.end()
    # Find the matching closing brace for this top-level locale object.
    depth = 1
    i = start
    while i < len(app_js) and depth > 0:
        c = app_js[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    return app_js[start:i]

for locale in ("en", "ar"):
    block = i18n_block(locale)
    check(bool(block), f"app.js must define an I18N {locale} block")
    for key in sorted(used_keys):
        check(f"{key}:" in block, f"I18N key {key!r} must be defined for {locale}")

index_text = (SITE / "index.html").read_text(encoding="utf-8")
if products and catalog.get("dataStatus") == "verified_official_import":
    check(
        "No verified products are published yet" not in index_text,
        "homepage still claims no verified products after verified products were published",
    )
else:
    check(
        "No verified products are published yet" in index_text,
        "homepage must show an honest empty-state claim while no verified products exist",
    )

if failures:
    print("Landing validation FAILED")
    for failure in failures:
        print(" - " + failure)
    sys.exit(1)

print(f"Landing validation PASS: {len(html_files)} HTML pages, {len(products)} verified products.")
