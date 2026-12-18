(function () {
  var H = window.HILL; if (!H) return;
  var $ = function (id) { return document.getElementById(id); };
  var fmt = function (v) { return '$' + Math.round(v).toLocaleString('en-US'); };
  var years = Object.keys(H.bah.years).sort();
  // Default to the newest published rates, since buyers plan ahead of their move.
  $('year').value = years[years.length - 1];
  var taxes = H.towns.map(function (t) { return t.tax_rate; }).filter(Boolean);
  var avgTax = taxes.length ? taxes.reduce(function (a, b) { return a + b; }, 0) / taxes.length : 0.55;
  $('rate').value = H.rate ? H.rate.toFixed(2) : '6.25';
  $('tax').value = avgTax.toFixed(2);
  $('ins').value = H.insurance;
  $('ratenote').textContent = H.rate
    ? 'Interest rate starts at the national 30-year average from Freddie Mac (week of ' + H.rate_date + '). VA rates are often a bit lower; use the rate your lender quotes. Property tax starts at the average for these towns.'
    : 'Set the interest rate your lender quotes.';

  function calc() {
    var g = $('grade').value, yr = $('year').value, deps = $('deps').checked;
    var bah = H.bah.years[yr][g][deps ? 'with' : 'without'];
    var budget = bah + (+$('extra').value || 0);
    var down = +$('down').value || 0;
    var r = (+$('rate').value || 0) / 1200;
    var tax = (+$('tax').value || 0) / 100 / 12;
    var fixed = (+$('ins').value || 0) + (+$('hoa').value || 0);
    // Funding fee depends on down payment share, so solve, then check the tier.
    function solve(feePct) {
      var k = r > 0 ? r / (1 - Math.pow(1 + r, -360)) : 1 / 360;
      var f = 1 + feePct / 100;
      return Math.max(0, (budget - fixed + k * f * down) / (k * f + tax));
    }
    function tier(price) {
      if ($('exempt').checked) return 0;
      var share = price > 0 ? down / price : 0;
      return share >= 0.10 ? 1.25 : share >= 0.05 ? 1.5 : H.va_fee;
    }
    var feePct = H.va_fee, price = solve(feePct);
    for (var i = 0; i < 4; i++) { feePct = tier(price); price = solve(feePct); }
    var loan = Math.max(0, price - down) * (1 + feePct / 100);
    var k = r > 0 ? r / (1 - Math.pow(1 + r, -360)) : 1 / 360;
    $('bahline').textContent = yr + ' BAH for ' + g + (deps ? ' with' : ' without') + ' dependents: ' + fmt(bah) + ' a month' + (budget > bah ? ', plus ' + fmt(budget - bah) + ' of your own' : '') + '. That covers a home of about';
    $('maxprice').textContent = fmt(price);
    $('homesnote').textContent = 'Each "homes" link opens Ben\'s home search for that town, with every home listed on Utah\'s MLS. Set the price "To" box at the top to ' + fmt(Math.floor(price / 1000) * 1000) + ' to see the homes your allowance covers.';
    $('breakdown').textContent = 'Loan ' + fmt(loan) + (feePct ? ' including a ' + feePct + '% funding fee' : '') + '. Monthly: ' + fmt(loan * k) + ' principal and interest, ' + fmt(price * tax) + ' tax, ' + fmt(fixed) + ' insurance and HOA.';
    function costAt(v) {
      var fp = tier(v);
      return Math.max(0, v - down) * (1 + fp / 100) * k + v * tax + fixed;
    }
    var list = H.towns.filter(function (t) { return t.value; }).sort(function (a, b) { return a.value - b.value; });
    $('fit').innerHTML = list.length ? list.map(function (t) {
      var ok = t.value <= price;
      var more = costAt(t.value) - budget;
      var gap = ok ? 'within budget' : 'about ' + fmt(Math.ceil(more / 10) * 10) + ' a month more';
      var drive = t.gate_min != null ? ', ' + t.gate_min + ' min to ' + t.gate : '';
      return '<li class="' + (ok ? 'yes' : '') + '"><span><a href="towns/' + t.slug + '.html">' + t.name + '</a> <span class="note">' + fmt(t.value) + drive + '</span></span><span>' + gap + ' <a class="homes" href="' + H.idx + t.name.replace(/ /g, '+') + '">homes</a></span></li>';
    }).join('') : '<li>Town values are loading with the next data refresh.</li>';
  }
  ['grade', 'year', 'deps', 'extra', 'down', 'rate', 'tax', 'ins', 'hoa', 'exempt'].forEach(function (id) {
    $(id).addEventListener('input', calc); $(id).addEventListener('change', calc);
  });
  calc();
})();
