/* Seller net sheet on the home page. Everything stays in the browser; nothing is sent. */
(function () {
  var f = document.getElementById("netform");
  if (!f) return;
  var $ = function (id) { return document.getElementById(id); };
  var num = function (id) { var v = parseFloat(String($(id).value).replace(/[$,\s]/g, "")); return isFinite(v) ? v : 0; };
  var usd = function (v) { return (v < 0 ? "-$" : "$") + Math.round(Math.abs(v)).toLocaleString("en-US"); };
  function calc() {
    var price = num("n_price");
    var list = price * num("n_list") / 100, buyer = price * num("n_buyer") / 100, title = price * num("n_title") / 100;
    var conc = num("n_conc"), other = num("n_other"), owed = num("n_loan") + num("n_loan2");
    var costs = list + buyer + title + conc + other;
    var net = price - costs - owed;
    $("n_big").textContent = usd(net);
    var neg = function (v) { return v ? "-" + usd(v) : "$0"; };
    var rows = [
      ["Sale price", usd(price)],
      ["Listing agent fee (" + num("n_list") + "%)", neg(list)],
      ["Buyer's agent fee, if you offer one (" + num("n_buyer") + "%)", neg(buyer)],
      ["Title, escrow and closing fees (" + num("n_title") + "%)", neg(title)],
      ["Help with the buyer's costs", neg(conc)],
      ["Repairs and other costs", neg(other)],
      ["Loans paid off", neg(owed)],
      ["Cash to you", usd(net)]
    ];
    $("n_rows").innerHTML = rows.map(function (r) { return "<div><span>" + r[0] + "</span><b>" + r[1] + "</b></div>"; }).join("");
    $("n_detail").textContent = price > 0 ? "Selling costs come to " + usd(costs) + ", about " + (costs / price * 100).toFixed(1) +
      "% of the price." + (net < 0 ? " At this price you'd owe more than the sale brings in; Ben can talk through options." : "") : "";
  }
  f.addEventListener("input", calc);
  f.addEventListener("change", calc);
  var go = $("n_go");
  if (go) go.addEventListener("click", function () { setTimeout(function () { var a = $("v-addr"); if (a) a.focus({ preventScroll: true }); }, 400); });
  calc();
})();
