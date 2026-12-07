// Apply the saved appearance before the page is painted.
(function () {
    let theme = "dark";
    try {
        theme = localStorage.getItem("graf-lab-theme") === "light" ? "light" : "dark";
    } catch (_) {
        // The default theme also works when browser storage is unavailable.
    }
    document.documentElement.dataset.theme = theme;
})();
