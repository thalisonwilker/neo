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


// Tokens para JS (gráficos): lê as variáveis CSS do tema atual.
window.neoToken = function (name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); };
window.neoPalette = function (prefix, n) { var out = []; for (var i = 1; i <= n; i++) { out.push(window.neoToken(prefix + i)); } return out; };
