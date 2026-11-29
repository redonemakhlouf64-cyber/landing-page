#!/usr/bin/env python3
"""Unit tests for render.py pure functions. Local-only, no external services."""
import sys
import os
import unittest

sys.path.insert(0, os.path.dirname(__file__))

from render import (
    https_url,
    safe_slug,
    finite_number,
    non_negative_integer,
    safe_string,
    safe_variants,
    safe_internal_href,
)


class TestHttpsUrl(unittest.TestCase):
    def test_accepts_valid_https(self):
        self.assertEqual(
            https_url("https://www.aliexpress.com/item/123.html"),
            "https://www.aliexpress.com/item/123.html",
        )

    def test_rejects_http(self):
        self.assertEqual(https_url("http://www.aliexpress.com/item/123.html"), "")

    def test_rejects_missing_host(self):
        self.assertEqual(https_url("https://"), "")
        self.assertEqual(https_url(""), "")

    def test_rejects_credentials(self):
        self.assertEqual(https_url("https://user:pass@example.com/"), "")

    def test_rejects_non_443_port(self):
        self.assertEqual(https_url("https://example.com:8080/"), "")

    def test_allowlist(self):
        self.assertEqual(
            https_url("https://sub.aliexpress.com/", allowed_hosts=["aliexpress.com"]),
            "https://sub.aliexpress.com/",
        )
        self.assertEqual(https_url("https://evil.com/", allowed_hosts=["aliexpress.com"]), "")


class TestSafeSlug(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(
            safe_slug("aurora-anc-wireless-headphones"),
            "aurora-anc-wireless-headphones",
        )

    def test_invalid(self):
        self.assertEqual(safe_slug("Not A Slug!"), "")
        self.assertEqual(safe_slug(""), "")
        self.assertEqual(safe_slug(None), "")


class TestFiniteNumber(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(finite_number(19.99), 19.99)
        self.assertEqual(finite_number(0), 0)

    def test_invalid(self):
        self.assertIsNone(finite_number(None))
        self.assertIsNone(finite_number("19.99"))
        self.assertIsNone(finite_number(True))
        self.assertIsNone(finite_number(float("inf")))
        self.assertIsNone(finite_number(float("nan")))


class TestNonNegativeInteger(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(non_negative_integer(5), 5)
        self.assertEqual(non_negative_integer(0), 0)

    def test_invalid(self):
        self.assertIsNone(non_negative_integer(-1))
        self.assertIsNone(non_negative_integer(3.5))
        self.assertIsNone(non_negative_integer(True))
        self.assertIsNone(non_negative_integer(None))


class TestSafeString(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(safe_string("hello"), "hello")

    def test_invalid(self):
        self.assertEqual(safe_string(None), "")
        self.assertEqual(safe_string(123), "")


class TestSafeVariants(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(
            safe_variants(
                [{"name": "Color", "options": [{"label": "Red"}, {"label": "Blue", "priceDelta": 5}]}]
            ),
            [{"name": "Color", "options": [{"label": "Red"}, {"label": "Blue", "priceDelta": 5}]}],
        )

    def test_rejects_invalid(self):
        self.assertEqual(safe_variants("not a list"), [])
        self.assertEqual(safe_variants([{"name": "", "options": []}]), [])
        self.assertEqual(safe_variants([{"name": "Color", "options": [{"label": ""}]}]), [])
        self.assertEqual(safe_variants(None), [])


class TestSafeInternalHref(unittest.TestCase):
    def test_accepts_relative(self):
        self.assertEqual(safe_internal_href("/deals"), "deals.html")
        self.assertEqual(safe_internal_href("/products"), "products.html")
        self.assertEqual(
            safe_internal_href("/products?category=electronics"),
            "products.html?category=electronics",
        )

    def test_rejects_unknown_path(self):
        self.assertEqual(safe_internal_href("/unknown"), "")

    def test_rejects_external(self):
        self.assertEqual(safe_internal_href("https://example.com/"), "")
        self.assertEqual(safe_internal_href("//example.com/"), "")
        self.assertEqual(safe_internal_href("javascript:alert(1)"), "")
        self.assertEqual(safe_internal_href(""), "")
        self.assertEqual(safe_internal_href(None), "")


if __name__ == "__main__":
    unittest.main()
