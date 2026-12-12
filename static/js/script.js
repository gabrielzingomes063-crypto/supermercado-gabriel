
document.addEventListener("DOMContentLoaded", () => {
    console.log("Supermercado Gabriel iniciado.");

    const forms = document.querySelectorAll("form");

    forms.forEach(form => {
        form.addEventListener("submit", () => {
            console.log("Enviando formulário...");
        });
    });
});
