// Dashboard chart: switch currency (PKR / USD) and view (by category / last 6 months).
(function () {
    var el = document.getElementById("chart-data");
    var canvas = document.getElementById("expenseChart");
    if (!el || !canvas || typeof Chart === "undefined") return;

    var data = JSON.parse(el.textContent);
    var state = { currency: "PKR", view: "category" };
    var COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#64748b"];
    var empty = document.getElementById("chartEmpty");
    var legend = document.getElementById("chartLegend");
    var chart = null;

    try {
        var saved = JSON.parse(localStorage.getItem("em-chart") || "{}");
        if (saved.currency in data.byCategory) state.currency = saved.currency;
        if (saved.view === "month" || saved.view === "category") state.view = saved.view;
    } catch (e) { /* ignore */ }

    function css(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
    function money(v) {
        return data.symbols[state.currency] + Number(v).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 2 });
    }

    function render() {
        var sym = state.currency;
        var values = state.view === "category" ? data.categories.map(function (c) { return data.byCategory[sym][c]; }) : data.byMonth[sym];
        var labels = state.view === "category" ? data.categories : data.months;
        var total = values.reduce(function (a, b) { return a + b; }, 0);

        if (chart) chart.destroy();
        legend.innerHTML = "";
        empty.hidden = total > 0;
        canvas.hidden = total === 0;
        if (total === 0) return;

        var text = css("--text-muted"), grid = css("--border");
        if (state.view === "category") {
            chart = new Chart(canvas, {
                type: "doughnut",
                data: { labels: labels, datasets: [{ data: values, backgroundColor: COLORS, borderColor: css("--surface"), borderWidth: 3, hoverOffset: 12 }] },
                options: {
                    responsive: true, maintainAspectRatio: false, cutout: "68%",
                    plugins: {
                        legend: { display: false },
                        tooltip: { callbacks: { label: function (c) { return " " + c.label + ": " + money(c.raw) + " (" + Math.round(c.raw / total * 100) + "%)"; } } }
                    }
                },
                plugins: [{
                    id: "centerText",
                    afterDraw: function (c) {
                        var a = c.chartArea, ctx = c.ctx;
                        ctx.save();
                        ctx.textAlign = "center";
                        ctx.fillStyle = css("--text");
                        ctx.font = "700 18px system-ui, sans-serif";
                        ctx.fillText(money(total), (a.left + a.right) / 2, (a.top + a.bottom) / 2 + 2);
                        ctx.fillStyle = text;
                        ctx.font = "12px system-ui, sans-serif";
                        ctx.fillText("total", (a.left + a.right) / 2, (a.top + a.bottom) / 2 + 20);
                        ctx.restore();
                    }
                }]
            });
            labels.forEach(function (label, i) {
                if (!values[i]) return;
                var li = document.createElement("li");
                var dot = document.createElement("span");
                dot.className = "legend-dot";
                dot.style.background = COLORS[i % COLORS.length];
                li.appendChild(dot);
                li.appendChild(document.createTextNode(label + " · " + Math.round(values[i] / total * 100) + "%"));
                li.title = "Click to hide or show";
                li.addEventListener("click", function () {
                    chart.toggleDataVisibility(i);
                    chart.update();
                    li.classList.toggle("off");
                });
                legend.appendChild(li);
            });
        } else {
            chart = new Chart(canvas, {
                type: "bar",
                data: { labels: labels, datasets: [{ data: values, backgroundColor: css("--primary"), borderRadius: 8, maxBarThickness: 38 }] },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    scales: {
                        x: { grid: { display: false }, ticks: { color: text } },
                        y: { beginAtZero: true, grid: { color: grid }, ticks: { color: text, callback: function (v) { return money(v); } } }
                    },
                    plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return " " + money(c.raw); } } } }
                }
            });
        }
    }

    function sync() {
        document.querySelectorAll(".seg").forEach(function (b) { b.classList.toggle("active", b.dataset.currency === state.currency); });
        document.querySelectorAll(".tab").forEach(function (b) {
            var on = b.dataset.view === state.view;
            b.classList.toggle("active", on);
            b.setAttribute("aria-selected", on ? "true" : "false");
        });
        try { localStorage.setItem("em-chart", JSON.stringify(state)); } catch (e) { /* ignore */ }
        render();
    }

    document.querySelectorAll(".seg").forEach(function (b) { b.addEventListener("click", function () { state.currency = b.dataset.currency; sync(); }); });
    document.querySelectorAll(".tab").forEach(function (b) { b.addEventListener("click", function () { state.view = b.dataset.view; sync(); }); });
    document.addEventListener("themechange", render);

    // If only one currency has data, start on that one.
    var hasPKR = data.byMonth.PKR.some(Boolean) || data.categories.some(function (c) { return data.byCategory.PKR[c]; });
    var hasUSD = data.byMonth.USD.some(Boolean) || data.categories.some(function (c) { return data.byCategory.USD[c]; });
    if (!hasPKR && hasUSD) state.currency = "USD";
    sync();

    // Filters: changing the month or category submits straight away.
    var form = document.getElementById("filterForm");
    if (form) {
        form.querySelectorAll("select, input[type=month]").forEach(function (f) { f.addEventListener("change", function () { form.submit(); }); });
    }
})();
