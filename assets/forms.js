/* Checks the required fields on the contact forms before they "send", and shows an error under each field that needs fixing. */
(function () {
  var MSG = { name: "Enter your name.", addr: "Enter the home's address.", contact: "Enter a phone number or an email address." };
  function check(el) {
    var v = el.value.trim(), k = el.getAttribute("data-v"), e = document.getElementById(el.id + "-err"), m = "";
    if (!v) m = MSG[k];
    else if (k === "contact" && !(/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) || v.replace(/\D/g, "").length >= 10))
      m = "Enter a phone number with the area code, or an email address like name@example.com.";
    if (m) { e.textContent = m; e.hidden = false; el.setAttribute("aria-invalid", "true"); }
    else { e.textContent = ""; e.hidden = true; el.removeAttribute("aria-invalid"); }
    return !m;
  }
  document.addEventListener("submit", function (ev) {
    var f = ev.target;
    if (!f.hasAttribute || !f.hasAttribute("data-check")) return;
    var bad = [].filter.call(f.querySelectorAll("[data-v]"), function (el) { return !check(el); });
    if (bad.length) { ev.preventDefault(); ev.stopImmediatePropagation(); f.classList.remove("sent"); bad[0].focus(); }
  }, true);
  document.addEventListener("input", function (ev) {
    var el = ev.target;
    if (el.getAttribute && el.getAttribute("data-v") && el.getAttribute("aria-invalid")) check(el);
  });
})();

/* Sends the contact forms (the ones marked data-send) to Ben's inbox through a Google Apps Script web app.
   The receiving address lives in that script, not in this public code. */
(function () {
  var ENDPOINT = "https://script.google.com/macros/s/AKfycbyhJywFZZhhMx_nOKQHdr-YEaG94fRQTGgMX311l8oYhUZzBxhU3RH-mCcFwdkLe3-CPA/exec";
  var started = Date.now();
  document.addEventListener("submit", function (ev) {
    var f = ev.target;
    if (!f.getAttribute || !f.getAttribute("data-send")) return;
    ev.preventDefault();
    var btn = f.querySelector("button[type=submit]");
    if (btn && btn.getAttribute("aria-busy") === "true") return;
    var data = new URLSearchParams(new FormData(f));
    data.set("form", f.getAttribute("data-send"));
    data.set("t", String(started));
    data.set("page", location.href.split("#")[0]);
    if (window.LISTING && window.LISTING.title) data.set("listing", window.LISTING.title);
    f.classList.remove("sent", "failed");
    if (btn) { btn.setAttribute("aria-busy", "true"); btn.disabled = true; btn.dataset.label = btn.textContent; btn.textContent = "Sending…"; }
    function done(ok) {
      if (btn) { btn.removeAttribute("aria-busy"); btn.disabled = false; btn.textContent = btn.dataset.label; }
      f.classList.add(ok ? "sent" : "failed");
      var box = f.querySelector(ok ? ".done" : ".fail");
      if (box) box.focus();
    }
    fetch(ENDPOINT, { method: "POST", body: data })
      .then(function (r) { return r.json(); })
      .then(function (j) { done(!!(j && j.ok)); })
      .catch(function () { done(false); });
  });
})();
