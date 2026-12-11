// Feedback: toasts (HX-Trigger {"neo:toast": "mensagem"}), estado de envio e proteção contra duplo envio.
(function () {
  function toast(msg, kind) {
    var box = document.getElementById('neo-toasts'); if (!box || !msg) return;
    var t = document.createElement('div'); t.className = 'neo-alert neo-alert-' + (kind || 'warning'); t.setAttribute('role', 'status');
    t.textContent = msg; box.appendChild(t); setTimeout(function () { t.remove(); }, 6000);
  }
  window.neoToast = toast;
  document.body.addEventListener('neo:toast', function (e) { toast(typeof e.detail === 'string' ? e.detail : (e.detail && e.detail.value) || ''); });
  document.addEventListener('submit', function (e) {
    var f = e.target; if (!f.matches || !f.matches('form[data-neo-submit], form.fin-form')) return;
    if (f.dataset.busy === '1') { e.preventDefault(); return; }
    f.dataset.busy = '1'; var b = f.querySelector('button[type=submit], button:not([type])');
    if (b) { b.disabled = true; b.dataset.label = b.textContent; b.innerHTML = '<span class="neo-spinner" aria-hidden="true"></span> Salvando…'; }
  });
  document.body.addEventListener('htmx:afterRequest', function (e) { var f = e.target && e.target.closest && e.target.closest('form'); if (f) { f.dataset.busy = ''; } });
})();
