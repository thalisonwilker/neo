(function () {
  var root = document.documentElement;

  // ---- tema (escuro por padrão; preferência persistida) ----
  var icon = document.querySelector('#theme-toggle i');
  function syncIcon() { if (icon) icon.className = 'ti ' + (root.getAttribute('data-bs-theme') === 'dark' ? 'ti-sun' : 'ti-moon'); }
  syncIcon();
  var tt = document.getElementById('theme-toggle');
  if (tt) tt.addEventListener('click', function () {
    var next = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-bs-theme', next); localStorage.setItem('neo-theme', next); syncIcon();
    document.dispatchEvent(new CustomEvent('neo:theme', { detail: next }));
  });

  // ---- sidebar: recolher (desktop, preferência persistida) e drawer (mobile) ----
  var st = document.getElementById('sidebar-toggle');
  if (st) st.addEventListener('click', function () {
    root.classList.toggle('sidebar-collapsed');
    localStorage.setItem('neo-sidebar', root.classList.contains('sidebar-collapsed') ? 'collapsed' : 'open');
  });
  var mt = document.getElementById('menu-toggle'), bd = document.getElementById('sidebar-backdrop');
  function drawer(open) { root.classList.toggle('drawer-open', open); }
  if (mt) mt.addEventListener('click', function () { drawer(!root.classList.contains('drawer-open')); });
  if (bd) bd.addEventListener('click', function () { drawer(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') drawer(false); });
  var sb = document.getElementById('sidebar');
  if (sb) sb.addEventListener('click', function (e) { if (e.target.closest('a')) drawer(false); });

  // ---- Kanban: arrastar cards entre colunas (HTMX faz o POST) ----
  document.addEventListener('dragstart', function (e) {
    var c = e.target.closest && e.target.closest('.kanban-card');
    if (c) { e.dataTransfer.setData('text/plain', c.dataset.url); }
  });
  document.addEventListener('dragover', function (e) {
    var col = e.target.closest && e.target.closest('.kanban-col');
    if (col) { e.preventDefault(); col.classList.add('drag-over'); }
  });
  document.addEventListener('dragleave', function (e) {
    var col = e.target.closest && e.target.closest('.kanban-col'); if (col) col.classList.remove('drag-over');
  });
  document.addEventListener('drop', function (e) {
    var col = e.target.closest && e.target.closest('.kanban-col');
    if (!col) return;
    e.preventDefault(); col.classList.remove('drag-over');
    var url = e.dataTransfer.getData('text/plain');
    if (url) htmx.ajax('POST', url, { values: { status: col.dataset.status }, swap: 'none' });
  });
})();

// Avisos rápidos (HX-Trigger {"neo:toast": "mensagem"})
document.body.addEventListener('neo:toast', function (e) {
  var msg = typeof e.detail === 'string' ? e.detail : (e.detail && e.detail.value) || '';
  if (!msg) return;
  var t = document.createElement('div');
  t.className = 'alert alert-warning'; t.setAttribute('role', 'alert');
  t.style.cssText = 'position:fixed;right:20px;bottom:20px;max-width:380px;z-index:2000;box-shadow:0 8px 24px rgba(0,0,0,.4)';
  t.textContent = msg; document.body.appendChild(t);
  setTimeout(function () { t.remove(); }, 6000);
});

// Widgets opcionais: ocultar/restaurar (preferência no navegador)
(function () {
  document.querySelectorAll('[data-widget]').forEach(function (w) {
    if (localStorage.getItem('neo-hide-' + w.dataset.widget) === '1') {
      w.style.display = 'none';
      var r = document.getElementById('widgets-restore');
      if (r) { r.hidden = false; r.addEventListener('click', function (ev) { ev.preventDefault(); localStorage.removeItem('neo-hide-' + w.dataset.widget); location.reload(); }); }
    }
  });
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-widget-hide]'); if (!b) return;
    localStorage.setItem('neo-hide-' + b.dataset.widgetHide, '1');
    var w = document.querySelector('[data-widget="' + b.dataset.widgetHide + '"]'); if (w) w.style.display = 'none';
  });
})();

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
