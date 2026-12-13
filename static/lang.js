// Optional progressive enhancement: a first visit to a page of the default language is sent to the
// language of the browser if we have it. A direct link to another language (e.g. /en/) is never
// redirected, and an explicit click on the language switcher is remembered.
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

  if (current !== root.dataset.default) return; // direct link to another language: stay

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
