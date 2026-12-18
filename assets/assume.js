/* Assumable-loan calculator on the Hill AFB page. Data comes from window.ASSUME, set by render.py. */
(function () {
  var A = window.ASSUME;
  var f = document.getElementById("assumeform");
  if (!A || !f) return;
  var $ = function (id) { return document.getElementById(id); };
  var num = function (id) { var v = parseFloat(String($(id).value).replace(/[$,\s]/g, "")); return isFinite(v) ? v : 0; };
  var usd = function (v) { return (v < 0 ? "-$" : "$") + Math.round(Math.abs(v)).toLocaleString("en-US"); };
  var pmt = function (loan, rate, years) {
    var r = rate / 100 / 12, n = Math.round(years * 12);
    if (loan <= 0 || n <= 0) return 0;
    return r > 0 ? loan * r / (1 - Math.pow(1 + r, -n)) : loan / n;
  };

  $("a_price").value = A.price;
  $("a_bal").value = A.balance;
  $("a_rate").value = A.old_rate;
  $("a_left").value = A.years_left;
  $("a_today").value = A.rate30;

  function calc() {
    var price = num("a_price"), bal = Math.min(num("a_bal"), price), rate = num("a_rate");
    var left = Math.min(Math.max(num("a_left"), 1), 30), today = num("a_today");
    var va = $("a_type").value === "va";
    $("a_exemptwrap").hidden = !va;
    var fee = va && !$("a_exempt").checked ? bal * A.va_assume_fee / 100 : 0;
    var gap = Math.max(price - bal, 0);
    var oldPI = pmt(bal, rate, left), newPI = pmt(bal, today, 30);
    var save = newPI - oldPI;
    $("a_head").textContent = "Principal and interest on the loan you'd take over";
    $("a_big").textContent = usd(oldPI) + " a month";
    var rows = [
      ["Cash to the seller for their equity", usd(gap)],
      va ? ["VA funding fee on an assumption (" + A.va_assume_fee + "%)", fee ? usd(fee) : "None, you're exempt"] : ["Servicer's processing fee", "Ask the loan servicer"],
      ["Same loan amount, new 30-year loan at " + today + "%", usd(newPI) + " a month"],
      [save >= 0 ? "You'd pay less each month by taking over the loan" : "You'd pay more each month by taking over the loan", usd(Math.abs(save))]
    ];
    $("a_rows").innerHTML = rows.map(function (r) { return "<div><span>" + r[0] + "</span><b>" + r[1] + "</b></div>"; }).join("");
    var d = "Both columns use the same cash from you (" + usd(gap) + ") and the same loan amount (" + usd(bal) + "), so the only difference is the rate and the years left. ";
    d += "The loan you take over has " + left + " years left instead of 30. Fewer years make each payment a little larger, but you pay it off sooner. ";
    if (save > 0) d += "Over the first five years that's about " + usd(save * 60) + " less in payments. ";
    d += "Property tax, insurance and HOA are the same either way, so they're left out here.";
    $("a_detail").textContent = d;
  }
  f.addEventListener("input", calc);
  f.addEventListener("change", calc);
  calc();
})();
