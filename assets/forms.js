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
