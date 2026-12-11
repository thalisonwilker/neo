(function () {
  var root = document.documentElement;
  var icon = document.querySelector('#theme-toggle i');
  function syncIcon() { if (icon) icon.className = 'ti ' + (root.getAttribute('data-bs-theme') === 'dark' ? 'ti-sun' : 'ti-moon'); }
  syncIcon();
  var tt = document.getElementById('theme-toggle');
  if (tt) tt.addEventListener('click', function () {
    var next = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-bs-theme', next); localStorage.setItem('neo-theme', next); syncIcon();
    document.dispatchEvent(new CustomEvent('neo:theme', { detail: next }));
  });
  var st = document.getElementById('sidebar-toggle');
  if (st) st.addEventListener('click', function () {
    root.classList.toggle('sidebar-collapsed');
    localStorage.setItem('neo-sidebar', root.classList.contains('sidebar-collapsed') ? 'collapsed' : 'open');
  });

  // Kanban: arrastar cards entre colunas (HTMX faz o POST)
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
