/* The privacy page follows the light/dark choice made in the app's settings ("auto" follows the device). */
try { const t = localStorage.getItem("theme"); if (t === "light" || t === "dark") document.documentElement.dataset.theme = t; } catch { /* storage blocked: follow the device */ }
