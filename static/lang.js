// Optional progressive enhancement: on a first visit, send the visitor to the language of
// their browser if we have it. An explicit click on the language switcher is remembered.
(() => {
  const root = document.documentElement;
  const current = root.dataset.lang;
  const available = (root.dataset.langs || "").split(",");
  const key = "lang";

  document.querySelectorAll("a[data-switch]").forEach((a) => {
    a.addEventListener("click", () => {
      try { localStorage.setItem(key, a.dataset.switch); } catch { /* storage unavailable */ }
    });
  });

  let stored = null;
  try { stored = localStorage.getItem(key); } catch { /* storage unavailable */ }
  if (stored) return; // visitor already chose

  const wanted = (navigator.languages || [navigator.language])
    .map((l) => l.slice(0, 2).toLowerCase())
    .find((l) => available.includes(l));
  if (wanted && wanted !== current) {
    const target = document.querySelector(`a[data-switch="${wanted}"]`);
    if (target) location.replace(target.href);
  }
})();
