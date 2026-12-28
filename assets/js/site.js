/* Hushful Nights: progressive enhancements only. The site works without JS. */
(function () {
  "use strict";
  var d = document;
  var now = Date.now();

  /* Premieres: a facade whose premiere time has passed becomes playable. */
  d.querySelectorAll("[data-premiere]").forEach(function (el) {
    if (now >= Date.parse(el.getAttribute("data-premiere"))) el.removeAttribute("data-premiere");
  });

  /* YouTube click-to-load facade (privacy-enhanced youtube-nocookie.com). */
  d.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("a.yt") : null;
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
    if (a.hasAttribute("data-premiere")) return;          /* still scheduled: open YouTube */
    e.preventDefault();
    var f = d.createElement("iframe");
    f.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(a.getAttribute("data-yt")) +
      "?autoplay=1&rel=0&playsinline=1";
    f.title = a.getAttribute("data-title") || "YouTube video";
    f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    f.setAttribute("allowfullscreen", "");
    f.referrerPolicy = "strict-origin-when-cross-origin";
    a.parentNode.replaceChild(f, a);
    f.focus();
  });

  /* Home hero: silent loop, loaded after the page, never under reduced motion / data saver. */
  var v = d.querySelector(".hero-video");
  if (v) {
    var btn = d.querySelector(".hero-toggle");
    var rm = window.matchMedia("(prefers-reduced-motion: reduce)");
    var saver = navigator.connection && navigator.connection.saveData;
    var setBtn = function (playing) {
      if (!btn) return;
      btn.hidden = false;
      btn.setAttribute("aria-pressed", playing ? "false" : "true");   /* pressed = paused */
    };
    var start = function () {
      if (rm.matches || saver) return;
      if (!v.getAttribute("data-loaded")) {
        [["webm", "video/webm"], ["mp4", "video/mp4"]].forEach(function (s) {
          var el = d.createElement("source");
          var narrow = window.matchMedia("(max-width: 47.99rem)").matches;   /* portrait phones: vertical loop */
          var small = Math.max(window.innerWidth, window.innerHeight) < 900;
          el.src = v.getAttribute("data-" + s[0] + (narrow ? "-v" : small ? "-sm" : ""));
          el.type = s[1];
          v.appendChild(el);
        });
        v.setAttribute("data-loaded", "1");
        v.load();
      }
      var p = v.play();
      if (p && p.then) p.then(function () { v.classList.add("is-playing"); setBtn(true); }).catch(function () {});
    };
    var stop = function () { v.pause(); setBtn(false); };
    if (btn) btn.addEventListener("click", function () { v.paused ? start() : stop(); });
    if (rm.addEventListener) rm.addEventListener("change", function () { if (rm.matches) stop(); });
    var kick = function () { setTimeout(start, 400); };
    if (d.readyState === "complete") kick(); else window.addEventListener("load", kick);
  }

  /* Table of contents: highlight the section being read. */
  var toc = d.querySelector(".toc-desktop");
  if (toc) {
    var items = [];
    toc.querySelectorAll("a[href^='#']").forEach(function (a) {
      var h = d.getElementById(a.getAttribute("href").slice(1));
      if (h) items.push([h, a]);
    });
    var active = null, ticking = false;
    var update = function () {
      ticking = false;
      var cur = null;
      for (var i = 0; i < items.length; i++) {
        if (items[i][0].getBoundingClientRect().top < 140) cur = items[i][1]; else break;
      }
      if (cur !== active) {
        if (active) active.classList.remove("is-active");
        if (cur) cur.classList.add("is-active");
        active = cur;
      }
    };
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    update();
  }
})();
