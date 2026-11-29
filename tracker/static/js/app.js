// Shared behaviour for every page: theme switch, toasts, show-password, password strength.
(function () {
    var root = document.documentElement;

    var toggle = document.getElementById("themeToggle");
    if (toggle) {
        var icon = function () { toggle.textContent = root.getAttribute("data-theme") === "dark" ? "☀️" : "🌙"; };
        icon();
        toggle.addEventListener("click", function () {
            var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
            root.setAttribute("data-theme", next);
            try { localStorage.setItem("em-theme", next); } catch (e) { /* ignore */ }
            icon();
            document.dispatchEvent(new CustomEvent("themechange"));
        });
    }

    document.querySelectorAll(".toast").forEach(function (toast, i) {
        var close = function () { toast.classList.add("leaving"); setTimeout(function () { toast.remove(); }, 250); };
        toast.querySelector(".toast-close").addEventListener("click", close);
        setTimeout(close, 4000 + i * 500);
    });

    document.querySelectorAll(".show-pass").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var input = document.getElementById(btn.dataset.for);
            if (!input) return;
            var hidden = input.type === "password";
            input.type = hidden ? "text" : "password";
            btn.textContent = hidden ? "Hide" : "Show";
        });
    });

    var strength = document.getElementById("strength");
    var pass = document.getElementById("id_password1");
    if (strength && pass) {
        var bar = strength.querySelector(".strength-bar");
        var text = strength.querySelector(".strength-text");
        pass.addEventListener("input", function () {
            var v = pass.value, score = 0;
            if (v.length >= 10) score++;
            if (v.length >= 14) score++;
            if (/[A-Z]/.test(v) && /[a-z]/.test(v)) score++;
            if (/\d/.test(v)) score++;
            if (/[^A-Za-z0-9]/.test(v)) score++;
            if (/^\d+$/.test(v) || v.length < 10) score = Math.min(score, 1);
            var labels = ["Too weak", "Weak", "Fair", "Good", "Strong", "Very strong"];
            strength.dataset.level = String(score);
            bar.style.setProperty("--w", (score / 5 * 100) + "%");
            text.textContent = v ? labels[score] + (v.length < 10 ? " · at least 10 characters" : "") : "At least 10 characters, not only numbers.";
        });
    }
})();
