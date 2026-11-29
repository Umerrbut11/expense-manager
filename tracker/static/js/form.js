// Add / edit form: category chips, live preview, quick date buttons.
(function () {
    var select = document.getElementById("id_category");
    var picker = document.getElementById("categoryPicker");
    var ICONS = { Food: "🍔", Transport: "🚌", Utilities: "💡", Entertainment: "🎬", Housing: "🏠", Other: "📦" };

    if (select && picker) {
        Array.prototype.forEach.call(select.options, function (opt) {
            if (!opt.value) return;
            var b = document.createElement("button");
            b.type = "button";
            b.className = "chip-option" + (opt.selected ? " active" : "");
            b.dataset.value = opt.value;
            b.setAttribute("aria-pressed", opt.selected ? "true" : "false");
            b.textContent = (ICONS[opt.value] || "") + " " + opt.textContent;
            b.addEventListener("click", function () {
                select.value = opt.value;
                picker.querySelectorAll(".chip-option").forEach(function (c) {
                    var on = c.dataset.value === opt.value;
                    c.classList.toggle("active", on);
                    c.setAttribute("aria-pressed", on ? "true" : "false");
                });
                update();
            });
            picker.appendChild(b);
        });
        select.classList.add("visually-hidden");
        select.setAttribute("tabindex", "-1");
    }

    var title = document.getElementById("id_title");
    var amount = document.getElementById("id_amount");
    var currency = document.getElementById("id_currency");
    var outAmount = document.getElementById("previewAmount");
    var outTitle = document.getElementById("previewTitle");
    var SYMBOLS = { USD: "$", PKR: "₨" };

    function update() {
        if (!outAmount) return;
        var v = parseFloat(amount && amount.value);
        var sym = SYMBOLS[currency && currency.value] || "";
        outAmount.textContent = isFinite(v) && v > 0 ? "−" + sym + v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—";
        var cat = select && select.value ? (ICONS[select.value] || "") + " " + select.value : "";
        outTitle.textContent = [title && title.value.trim(), cat].filter(Boolean).join(" · ");
        if (amount) amount.classList.toggle("invalid", amount.value !== "" && !(v > 0));
    }
    [title, amount, currency].forEach(function (f) { if (f) f.addEventListener("input", update); });
    update();

    var date = document.getElementById("id_date");
    document.querySelectorAll("[data-days-ago]").forEach(function (b) {
        b.addEventListener("click", function () {
            var d = new Date();
            d.setDate(d.getDate() - Number(b.dataset.daysAgo));
            var pad = function (n) { return String(n).padStart(2, "0"); };
            if (date) date.value = d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
        });
    });
})();
