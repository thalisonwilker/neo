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

// Copiar texto: <button data-neo-copy="id"> copia o conteúdo do json_script com esse id.
(function () {
  function fallback(text) { // contexto sem HTTPS não tem navigator.clipboard
    var a = document.createElement('textarea'); a.value = text; a.className = 'visually-hidden';
    document.body.appendChild(a); a.select();
    var ok = document.execCommand('copy'); a.remove();
    return ok ? Promise.resolve() : Promise.reject();
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-neo-copy]'); if (!b) return;
    var text = JSON.parse(document.getElementById(b.dataset.neoCopy).textContent);
    (navigator.clipboard ? navigator.clipboard.writeText(text) : fallback(text)).then(
      function () { window.neoToast('Descrição copiada em Markdown.', 'success'); },
      function () { window.neoToast('Não foi possível copiar a descrição.', 'danger'); });
  });
})();
