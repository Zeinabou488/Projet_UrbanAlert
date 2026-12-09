// ==========================================
// SCRIPT COMMUN URBANALERT
// Remplace les gestionnaires en ligne (onclick, onchange...) que la
// Content-Security-Policy interdit désormais.
// ==========================================

document.addEventListener('DOMContentLoaded', () => {

    // Fermeture automatique des messages flash après 4 secondes
    setTimeout(() => {
        document.querySelectorAll('.messages-container .alert').forEach(el => {
            bootstrap.Alert.getOrCreateInstance(el).close();
        });
    }, 4000);

    // <form data-confirmation="Message ?"> : demande confirmation avant l'envoi
    document.querySelectorAll('form[data-confirmation]').forEach(form => {
        form.addEventListener('submit', event => {
            if (!window.confirm(form.dataset.confirmation)) {
                event.preventDefault();
            }
        });
    });

    // <select data-envoi-auto> : envoie le formulaire dès que la valeur change
    document.querySelectorAll('select[data-envoi-auto]').forEach(select => {
        select.addEventListener('change', () => select.form.submit());
    });
});
