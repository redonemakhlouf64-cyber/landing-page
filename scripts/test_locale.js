#!/usr/bin/env node
"use strict";

/* Local-only unit test for the landing page locale resolver.
   Extracts the actual parseLang function from app.js and tests it.
   No browser, no network. */
const fs = require("fs");

const appJs = fs.readFileSync(
  require("path").resolve(__dirname, "../site/assets/js/app.js"),
  "utf8",
);

// Verify parseLang exists in app.js source.
if (!/function parseLang\(value\)/.test(appJs)) {
  console.error("FAIL: parseLang function not found in app.js");
  process.exit(1);
}

// Extract and eval the actual parseLang function body.
const m = appJs.match(/function parseLang\(value\)\s*\{([^}]*)\}/);
if (!m) {
  console.error("FAIL: could not extract parseLang body from app.js");
  process.exit(1);
}
const parseLang = new Function("value", m[1].trim());

let failures = 0;
function assert(actual, expected, msg) {
  const ok = actual === expected;
  if (!ok) failures++;
  console.log(
    (ok ? "PASS" : "FAIL") + " " + msg +
    " (expected " + JSON.stringify(expected) + ", got " + JSON.stringify(actual) + ")"
  );
}

assert(parseLang("ar"), "ar", "parseLang accepts ar");
assert(parseLang("en"), "en", "parseLang accepts en");
assert(parseLang("AR"), "", "parseLang rejects uppercase AR");
assert(parseLang("fr"), "", "parseLang rejects unsupported locale");
assert(parseLang(""), "", "parseLang rejects empty string");
assert(parseLang(null), "", "parseLang rejects null");
assert(parseLang(undefined), "", "parseLang rejects undefined");
assert(parseLang("  ar  "), "", "parseLang rejects padded ar (no trim)");

if (failures > 0) {
  console.log("\n" + failures + " test(s) failed");
  process.exit(1);
}
console.log("\nAll parseLang tests passed");
