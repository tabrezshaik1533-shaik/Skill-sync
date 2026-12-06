document.querySelectorAll("form.analyze-form").forEach((form) => {
    form.addEventListener("submit", () => {
        const button = form.querySelector("button[type='submit']");
        if (!button) {
            return;
        }
        button.disabled = true;
        button.textContent = "Analyzing…";
    });
});
