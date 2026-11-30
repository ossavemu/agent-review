// Size-triage simulator. Same rules as simulator.py (and the harness):
// any metric over red -> RED; any over green -> GRAY; otherwise GREEN.
// GRAY: review if mixed and risky < split, or mechanical >= mech and
// risky < split; otherwise split. Event delegation, because htmz inserts
// the simulator after load and scripts inside fragments never run.
(function () {
  "use strict";
  var fmt = new Intl.NumberFormat("en-US");

  function cfg(root) {
    if (!root._cfg) root._cfg = JSON.parse(root.getAttribute("data-sim"));
    return root._cfg;
  }

  function update(root) {
    var c = cfg(root);
    var values = {};
    var reds = [], grays = [];
    c.metrics.forEach(function (m) {
      var key = m[0], g = m[1], r = m[2];
      var input = root.querySelector('input[name="' + key + '"]');
      var v = Number(input.value);
      values[key] = v;
      var row = input.closest(".sim-row");
      var zone = v > r ? "red" : v > g ? "gray" : "green";
      row.setAttribute("data-zone", zone);
      row.querySelector(".sim-val").textContent = fmt.format(v);
      if (v > r) reds.push(key); else if (v > g) grays.push(key);
    });
    var band = reds.length ? "red" : grays.length ? "gray" : "green";
    var over = (band === "red" ? reds : grays).map(function (k) { return c.labels[k].toLowerCase(); }).join(c.join);
    var bandEl = root.querySelector(".sim-band");
    bandEl.setAttribute("data-band", band);
    bandEl.textContent = c.band[band];
    root.querySelector(".sim-why").textContent = c.why[band].replace("{over}", over);

    var jevEl = root.querySelector(".sim-jev");
    jevEl.hidden = band !== "gray";
    var p = {};
    ["mixed", "risky", "mech"].forEach(function (k) {
      var input = root.querySelector('input[name="p-' + k + '"]');
      p[k] = Number(input.value);
      input.parentNode.querySelector(".sim-val").textContent = p[k].toFixed(2);
    });
    var verdict, rule;
    if (Math.max(p.mixed, p.risky) < c.split) { verdict = "review"; rule = "none"; }
    else if (p.mech >= c.mech && p.risky < c.split) { verdict = "review"; rule = "mech"; }
    else { verdict = "split"; rule = "split"; }
    var vEl = root.querySelector(".sim-verdict");
    vEl.setAttribute("data-v", verdict);
    vEl.textContent = c.verdict[verdict];
    root.querySelector(".sim-rule").textContent = c.rule[rule];
  }

  document.addEventListener("input", function (ev) {
    var root = ev.target.closest && ev.target.closest("[data-sim]");
    if (root) update(root);
  });

  document.addEventListener("click", function (ev) {
    var btn = ev.target.closest && ev.target.closest("[data-preset]");
    if (!btn) return;
    var root = btn.closest("[data-sim]");
    var preset = cfg(root).presets[btn.getAttribute("data-preset")];
    Object.keys(preset).forEach(function (k) {
      root.querySelector('input[name="' + k + '"]').value = preset[k];
    });
    root.querySelectorAll("[data-preset]").forEach(function (b) {
      b.setAttribute("aria-pressed", b === btn ? "true" : "false");
    });
    update(root);
  });
})();

// Table of contents: highlight the section in view and show reading progress.
(function () {
  "use strict";
  var tree = document.querySelector(".tree");
  var article = document.querySelector("article");
  if (!tree || !article) return;
  var links = {};
  tree.querySelectorAll("ol a").forEach(function (a) { links[a.getAttribute("href").slice(1)] = a; });
  var fill = tree.querySelector(".progress .fill");
  var pct = tree.querySelector(".progress .pct");

  if ("IntersectionObserver" in window) {
    var visible = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { visible[en.target.id] = en.isIntersecting; });
      var current = null;
      article.querySelectorAll("section[id]").forEach(function (s) { if (!current && visible[s.id]) current = s.id; });
      if (!current) return;
      Object.keys(links).forEach(function (id) { links[id].classList.toggle("on", id === current); });
    }, { rootMargin: "-15% 0px -60% 0px" });
    article.querySelectorAll("section[id]").forEach(function (s) { io.observe(s); });
  }

  var ticking = false;
  function progress() {
    ticking = false;
    var r = article.getBoundingClientRect();
    var total = r.height - window.innerHeight;
    var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 1;
    var n = Math.round(p * 100);
    fill.style.width = n + "%";
    pct.textContent = n + "%";
  }
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(progress); }
  }, { passive: true });
  window.addEventListener("resize", progress);
  progress();
})();

// Deep link to a flow: #flow-<slug> loads that step on page load.
(function () {
  "use strict";
  var m = location.hash.match(/^#flow-([\w-]+)$/);
  if (!m) return;
  var a = document.querySelector('.steps a[data-slug="' + m[1] + '"]');
  if (!a) return;
  a.closest("section").scrollIntoView();
  a.click();
})();
