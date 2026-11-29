// Runs in <head> so the page is drawn in the saved theme straight away (no white flash).
(function () {
    var theme = null;
    try { theme = localStorage.getItem("em-theme"); } catch (e) { /* storage blocked: use the system setting */ }
    if (!theme && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) theme = "dark";
    document.documentElement.setAttribute("data-theme", theme === "dark" ? "dark" : "light");
})();
