// Keep the copyright year current: replace the literal year in the footer with
// the visitor's current year. Works with Material's instant navigation
// (document$ emits on every page load) and on a plain first load.
(function () {
  function apply() {
    var el = document.querySelector(".md-copyright__highlight");
    if (!el) return;
    el.textContent = el.textContent.replace(/\b\d{4}\b/, String(new Date().getFullYear()));
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", apply);
  } else {
    apply();
  }
  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(apply);
  }
})();
