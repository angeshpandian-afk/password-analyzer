// Light / dark mode. Loaded in <head> so the theme is set before the page is drawn.
(function () {
  const KEY = "passguard-theme";
  const root = document.documentElement;
  const system = window.matchMedia("(prefers-color-scheme: dark)");

  // Only the theme name is stored. Storage can be blocked, so errors are ignored.
  const saved = () => {
    try {
      const value = localStorage.getItem(KEY);
      return value === "light" || value === "dark" ? value : null;
    } catch { return null; }
  };

  let choice = saved();

  function apply() {
    const theme = choice || (system.matches ? "dark" : "light");
    root.setAttribute("data-bs-theme", theme);
    const button = document.getElementById("themeToggle");
    if (button) {
      button.textContent = theme === "dark" ? "☀️ Light mode" : "🌙 Dark mode";
    }
  }

  apply();
  system.addEventListener("change", apply);
  window.addEventListener("storage", () => { choice = saved(); apply(); });

  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.getElementById("themeToggle").addEventListener("click", () => {
      choice = root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
      try { localStorage.setItem(KEY, choice); } catch { /* works for this page only */ }
      apply();
    });
  });
})();
