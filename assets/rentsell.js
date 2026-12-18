/* Rent-or-sell calculator on the Hill AFB page. Data comes from window.RENTSELL, set by render.py. */
(function () {
  var R = window.RENTSELL;
  var f = document.getElementById("rentform");
  if (!R || !f) return;
  var $ = function (id) { return document.getElementById(id); };
  var num = function (id) { var v = parseFloat(String($(id).value).replace(/[$,\s]/g, "")); return isFinite(v) ? v : 0; };
  var usd = function (v) { return (v < 0 ? "-$" : "$") + Math.round(Math.abs(v)).toLocaleString("en-US"); };
  var byslug = {};
  R.towns.forEach(function (t) { byslug[t.slug] = t; });

  function setTown() {
    var t = byslug[$("r_town").value];
    if (!t) return;
    $("r_value").value = t.value;
    $("r_bal").value = Math.round(t.value * 0.7 / 1000) * 1000;
    $("r_rent").value = t.rent;
    $("r_tax").value = t.tax;
    $("r_growth").value = t.growth;
    $("r_townnote").textContent = "Starting numbers for " + t.name + ": typical home value " + usd(t.value) +
      " (Zillow), median rent " + usd(t.rent) + " (Census median across all rentals, apartments included), and home values that grew " +
      t.growth + "% a year over the past five years (Zillow). The past is not a forecast, so change any of these.";
  }

  // Balance left after m more monthly payments.
  function balAfter(bal, rate, monthsLeft, m) {
    var r = rate / 100 / 12;
    if (m >= monthsLeft) return 0;
    if (r === 0) return bal * (1 - m / monthsLeft);
    var p = bal * r / (1 - Math.pow(1 + r, -monthsLeft));
    return bal * Math.pow(1 + r, m) - p * (Math.pow(1 + r, m) - 1) / r;
  }

  function calc() {
    var value = num("r_value"), bal = Math.min(num("r_bal"), value), rate = num("r_rate");
    var left = Math.max(1, Math.round(num("r_left") * 12)), rent = num("r_rent"), years = +$("r_years").value;
    var r = rate / 100 / 12;
    var pi = bal <= 0 ? 0 : r > 0 ? bal * r / (1 - Math.pow(1 + r, -left)) : bal / left;
    var sellPct = num("r_sell") / 100;
    // Sell now.
    var sellNow = value * (1 - sellPct) - bal;
    var grown = sellNow * Math.pow(1 + num("r_return") / 100, years);
    // Keep and rent.
    var collected = rent * (1 - num("r_vac") / 100);
    var mgmt = collected * num("r_mgmt") / 100;
    var tax = value * num("r_tax") / 100 / 12, ins = num("r_ins"), hoa = num("r_hoa"), upkeep = value * num("r_upkeep") / 100 / 12;
    var months = years * 12, paidMonths = Math.min(months, left);
    var flowMo = collected - mgmt - tax - ins - hoa - upkeep - pi;
    var flowTotal = (collected - mgmt - tax - ins - hoa - upkeep) * months - pi * paidMonths;
    var later = value * Math.pow(1 + num("r_growth") / 100, years);
    var balLater = balAfter(bal, rate, left, months);
    var saleLater = later * (1 - sellPct) - balLater;
    var keep = flowTotal + saleLater;
    var diff = keep - grown;

    $("r_head").textContent = "After " + years + " year" + (years > 1 ? "s" : "");
    $("r_big").textContent = Math.abs(diff) < 1000 ? "About even" :
      (diff > 0 ? "Renting it out comes out " : "Selling now comes out ") + usd(Math.abs(diff)) + " ahead";
    var rows = [
      ["If you sell now, you walk away with", usd(sellNow)],
      ["That money after " + years + " year" + (years > 1 ? "s" : "") + " at " + num("r_return") + "% a year", usd(grown)],
      ["If you rent it out, cash in or out each month", usd(flowMo) + (flowMo < 0 ? " (you'd add this)" : "")],
      ["Rent cash over " + years + " year" + (years > 1 ? "s" : ""), usd(flowTotal)],
      ["Then sell it for about", usd(later) + " and walk away with " + usd(saleLater)],
      ["Total if you rent it out, then sell", usd(keep)]
    ];
    $("r_rows").innerHTML = rows.map(function (x) { return "<div><span>" + x[0] + "</span><b>" + x[1] + "</b></div>"; }).join("");
    var d = "Each month while it's rented: rent of " + usd(rent) + " less " + num("r_vac") + "% for empty months, minus " +
      usd(mgmt) + " for a property manager, " + usd(tax) + " tax, " + usd(ins) + " insurance, " + usd(upkeep) + " upkeep" +
      (hoa ? ", " + usd(hoa) + " HOA" : "") + " and " + usd(pi) + " principal and interest. Rent and costs are held flat. ";
    d += "Income tax on rent, depreciation and capital gains are not counted.";
    $("r_detail").textContent = d;
    $("r_taxnote").hidden = years <= 3;
  }

  $("r_town").addEventListener("change", function () { setTown(); calc(); });
  f.addEventListener("input", calc);
  f.addEventListener("change", calc);
  setTown();
  calc();
})();
