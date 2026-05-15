document.addEventListener("DOMContentLoaded", () => {
    const root = document.documentElement;
    const settingsBtn = document.getElementById("settingsBtn");
    const settingsPanel = document.getElementById("settingsPanel");
    const themeButtons = document.querySelectorAll("[data-theme]");
    const densityToggle = document.getElementById("densityToggle");
    const animToggle = document.getElementById("animToggle");
    const notifyToggle = document.getElementById("notifyToggle");
    const searchInput = document.getElementById("searchInput");
    const genreSelect = document.getElementById("genreSelect");
    const yearSelect = document.getElementById("yearSelect");
    const cards = document.querySelectorAll(".book-card");
    const favButtons = document.querySelectorAll("[data-fav]");
    const themeLabel = document.getElementById("currentThemeLabel");
    const toast = document.getElementById("notifyToast");

    function setTheme(theme) {
        root.setAttribute("data-theme", theme);
        localStorage.setItem("theme", theme);
        if (themeLabel) {
            themeLabel.textContent = theme === "dark" ? "Тёмная" : theme === "paper" ? "Бумажная" : "Светлая";
        }
    }

    function setDensity(dense) {
        document.body.classList.toggle("dense-mode", dense);
        localStorage.setItem("dense", dense ? "1" : "0");
        if (densityToggle) densityToggle.classList.toggle("on", dense);
    }

    function setAnim(enabled) {
        document.body.classList.toggle("no-anim", !enabled);
        localStorage.setItem("anim", enabled ? "1" : "0");
        if (animToggle) animToggle.classList.toggle("on", enabled);
    }

    function setNotify(enabled) {
        localStorage.setItem("notify", enabled ? "1" : "0");
        if (notifyToggle) notifyToggle.classList.toggle("on", enabled);
    }

    settingsBtn?.addEventListener("click", (e) => {
        e.stopPropagation();
        settingsPanel.classList.toggle("open");
    });

    document.addEventListener("click", (e) => {
        if (settingsPanel && !settingsPanel.contains(e.target) && e.target !== settingsBtn) {
            settingsPanel.classList.remove("open");
        }
    });

    themeButtons.forEach(btn => {
        btn.addEventListener("click", () => setTheme(btn.dataset.theme));
    });

    densityToggle?.addEventListener("click", () => {
        setDensity(!document.body.classList.contains("dense-mode"));
    });

    animToggle?.addEventListener("click", () => {
        setAnim(!document.body.classList.contains("no-anim"));
    });

    notifyToggle?.addEventListener("click", () => {
        setNotify(localStorage.getItem("notify") !== "1");
    });

    const savedTheme = localStorage.getItem("theme") || "light";
    setTheme(savedTheme);
    setDensity(localStorage.getItem("dense") === "1");
    setAnim(localStorage.getItem("anim") !== "0");
    setNotify(localStorage.getItem("notify") === "1");

    function filterBooks() {
        const q = (searchInput?.value || "").trim().toLowerCase();
        const genre = (genreSelect?.value || "all").toLowerCase();
        const year = yearSelect?.value || "all";

        cards.forEach(card => {
            const title = (card.dataset.title || "").toLowerCase();
            const author = (card.dataset.author || "").toLowerCase();
            const cardGenre = (card.dataset.genre || "").toLowerCase();
            const cardYear = String(card.dataset.year || "");

            const matchQ = !q || title.includes(q) || author.includes(q);
            const matchGenre = genre === "all" || cardGenre === genre;
            const matchYear =
                year === "all" ||
                (year === "1900" && parseInt(cardYear, 10) < 1900) ||
                (year === "1950" && parseInt(cardYear, 10) < 1950) ||
                (year === "2000" && parseInt(cardYear, 10) < 2000);

            card.style.display = (matchQ && matchGenre && matchYear) ? "" : "none";
        });
    }

    searchInput?.addEventListener("input", filterBooks);
    genreSelect?.addEventListener("change", filterBooks);
    yearSelect?.addEventListener("change", filterBooks);

    favButtons.forEach(btn => {
        const key = "fav_" + btn.dataset.fav;
        if (localStorage.getItem(key) === "1") {
            btn.classList.add("active");
            btn.textContent = "♥";
        }

        btn.addEventListener("click", () => {
            const active = btn.classList.toggle("active");
            btn.textContent = active ? "♥" : "♡";
            localStorage.setItem(key, active ? "1" : "0");
        });
    });

    if (localStorage.getItem("notify") === "1" && toast) {
        toast.classList.add("show");
        setTimeout(() => toast.classList.remove("show"), 2600);
    }

    filterBooks();
});
