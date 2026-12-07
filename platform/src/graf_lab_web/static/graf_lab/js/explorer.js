(function () {
    "use strict";

    const dialog = document.getElementById("load-dialog");
    const form = document.getElementById("load-form");
    const themeToggle = document.getElementById("theme-toggle");
    const loadSubmit = form.querySelector('[type="submit"]');
    const loadingAvailable = !loadSubmit.disabled;

    function updateThemeLabel() {
        themeToggle.setAttribute("aria-label", document.documentElement.dataset.theme === "dark"
            ? "Uključi svetlu temu" : "Uključi tamnu temu");
    }

    themeToggle.addEventListener("click", () => {
        const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
        document.documentElement.dataset.theme = theme;
        try {
            localStorage.setItem("graf-lab-theme", theme);
        } catch (_) {
            // Theme switching remains available without persistence.
        }
        updateThemeLabel();
    });
    updateThemeLabel();

    document.querySelectorAll(".load-button").forEach(button => {
        button.addEventListener("click", () => dialog.showModal());
    });
    document.querySelectorAll(".close-dialog").forEach(button => {
        button.addEventListener("click", () => dialog.close());
    });
    dialog.addEventListener("click", event => {
        const bounds = dialog.getBoundingClientRect();
        if (event.target === dialog && (
            event.clientX < bounds.left || event.clientX > bounds.right ||
            event.clientY < bounds.top || event.clientY > bounds.bottom
        )) {
            dialog.close();
        }
    });

    function updateFileMethod() {
        const upload = form.elements.method.value === "upload";
        document.getElementById("path-fields").hidden = upload;
        document.getElementById("upload-fields").hidden = !upload;
        form.elements.path.disabled = upload;
        form.elements.path.required = !upload;
        form.elements.file.disabled = !upload;
        form.elements.file.required = upload;
    }
    form.querySelectorAll('[name="method"]').forEach(input => {
        input.addEventListener("change", updateFileMethod);
    });
    updateFileMethod();
    if (dialog.dataset.open === "true") dialog.showModal();

    form.addEventListener("submit", () => {
        loadSubmit.disabled = true;
        loadSubmit.textContent = "Učitavanje…";
    });
    window.addEventListener("pageshow", () => {
        loadSubmit.disabled = !loadingAvailable;
        loadSubmit.textContent = "Učitaj graf";
    });

    const visualizerForm = document.getElementById("visualizer-form");
    if (visualizerForm) {
        visualizerForm.querySelector('[type="submit"]').hidden = true;
        visualizerForm.elements.visualizer.addEventListener("change", () => visualizerForm.requestSubmit());
    }

    const graphContainer = document.querySelector(".graf-lab-visualization");
    if (graphContainer) {
        try {
            const context = GrafLabVisualization.renderDefaultGraph(graphContainer);
            const resize = new ResizeObserver(() => {
                const width = graphContainer.clientWidth;
                const height = graphContainer.clientHeight;
                context.svg.attr("viewBox", [0, 0, width, height]);
                context.simulation.force("center", d3.forceCenter(width / 2, height / 2));
                context.simulation.alpha(0.3).restart();
            });
            resize.observe(graphContainer);
        } catch (error) {
            console.error(error);
            const message = document.getElementById("render-error");
            message.textContent = "Prikaz nije učitan. Proverite internet vezu potrebnu za D3.js i osvežite stranicu.";
            message.hidden = false;
        }
    }
})();
