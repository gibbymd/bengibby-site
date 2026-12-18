/* Calculators page: the town picker fills each calculator with that town's numbers.
   Data comes from window.CALCS, set by render.py. ?town=<slug> picks a town on load. */
(function () {
  var C = window.CALCS;
  var pick = document.getElementById("c_town");
  if (!C || !pick) return;
  var $ = function (id) { return document.getElementById(id); };
  var usd = function (v) { return "$" + Math.round(v).toLocaleString("en-US"); };
  var by = { any: C.any };
  C.towns.forEach(function (t) { by[t.slug] = t; });
  function poke(el, type) { if (el) el.dispatchEvent(new Event(type || "input", { bubbles: true })); }
  function set(id, v) { var el = $(id); if (el) el.value = v; return el; }

  function apply(slug, fromUser) {
    var t = by[slug] || C.any, any = t === C.any;
    pick.value = any ? "any" : t.slug;
    $("c_townnote").textContent = (any ? "Using the middle of all " + C.n + " towns: " : t.name + ": ") +
      "typical home " + usd(t.price) + " (Zillow), property tax " + t.tax.toFixed(2) + "% of value a year (Census).";
    // Payment and budget
    if (window.PAY && $("payform")) {
      window.PAY.town = any ? "" : t.name;
      window.PAY.search = t.search;
      set("p_price", Math.round(t.price));
      set("p_tax", t.tax);
      $("p_taxsrc").textContent = (any ? "the middle Census rate across the " + C.n + " towns" : "the Census rate for " + t.name) +
        " (" + t.tax.toFixed(2) + "% of value a year)";
      poke($("payform"));
    }
    // Seller net sheet
    if ($("netform")) {
      set("n_price", Math.round(t.price / 5000) * 5000);
      set("n_loan", Math.round(t.price * 0.6 / 5000) * 5000);
      poke($("netform"));
    }
    // Rent or sell (its own town list, kept in step)
    var rt = $("r_town");
    if (rt) {
      var has = [].some.call(rt.options, function (o) { return o.value === (any ? "any" : t.slug); });
      if (has) { rt.value = any ? "any" : t.slug; poke(rt, "change"); }
    }
    // Loan takeover
    if ($("assumeform")) {
      var p = Math.round(t.price / 5000) * 5000;
      set("a_price", p);
      set("a_bal", Math.round(p * 0.72 / 5000) * 5000);
      poke($("assumeform"));
    }
    if (fromUser && history.replaceState) {
      var u = new URL(location.href);
      if (any) u.searchParams.delete("town"); else u.searchParams.set("town", t.slug);
      history.replaceState(null, "", u.pathname + u.search + u.hash);
    }
  }

  pick.addEventListener("change", function () { apply(pick.value, true); });
  // "Price you can afford" opens the payment calculator in budget mode.
  document.querySelectorAll('.jump a[data-mode="budget"]').forEach(function (a) {
    a.addEventListener("click", function () {
      var r = $("p_mode_budget");
      if (r && !r.checked) { r.checked = true; poke(r, "change"); }
    });
  });
  var q = new URLSearchParams(location.search).get("town");
  apply(q && by[q] ? q : "any", false);
})();
