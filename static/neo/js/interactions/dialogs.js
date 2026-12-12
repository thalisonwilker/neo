// Diálogos (modal/drawer): abrem ao receber conteúdo via HTMX; fecham com Esc (nativo) ou clique no fundo.
(function () {
  document.body.addEventListener('htmx:afterSwap', function (e) {
    var body = e.target; if (!body || !body.classList || !body.classList.contains('neo-dialog-body')) return;
    var d = body.closest('dialog'); if (d && !d.open) d.showModal();
  });
  document.querySelectorAll('dialog[data-neo-autoopen]').forEach(function (d) { d.showModal(); });
  document.addEventListener('click', function (e) { if (e.target.matches && e.target.matches('dialog.neo-dialog')) e.target.close(); });
})();
