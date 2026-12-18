/* Payment estimator on town, listing and Calculators pages. Data comes from window.PAY, set by render.py. */
(function () {
  var P = window.PAY;
  var f = document.getElementById("payform");
  if (!P || !f) return;
  var $ = function (id) { return document.getElementById(id); };
  var num = function (id) { var v = parseFloat(String($(id).value).replace(/[$,\s]/g, "")); return isFinite(v) ? v : 0; };
  var usd = function (v) { return "$" + Math.round(v).toLocaleString("en-US"); };
  var MIN_DOWN = { conv: 3, fha: 3.5, va: 0 };
  var rateTouched = false;

  $("p_price").value = Math.round(P.price);
  $("p_rate").value = P.rate30;
  $("p_tax").value = P.tax;
  $("p_ins").value = P.insurance;

  function terms() {
    var type = $("p_type").value, years = +$("p_term").value;
    var down = Math.max(num("p_down"), MIN_DOWN[type]);
    var d = down / 100, ltv = 1 - d;
    var rate = num("p_rate"), r = rate / 100 / 12, n = years * 12;
    var k = r > 0 ? r / (1 - Math.pow(1 + r, -n)) : 1 / n;
    var upfront = 0, annualMI = 0, miName = "", note = "";
    if (type === "conv") {
      miName = "PMI";
      if (down < 20) annualMI = down < 5 ? 0.85 : down < 10 ? 0.65 : down < 15 ? 0.45 : 0.30;
      note = annualMI ? "PMI is an estimate; it depends on your credit score and goes away once you owe less than 80% of the home's value." : "No PMI with 20% or more down.";
    } else if (type === "fha") {
      miName = "FHA mortgage insurance";
      upfront = 1.75;
      annualMI = years > 15 ? (ltv > 0.95 ? 0.55 : 0.50) : (ltv > 0.90 ? 0.40 : 0.15);
      note = "FHA adds a 1.75% upfront premium to the loan and charges " + annualMI.toFixed(2) + "% a year.";
    } else {
      miName = "VA funding fee";
      upfront = $("p_exempt").checked ? 0 : down < 5 ? P.va_fee : down < 10 ? 1.5 : 1.25;
      note = upfront ? "The VA funding fee of " + upfront + "% is added to the loan; VA loans have no monthly mortgage insurance." : "No funding fee, and VA loans have no monthly mortgage insurance.";
    }
    return { type: type, years: years, down: down, d: d, rate: rate, k: k, upfront: upfront, annualMI: annualMI,
             miName: miName, note: note, tax: num("p_tax"), ins: num("p_ins"), hoa: num("p_hoa") };
  }

  // Every part of the payment except insurance and HOA grows in step with the price,
  // so one "cost per dollar of price" works both ways: price to payment, payment to price.
  function perDollar(t) {
    var base = 1 - t.d, loan = base * (1 + t.upfront / 100);
    return { pi: loan * t.k, mi: base * t.annualMI / 100 / 12, tax: t.tax / 100 / 12, loan: loan };
  }

  function row(label, v) { return "<div><span>" + label + "</span><b>" + v + "</b></div>"; }

  function calc() {
    var t = terms(), c = perDollar(t);
    var budgetMode = $("p_mode_budget").checked;
    $("p_pricewrap").hidden = budgetMode;
    $("p_budgetwrap").hidden = !budgetMode;
    $("p_exemptwrap").hidden = t.type !== "va";
    var price;
    if (budgetMode) {
      var budget = num("p_budget");
      price = Math.max(0, (budget - t.ins - t.hoa) / (c.pi + c.mi + c.tax));
      price = Math.floor(price / 1000) * 1000;
    } else {
      price = num("p_price");
    }
    var pi = price * c.pi, mi = price * c.mi, tax = price * c.tax, total = pi + mi + tax + t.ins + t.hoa;
    var loanAmt = price * c.loan, downAmt = price * t.d;
    var typeName = { conv: "conventional", fha: "FHA", va: "VA" }[t.type];

    $("p_head").textContent = budgetMode ? "Highest price for " + usd(num("p_budget")) + " a month" : "Estimated monthly payment";
    $("p_big").textContent = budgetMode ? usd(price) : usd(total) + " a month";
    var rows = row("Principal and interest", usd(pi));
    if (t.type !== "va") rows += row(t.miName + " (" + t.annualMI.toFixed(2) + "% a year)", usd(mi));
    rows += row("Property tax (" + t.tax.toFixed(2) + "% a year)", usd(tax)) + row("Homeowners insurance", usd(t.ins));
    if (t.hoa) rows += row("HOA dues", usd(t.hoa));
    rows += row("Total a month", usd(total));
    $("p_rows").innerHTML = rows;
    var lines = [usd(price) + " home, " + usd(downAmt) + " down (" + t.down + "%), " + typeName + " loan of " + usd(loanAmt) +
                 " over " + t.years + " years at " + t.rate.toFixed(2) + "%."];
    if (num("p_down") < MIN_DOWN[t.type]) lines.push("The lowest down payment for this loan type is " + MIN_DOWN[t.type] + "%, so that's what this uses.");
    lines.push(t.note);
    $("p_detail").textContent = lines.join(" ");

    var a = $("p_list");
    if (price >= 1000) {
      a.textContent = "See " + (P.town ? P.town + " homes" : "homes") + " up to " + usd(price);
      a.href = P.search;
      $("p_listnote").textContent = "This opens Ben's home search" + (P.town ? " for " + P.town : "") + ", which shows every home listed on Utah's MLS. Set the price \"To\" box at the top to " + usd(price) + " to see the homes in your range.";
      a.parentNode.hidden = false;
    } else {
      a.parentNode.hidden = true;
    }
  }

  $("p_term").addEventListener("change", function () {
    if (!rateTouched) $("p_rate").value = +$("p_term").value === 15 ? P.rate15 : P.rate30;
    $("p_ratenote").textContent = rateNote();
  });
  $("p_rate").addEventListener("input", function () { rateTouched = true; });
  function rateNote() {
    var fifteen = +$("p_term").value === 15;
    return "Starting rate is Freddie Mac's U.S. average for a " + (fifteen ? "15" : "30") + "-year loan, week of " + P.rate_date +
           ". FHA and VA rates often run a little lower. Your lender sets your real rate.";
  }
  $("p_ratenote").textContent = rateNote();
  f.addEventListener("input", calc);
  f.addEventListener("change", calc);
  calc();
})();
