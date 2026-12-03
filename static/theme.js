// Tema paginii (luminoasă / întunecată).
// Se încarcă în <head>, înainte de afișare, ca pagina să nu „clipească" în alb.
// Prima dată urmăm setarea sistemului; după un clic pe buton, alegerea se ține minte.

(function () {
  const root = document.documentElement;

  function savedTheme() {
    try { return localStorage.getItem("theme"); } catch (e) { return null; }
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;
    const button = document.getElementById("theme-toggle");
    if (button) {
      button.textContent = theme === "dark" ? "☀" : "☾";
      button.title = theme === "dark" ? "Temă luminoasă" : "Temă întunecată";
    }
  }

  const systemDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(savedTheme() || (systemDark ? "dark" : "light"));

  document.addEventListener("DOMContentLoaded", () => {
    const button = document.getElementById("theme-toggle");
    applyTheme(root.dataset.theme);   // textul butonului
    button.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      try { localStorage.setItem("theme", next); } catch (e) { /* fără memorare */ }
      applyTheme(next);
    });
  });
})();
