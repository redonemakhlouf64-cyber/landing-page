(function () {
  "use strict";

  var catalog = null;
  var apiBase = document.querySelector('meta[name="dealora-api"]')?.getAttribute("content") || "";

  var I18N = {
    en: {
      home: "Home", deals: "Deals", categories: "Categories", search: "Search products",
      viewAll: "View all", viewDeal: "View deal on AliExpress", about: "About", contact: "Contact",
      navHome: "Home", navDeals: "Deals", navCategories: "Categories", navBestselling: "Best sellers", navAbout: "About", navContact: "Contact",
      brandName: "Dealora", announcement: "", skipContent: "Skip to content", openMenu: "Open menu",
      searchLabel: "Search products",
      footerExplore: "Explore", footerTodaysDeals: "Today's deals", footerFlashDeals: "Flash deals",
      footerBestselling: "Best sellers", footerCategories: "Categories", footerAllProducts: "All products",
      footerCompany: "Company", footerSearch: "Search", footerPolicies: "Policies",
      footerAffiliateDisclosure: "Affiliate disclosure", footerPrivacyPolicy: "Privacy policy", footerTerms: "Terms and conditions",
      footerNote: "An independent AliExpress affiliate publication. We help you find products; AliExpress handles checkout, payment and fulfillment.",
      footerAffiliateNote: "Some links are affiliate links. We may earn a commission at no additional cost to you.",
      footerCopyright: "© 2026 Dealora. Independent affiliate publication.",
      footerNotAliExpress: "Not an AliExpress-owned website. Product data is sourced from available affiliate feeds.",
      badgeTrending: "Trending", metaReviews: " reviews", metaSold: " sold",
      ctaViewDeal: "View deal →", ctaDestinationUnavailable: "Destination unavailable",
      breadcrumbHome: "Home", sectionEmpty: "No published products are available for this section yet.",
      promoEyebrow: "Featured campaign", ctaExploreEdit: "Explore this edit →"
    },
    ar: {
      home: "الرئيسية", deals: "العروض", categories: "الفئات", search: "ابحث عن المنتجات",
      viewAll: "عرض الكل", viewDeal: "عرض العرض على علي إكسبريس", about: "من نحن", contact: "اتصل بنا",
      navHome: "الرئيسية", navDeals: "العروض", navCategories: "الفئات", navBestselling: "الأكثر مبيعاً", navAbout: "من نحن", navContact: "اتصل بنا",
      brandName: "ديوراه", announcement: "", skipContent: "انتقال إلى المحتوى", openMenu: "فتح القائمة",
      searchLabel: "ابحث عن المنتجات",
      footerExplore: "استكشف", footerTodaysDeals: "عروض اليوم", footerFlashDeals: "عروض سريعة",
      footerBestselling: "الأكثر مبيعاً", footerCategories: "الفئات", footerAllProducts: "جميع المنتجات",
      footerCompany: "الشركة", footerSearch: "البحث", footerPolicies: "السياسات",
      footerAffiliateDisclosure: "إفصاح الشراكة بالعمولة", footerPrivacyPolicy: "سياسة الخصوصية", footerTerms: "الشروط والأحكام",
      footerNote: "نشر مستقل للتسويق بالعمولة على علي إكسبريس. نساعدك في العثور على المنتجات؛ تتعامل علي إكسبريس مع الدفع والشحن والتوصيل.",
      footerAffiliateNote: "بعض الروابط روابط بالعمولة. قد نربح عمولة بدون تكلفة إضافية عليك.",
      footerCopyright: "© 2026 ديوراه. نشرة تابعة مستقلة.",
      footerNotAliExpress: "ليست موقعًا مملوكًا لعلي إكسبريس. بيانات المنتجات من مصادرheer متاحة.",
      badgeTrending: "رائج", metaReviews: " مراجعة", metaSold: " مباع",
      ctaViewDeal: "عرض الصفقة →", ctaDestinationUnavailable: "الوجهة غير متوفرة",
      breadcrumbHome: "الرئيسية", sectionEmpty: "لا توجد منتجات منشورة لهذا القسم بعد.",
      promoEyebrow: "حملة مميزة", ctaExploreEdit: "استعرض هذا الاختيار →"
    }
  };

  function parseLang(value) {
    return value === "ar" || value === "en" ? value : "";
  }

  function setLang(lang) {
    var resolved = parseLang(lang) || "en";
    var dict = I18N[resolved];
    document.documentElement.lang = resolved;
    document.documentElement.dir = resolved === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-i18n]").forEach(function (node) {
      var key = node.getAttribute("data-i18n");
      if (dict[key]) node.textContent = dict[key];
    });
    var toggle = document.querySelector("[data-lang-toggle]");
    if (toggle) {
      toggle.setAttribute("aria-label", resolved === "ar" ? "Switch to English" : "التبديل إلى العربية");
      toggle.textContent = resolved === "ar" ? "EN" : "ع";
    }
    try { localStorage.setItem("dealora-lang", resolved); } catch (e) {}
  }

  function initLang() {
    var params = new URLSearchParams(window.location.search);
    var requested = parseLang(params.get("lang"));
    var saved = null;
    try { saved = localStorage.getItem("dealora-lang"); } catch (e) {}
    setLang(requested || parseLang(saved) || parseLang(document.documentElement.lang) || "en");
    preserveLang();
    document.querySelectorAll("[data-lang-toggle]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        setLang(document.documentElement.lang === "ar" ? "en" : "ar");
        preserveLang();
      });
    });
  }

  function preserveLang() {
    var params = new URLSearchParams(window.location.search);
    var lang = params.get("lang");
    if (!lang || (lang !== "en" && lang !== "ar")) return;
    document.querySelectorAll("a[href]").forEach(function (a) {
      var href = a.getAttribute("href");
      if (!href || href.indexOf("#") === 0 || href.indexOf("http") === 0 || href.indexOf("//") === 0 || href.indexOf("mailto:") === 0 || href.indexOf("tel:") === 0) return;
      try {
        var url = new URL(href, window.location.href);
        if (url.origin !== window.location.origin) return;
      } catch (e) { return; }
      var sep = href.indexOf("?") >= 0 ? "&" : "?";
      if (href.indexOf("lang=") < 0) {
        a.setAttribute("href", href + sep + "lang=" + lang);
      }
    });
  }

  function initMenu() {
    var btn = document.querySelector("[data-menu-btn]");
    var panel = document.querySelector("[data-mobile-panel]");
    if (!btn || !panel) return;
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
      panel.hidden = open;
      if (!open) {
        var input = panel.querySelector("input");
        if (input) input.focus();
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") {
        btn.setAttribute("aria-expanded", "false");
        panel.hidden = true;
        btn.focus();
      }
    });
  }

  function initSearchForms() {
    document.querySelectorAll("[data-search-form]").forEach(function (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var input = form.querySelector('input[type="search"]');
        var q = input && input.value.trim();
        window.location.href = "search.html" + (q ? "?q=" + encodeURIComponent(q) : "");
      });
    });
  }

  function loadCatalog() {
    return fetch("data/catalog.json").then(function (r) {
      if (!r.ok) throw new Error("catalog unavailable");
      return r.json();
    }).then(function (data) {
      catalog = data;
      return data;
    }).catch(function () { return null; });
  }

  function money(value, currency) {
    var amount = finiteNumber(value);
    var code = String(currency || "");
    if (amount === null || !/^[A-Z]{3}$/.test(code)) return "Price unavailable";
    try {
      return new Intl.NumberFormat("en-US", { style: "currency", currency: code }).format(amount);
    } catch (e) {
      return "Price unavailable";
    }
  }

  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function safeHref(value) {
    var raw = String(value == null ? "" : value).trim();
    if (!raw || raw.charAt(0) === "/" && raw.charAt(1) === "/") return "";
    if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(raw)) {
      try {
        var url = new URL(raw);
        if (url.protocol !== "https:" || url.username || url.password) return "";
        return url.href;
      } catch (e) { return ""; }
    }
    try {
      var relative = new URL(raw, window.location.href);
      if (relative.origin !== window.location.origin || relative.protocol === "javascript:") return "";
      return raw;
    } catch (e) { return ""; }
  }

  function safeImageUrl(value) {
    var href = safeHref(value);
    return href && /^https:\/\//.test(href) ? href : "";
  }

  function safeLocalPage(value) {
    var href = safeHref(value);
    if (!href) return "";
    try {
      var url = new URL(href, window.location.href);
      if (url.origin !== window.location.origin) return "";
      return url.pathname.split("/").pop() + (url.search || "");
    } catch (e) { return ""; }
  }

  function isAliExpressUrl(value) {
    var href = safeHref(value);
    if (!href) return false;
    try {
      var url = new URL(href);
      var host = url.hostname.toLowerCase();
      return url.protocol === "https:" &&
        !url.username && !url.password &&
        (!url.port || url.port === "443") &&
        (host === "aliexpress.com" || host.endsWith(".aliexpress.com"));
    } catch (e) { return false; }
  }

  function finiteNumber(value) {
    return typeof value === "number" && Number.isFinite(value) ? value : null;
  }

  function safeText(value) {
    return typeof value === "string" ? value : "";
  }

  function discount(product) {
    var price = finiteNumber(product.price);
    var original = finiteNumber(product.originalPrice);
    if (price === null || original === null || price <= 0 || original <= price) return 0;
    return Math.round((1 - price / original) * 100);
  }

  var REVIEWED_FIELDS = ["originalPrice", "rating", "reviewCount", "soldCount", "shipping", "storeName", "variants"];

  function safeReviewedFields(value) {
    if (!Array.isArray(value)) return [];
    return value.filter(function (field) {
      return typeof field === "string" && REVIEWED_FIELDS.indexOf(field) >= 0;
    });
  }

  function safeVariants(value) {
    if (!Array.isArray(value)) return [];
    var clean = [];
    value.forEach(function (variant) {
      if (!variant || typeof variant !== "object" || typeof variant.name !== "string" || !variant.name || !Array.isArray(variant.options)) return;
      var options = [];
      variant.options.forEach(function (option) {
        if (!option || typeof option !== "object" || typeof option.label !== "string" || !option.label) return;
        var cleanOption = { label: option.label };
        if (typeof option.priceDelta === "number" && Number.isFinite(option.priceDelta)) {
          cleanOption.priceDelta = option.priceDelta;
        }
        options.push(cleanOption);
      });
      if (options.length) clean.push({ name: variant.name, options: options });
    });
    return clean;
  }

  function sanitizeLiveProduct(product) {
    if (!product || typeof product !== "object") return null;
    var price = finiteNumber(product.price);
    if (typeof product.sourceProductId !== "string" || !product.sourceProductId) return null;
    if (!isAliExpressUrl(product.sourceUrl) || !isAliExpressUrl(product.affiliateUrl)) return null;
    if (price === null || price <= 0) return null;
    if (typeof product.currency !== "string" || !/^[A-Z]{3}$/.test(product.currency)) return null;
    if (typeof product.slug !== "string" || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(product.slug)) return null;

    var rawTags = Array.isArray(product.tags) ? product.tags : [];
    var tags = rawTags.filter(function (tag) {
      return typeof tag === "string" && tag.indexOf("import:") !== 0;
    });
    var hasProvenance = rawTags.some(function (tag) {
      return typeof tag === "string" && tag.indexOf("import:") === 0;
    });
    if (!hasProvenance) return null;

    var fields = safeReviewedFields(product.reviewedFields);
    var reviewed = [];
    var original = null;
    if (fields.indexOf("originalPrice") >= 0) {
      original = finiteNumber(product.originalPrice);
      if (original === null || original <= price) original = null;
      else reviewed.push("originalPrice");
    }

    var rating = null;
    if (fields.indexOf("rating") >= 0) {
      rating = finiteNumber(product.rating);
      if (rating === null || rating < 0 || rating > 5) rating = null;
      else reviewed.push("rating");
    }

    var reviews = null;
    if (fields.indexOf("reviewCount") >= 0) {
      reviews = finiteNumber(product.reviewCount);
      if (reviews === null || !Number.isInteger(reviews) || reviews < 0) reviews = null;
      else reviewed.push("reviewCount");
    }

    var sold = null;
    if (fields.indexOf("soldCount") >= 0) {
      sold = finiteNumber(product.soldCount);
      if (sold === null || !Number.isInteger(sold) || sold < 0) sold = null;
      else reviewed.push("soldCount");
    }

    var shipping = "";
    if (fields.indexOf("shipping") >= 0 && typeof product.shipping === "string") {
      shipping = product.shipping;
      reviewed.push("shipping");
    }

    var storeName = "";
    if (fields.indexOf("storeName") >= 0 && typeof product.storeName === "string") {
      storeName = product.storeName;
      reviewed.push("storeName");
    }

    var variants = [];
    if (fields.indexOf("variants") >= 0) {
      variants = safeVariants(product.variants);
      if (variants.length) reviewed.push("variants");
    }

    var categorySlug = typeof product.categorySlug === "string" &&
      /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(product.categorySlug) ? product.categorySlug : "";

    // Explicit allowlist: never spread raw JSON into a rendered catalogue object.
    return {
      id: safeText(product.id) || product.sourceProductId,
      slug: product.slug,
      title: safeText(product.title),
      shortDescription: safeText(product.shortDescription),
      description: safeText(product.description),
      categoryId: safeText(product.categoryId),
      categorySlug: categorySlug,
      price: price,
      originalPrice: original,
      discount: original !== null ? Math.round((1 - price / original) * 100) : 0,
      currency: product.currency,
      images: (Array.isArray(product.images) ? product.images : []).map(safeImageUrl).filter(Boolean).slice(0, 4),
      rating: rating,
      reviewCount: reviews,
      soldCount: sold,
      shipping: shipping,
      storeName: storeName,
      tags: tags,
      variants: variants,
      reviewedFields: reviewed,
      featured: product.featured === true,
      trending: product.trending === true,
      affiliateUrl: safeHref(product.affiliateUrl),
      sourceUrl: safeHref(product.sourceUrl),
      sourceProductId: product.sourceProductId,
      createdAt: safeText(product.createdAt)
    };
  }

  function productCard(product) {
    var image = safeImageUrl(product.images && product.images[0]);
    var meta = [];
    var rating = finiteNumber(product.rating);
    if (rating !== null && rating >= 0 && rating <= 5) {
      meta.push("<span>★ " + esc(rating.toFixed(1)) + "</span>");
    }
    var reviews = finiteNumber(product.reviewCount);
    if (reviews !== null && Number.isInteger(reviews) && reviews >= 0) {
      meta.push("<span>" + esc(reviews.toLocaleString("en-US")) + " reviews</span>");
    }
    var sold = finiteNumber(product.soldCount);
    if (sold !== null && Number.isInteger(sold) && sold >= 0) {
      meta.push("<span>" + esc(sold.toLocaleString("en-US")) + " sold</span>");
    }
    var badges = "";
    var d = discount(product);
    if (d) badges += '<span class="discount">-' + d + "%</span>";
    if (product.trending) badges += '<span class="discount">Trending</span>';
    var slug = /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(String(product.slug || "")) ? product.slug : "";
    var detail = slug ? '<a href="product-' + esc(slug) + '.html">' + esc(product.title) + "</a>" : esc(product.title);
    var affiliate = isAliExpressUrl(product.affiliateUrl) ? safeHref(product.affiliateUrl) : "";
    var deal = affiliate
      ? '<a href="' + esc(affiliate) + '" rel="nofollow noopener sponsored" target="_blank">View deal →</a>'
      : '<span>Destination unavailable</span>';
    var price = finiteNumber(product.price);
    var original = finiteNumber(product.originalPrice);
    return '<article class="product-card">' +
      '<div class="card-media">' +
        (image ? '<img src="' + esc(image) + '" alt="' + esc(product.title) + '" loading="lazy">' : "") +
        '<div class="card-badges">' + badges + "</div>" +
      "</div>" +
      '<div class="card-body">' +
        '<h3 class="card-title">' + detail + "</h3>" +
        (meta.length ? '<div class="meta-row">' + meta.join("") + "</div>" : "") +
        '<div class="card-price"><span class="price">' + esc(money(product.price, product.currency)) + "</span>" +
        (original !== null && price !== null && original > price
          ? '<span class="original">' + esc(money(product.originalPrice, product.currency)) + "</span>"
          : "") +
        "</div>" +
        '<div class="card-foot"><span>' + esc(product.shipping || "") + "</span>" + deal + "</div>" +
      "</div>" +
    "</article>";
  }

  function renderTargets() {
    if (!catalog) return;
    document.querySelectorAll("[data-render]").forEach(function (node) {
      var spec = node.getAttribute("data-render").split(":");
      var kind = spec[0];
      var filter = spec[1] || "";
      var products = (catalog.products || []).filter(function (p) {
        if (kind === "featured") return p.featured;
        if (kind === "trending") return p.trending;
        if (kind === "latest") return true;
        if (kind === "bestselling") return Boolean(p.soldCount);
        if (kind === "category") return p.categorySlug === filter;
        return true;
      });
      if (kind === "bestselling") products.sort(function (a, b) { return (b.soldCount || 0) - (a.soldCount || 0); });
      if (kind === "latest") products.sort(function (a, b) { return new Date(b.createdAt) - new Date(a.createdAt); });
      if (node.getAttribute("data-limit")) products = products.slice(0, Number(node.getAttribute("data-limit")));
      node.innerHTML = products.length ? products.map(productCard).join("") : '<p class="notice">' + esc(emptyMessage()) + "</p>";
    });
  }

  function sets() {
    var all = (catalog && catalog.products) || [];
    var latest = all.slice().sort(function (a, b) { return new Date(b.createdAt) - new Date(a.createdAt); });
    var bestselling = all.filter(function (p) { return p.soldCount; }).sort(function (a, b) { return (b.soldCount || 0) - (a.soldCount || 0); });
    return {
      all: all,
      discounted: all.filter(function (p) { return discount(p) > 0; }).sort(function (a, b) { return discount(b) - discount(a); }),
      trending: all.filter(function (p) { return p.trending; }),
      bestselling: bestselling,
      latest: latest
    };
  }

  function emptyMessage(fallback) {
    if (catalog && catalog.dataStatus === "awaiting_official_import") {
      return "No verified official products have been published yet.";
    }
    return fallback || "No published products are available for this section yet.";
  }

  function gridMarkup(products, empty) {
    if (!products.length) return '<p class="notice">' + esc(emptyMessage(empty)) + "</p>";
    return '<div class="grid-products">' + products.map(productCard).join("") + "</div>";
  }

  function refreshLiveGrids() {
    if (!catalog) return;
    var groups = sets();
    document.querySelectorAll("[data-live-grid]").forEach(function (node) {
      var key = node.getAttribute("data-live-grid") || "all";
      node.innerHTML = gridMarkup(groups[key] || groups.all);
    });
    var catNode = document.querySelector("[data-live-categories]");
    if (catNode && catalog.categories) {
      catNode.innerHTML = catalog.categories.map(function (c) {
        var count = groups.all.filter(function (p) { return p.categorySlug === c.slug; }).length;
        var slug = /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(String(c.slug || "")) ? c.slug : "";
        var href = slug ? "products.html?category=" + encodeURIComponent(slug) : "products.html";
        var image = safeImageUrl(c.image);
        return '<a class="category-card" href="' + esc(href) + '">' +
          (image ? '<div class="category-media"><img src="' + esc(image) + '" alt="' + esc(c.name) + ' products" loading="lazy"></div>' : "") +
          "<strong>" + esc(c.name) + "</strong><small>" + count + " published</small></a>";
      }).join("");
    }
    var promoNode = document.querySelector("[data-live-promos]");
    if (promoNode && catalog.banners) {
      promoNode.innerHTML = catalog.banners.map(function (b) {
        var href = safeLocalPage(b.href);
        if (!href) return "";
        var image = safeImageUrl(b.image);
        return '<article class="promo">' +
          (image ? '<div class="promo-media"><img src="' + esc(image) + '" alt="' + esc(b.title) + '" loading="lazy"></div>' : "") +
          '<div class="promo-body"><span class="eyebrow">Featured campaign</span><h3>' + esc(b.title) + "</h3><p>" + esc(b.subtitle) + "</p>" +
          '<a class="card-link" href="' + esc(href) + '">Explore this edit →</a></div></article>';
      }).join("");
    }
  }

  var catalogFiltersInitialised = false;

  function initCatalogFilters() {
    var form = document.getElementById("catalog-filters");
    var gridWrap = document.querySelector("[data-catalog-grid]");
    if (!form || !gridWrap || !catalog) return;
    var q = form.querySelector("[data-catalog-q]");
    var cat = form.querySelector("[data-catalog-category]");
    var count = document.querySelector("[data-result-count]");
    function apply() {
      var term = (q && q.value || "").toLowerCase();
      var category = cat && cat.value || "";
      var products = sets().all.filter(function (p) {
        var matchesCategory = !category || p.categorySlug === category;
        var haystack = [p.title, p.shortDescription, p.description, (p.tags || []).join(" ")].join(" ").toLowerCase();
        return matchesCategory && (!term || haystack.includes(term));
      });
      gridWrap.innerHTML = gridMarkup(products);
      if (count) count.textContent = products.length + " result" + (products.length === 1 ? "" : "s");
    }
    if (!catalogFiltersInitialised) {
      var params = new URLSearchParams(window.location.search);
      var initial = params.get("category");
      if (cat && initial) cat.value = initial;
      catalogFiltersInitialised = true;
      if (q) q.addEventListener("input", apply);
      if (cat) cat.addEventListener("change", apply);
    }
    apply();
  }

  function initSearchPage() {
    var grid = document.querySelector("[data-search-results]");
    if (!grid || !catalog) return;
    var params = new URLSearchParams(window.location.search);
    var q = (params.get("q") || "").toLowerCase();
    var products = (catalog.products || []).filter(function (p) {
      if (!q) return true;
      return [p.title, p.shortDescription, p.description, (p.tags || []).join(" ")].join(" ").toLowerCase().includes(q);
    });
    var count = document.querySelector("[data-result-count]");
    if (count) count.textContent = products.length + " result" + (products.length === 1 ? "" : "s");
    grid.innerHTML = products.length ? products.map(productCard).join("") : '<p class="notice">' + esc(emptyMessage("No published products matched your search.")) + "</p>";
  }

  function initGallery() {
    var main = document.querySelector("[data-gallery-main]");
    if (!main) return;
    document.querySelectorAll("[data-gallery-thumb]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        main.src = btn.getAttribute("data-gallery-thumb");
      });
    });
  }

  function maybeLiveSync() {
    if (!apiBase) return;
    fetch(apiBase.replace(/\/$/, "") + "/content", { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data || !Array.isArray(data.products) || data.dataStatus !== "verified_official_import") return;
        var verified = data.products.map(sanitizeLiveProduct).filter(Boolean);
        // Categories and banners stay from the reviewed static catalog until a
        // separate live-content contract is verified for those collections.
        catalog = Object.assign({}, catalog || {}, {
          dataStatus: "verified_official_import",
          publishedProductCount: verified.length,
          products: verified,
        });
        renderTargets();
        refreshLiveGrids();
        initCatalogFilters();
        initSearchPage();
      })
      .catch(function () {});
  }

  initLang();
  initMenu();
  initSearchForms();
  initGallery();
  loadCatalog().then(function () {
    renderTargets();
    refreshLiveGrids();
    initCatalogFilters();
    initSearchPage();
    maybeLiveSync();
  });
})();
