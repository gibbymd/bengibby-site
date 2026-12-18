/* Photo gallery on a listing page: thumbnail tray, main photo, full-screen view. Data in window.LISTING. */
(function () {
  var L = window.LISTING, g = document.getElementById("gallery");
  if (!L || !g) return;
  var P = L.photos, n = P.length, i = 0;
  var main = document.getElementById("lmainimg"), count = g.querySelector(".lcount");
  var thumbs = g.querySelectorAll(".ltray button");
  var d = document.createElement("dialog");
  d.className = "gal"; d.setAttribute("aria-label", "Photos of " + L.title);
  d.innerHTML = '<div class="gbar"><span class="gcap"></span><button type="button" class="gx" aria-label="Close full screen">&times;</button></div>' +
    '<figure><img alt=""><button type="button" class="gp" aria-label="Previous photo">&#8249;</button><button type="button" class="gn" aria-label="Next photo">&#8250;</button></figure>' +
    '<div class="gfoot"><span class="gnum" aria-live="polite"></span></div>';
  document.body.appendChild(d);
  var big = d.querySelector("figure img");
  d.querySelector(".gcap").textContent = L.title;

  function show(k, fromTray) {
    i = (k + n) % n;
    main.src = P[i][0]; main.alt = P[i][1];
    big.src = P[i][0]; big.alt = P[i][1];
    count.textContent = (i + 1) + " of " + n;
    d.querySelector(".gnum").textContent = (i + 1) + " of " + n;
    thumbs.forEach(function (b, j) {
      if (j === i) { b.setAttribute("aria-current", "true"); } else { b.removeAttribute("aria-current"); }
    });
    var t = thumbs[i];
    if (t && !fromTray) {
      var tray = t.parentNode.parentNode;
      tray.scrollTo({ left: t.offsetLeft - (tray.clientWidth - t.offsetWidth) / 2, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    }
  }
  thumbs.forEach(function (b) { b.addEventListener("click", function () { show(+b.dataset.i, true); }); });
  g.querySelector(".lmain .gp").onclick = function () { show(i - 1); };
  g.querySelector(".lmain .gn").onclick = function () { show(i + 1); };
  g.querySelector(".lzoom").onclick = function () { d.showModal(); };
  d.querySelector(".gx").onclick = function () { d.close(); };
  d.querySelector("figure .gp").onclick = function () { show(i - 1); };
  d.querySelector("figure .gn").onclick = function () { show(i + 1); };
  d.addEventListener("click", function (e) { if (e.target === d) d.close(); });
  function keys(e) {
    if (e.key === "ArrowLeft") { show(i - 1); e.preventDefault(); }
    if (e.key === "ArrowRight") { show(i + 1); e.preventDefault(); }
  }
  d.addEventListener("keydown", keys);
  g.querySelector(".lmain").addEventListener("keydown", keys);
  g.querySelector(".ltray").addEventListener("keydown", function (e) {
    var k = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: n - 1 }[e.key];
    if (k === undefined) return;
    e.preventDefault(); show(k); thumbs[i].focus();
  });
  function swipe(el) {
    var sx = null;
    el.addEventListener("touchstart", function (e) { sx = e.touches[0].clientX; }, { passive: true });
    el.addEventListener("touchend", function (e) {
      if (sx === null) return;
      var dx = e.changedTouches[0].clientX - sx;
      if (Math.abs(dx) > 40) show(dx < 0 ? i + 1 : i - 1);
      sx = null;
    });
  }
  swipe(main); swipe(big);
  var m = location.hash.match(/^#photo-(\d+)$/);
  show(m ? Math.min(Math.max(+m[1] - 1, 0), n - 1) : 0);
  if (m) g.scrollIntoView();
  var f = document.getElementById("askForm");
  if (f) f.addEventListener("submit", function (e) { e.preventDefault(); f.classList.add("sent"); f.querySelector(".done").focus(); });
})();
