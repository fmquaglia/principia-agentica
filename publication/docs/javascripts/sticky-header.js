// Collapse the masthead once the page scrolls, keeping only the nav row
// (tabs + theme toggle + search) sticky at the top.
(function () {
  function update() {
    var header = document.querySelector(".md-header");
    if (!header) return;
    header.classList.toggle("md-header--scrolled", window.scrollY > 48);
  }
  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update, { passive: true });
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", update);
  } else {
    update();
  }
  if (window.document$ && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(update);
  }
})();
