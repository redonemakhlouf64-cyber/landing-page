(function () {
  "use strict";

  var catalog = null;
  var apiBase = document.querySelector('meta[name="dealora-api"]')?.getAttribute("content") || "";

  var I18N = {
    en: {
      home: "Home", deals: "Deals", categories: "Categories", search: "Search products",
      viewAll: "View all", viewDeal: "View deal on AliExpress", about: "About", contact: "Contact"
    },
    ar: {
      home: "الرئيسية", deals: "العروض", categories: "الفئات", search: "ابحث عن المنتجات",
      viewAll: "عرض الكل", viewDeal: "عرض العرض على علي إكسبريس", about: "من نحن", contact: "اتصل بنا"
    }
  };

  function setLang(lang) {
    var dict = I18N[lang] || I18N.en;
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-i18n]").forEach(function (node) {
      var key = node.getAttribute("data-i18n");
      if (dict[key]) node.textContent = dict[key];
    });
    var toggle = document.querySelector("[data-lang-toggle]");
    if (toggle) {
      toggle.setAttribute("aria-label", lang === "ar" ? "Switch to English" : "التبديل إلى العربية");
      toggle.textContent = lang === "ar" ? "EN" : "ع";
    }
    try { localStorage.setItem("dealora-lang", lang); } catch (e) {}
  }

  function initLang() {
    var saved = null;
    try { saved = localStorage.getItem("dealora-lang"); } catch (e) {}
    setLang(saved || document.documentElement.lang || "en");
    document.querySelectorAll("[data-lang-toggle]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        setLang(document.documentElement.lang === "ar" ? "en" : "ar");
      });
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
    try {
      return new Intl.NumberFormat("en-US", { style: "currency", currency: currency || "USD" }).format(value);
    } catch (e) {
      return String(value) + " " + (currency || "");
    }
  }

  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function discount(product) {
    if (!product.originalPrice || product.originalPrice <= product.price) return 0;
    return Math.round((1 - product.price / product.originalPrice) * 100);
  }

  function productCard(product) {
    var image = product.images && product.images[0] ? product.images[0] : "";
    var meta = [];
    if (product.rating) meta.push("<span>★ " + esc(product.rating.toFixed(1)) + "</span>");
    if (product.reviewCount) meta.push("<span>" + esc(product.reviewCount.toLocaleString("en-US")) + " reviews</span>");
    if (product.soldCount) meta.push("<span>" + esc(product.soldCount.toLocaleString("en-US")) + " sold</span>");
    var badges = "";
    var d = discount(product);
    if (d) badges += '<span class="discount">-' + d + "%</span>";
    if (product.trending) badges += '<span class="discount">Trending</span>';
    return '<article class="product-card">' +
      '<div class="card-media">' +
        (image ? '<img src="' + esc(image) + '" alt="' + esc(product.title) + '" loading="lazy">' : "") +
        '<div class="card-badges">' + badges + "</div>" +
      "</div>" +
      '<div class="card-body">' +
        '<h3 class="card-title"><a href="product-' + esc(product.slug) + '.html">' + esc(product.title) + "</a></h3>" +
        (meta.length ? '<div class="meta-row">' + meta.join("") + "</div>" : "") +
        '<div class="card-price"><span class="price">' + esc(money(product.price, product.currency)) + "</span>" +
        (product.originalPrice ? '<span class="original">' + esc(money(product.originalPrice, product.currency)) + "</span>" : "") +
        "</div>" +
        '<div class="card-foot"><span>' + esc(product.shipping || "") + "</span>" +
        '<a href="' + esc(product.affiliateUrl) + '" rel="nofollow noopener sponsored" target="_blank">View deal →</a></div>' +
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
      node.innerHTML = products.length ? products.map(productCard).join("") : '<p class="notice">No published products are available for this section yet.</p>';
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

  function gridMarkup(products, empty) {
    if (!products.length) return '<p class="notice">' + esc(empty || "No published products are available for this section yet.") + "</p>";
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
        return '<a class="category-card" href="products.html?category=' + esc(c.slug) + '">' +
          '<div class="category-media"><img src="' + esc(c.image) + '" alt="' + esc(c.name) + ' products" loading="lazy"></div>' +
          "<strong>" + esc(c.name) + "</strong><small>" + count + " published</small></a>";
      }).join("");
    }
    var promoNode = document.querySelector("[data-live-promos]");
    if (promoNode && catalog.banners) {
      promoNode.innerHTML = catalog.banners.map(function (b) {
        var href = String(b.href || "/deals").replace("/products", "products.html").replace("/deals", "deals.html");
        return '<article class="promo"><div class="promo-media"><img src="' + esc(b.image) + '" alt="' + esc(b.title) + '" loading="lazy"></div>' +
          '<div class="promo-body"><span class="eyebrow">Featured campaign</span><h3>' + esc(b.title) + "</h3><p>" + esc(b.subtitle) + "</p>" +
          '<a class="card-link" href="' + esc(href) + '">Explore this edit →</a></div></article>';
      }).join("");
    }
  }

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
      var params = new URLSearchParams(window.location.search);
      var initial = params.get("category");
      if (initial && cat && !cat.value) {
        cat.value = initial;
        apply();
      }
    }
    if (q) q.addEventListener("input", apply);
    if (cat) cat.addEventListener("change", apply);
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
    grid.innerHTML = products.length ? products.map(productCard).join("") : '<p class="notice">No published products matched your search.</p>';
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
        if (!data || !data.products) return;
        catalog = Object.assign({}, catalog || {}, data);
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
