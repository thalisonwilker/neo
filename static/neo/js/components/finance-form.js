// Financeiro: mostra só os campos relevantes ao tipo de movimentação
(function () {
  function apply(sel) {
    var form = sel.form; if (!form) return;
    var k = sel.value;
    var rules = { to_account: k === 'transfer', refund_of: k === 'refund', category: k !== 'transfer' };
    Object.keys(rules).forEach(function (n) {
      var f = form.querySelector('[name="' + n + '"]'); if (!f) return;
      var col = f.closest('.col-md-6, .col-12'); if (col) col.style.display = rules[n] ? '' : 'none';
    });
  }
  function scan() { document.querySelectorAll('[data-fin-kind]').forEach(apply); }
  document.addEventListener('change', function (e) { if (e.target.matches && e.target.matches('[data-fin-kind]')) apply(e.target); });
  document.addEventListener('htmx:afterSwap', scan); document.addEventListener('DOMContentLoaded', scan);
})();
