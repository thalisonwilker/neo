// Workspaces do menu global: cada grupo (Home, Entrega, Financeiro, IA, Integrações) mostra só o seu menu.
(function () {
  var groups = document.querySelectorAll('[data-ws-group]');
  if (!groups.length) return;
  var tabs = document.querySelectorAll('.neo-ws-switch [data-ws]');
  function show(key) {
    groups.forEach(function (g) { g.hidden = g.dataset.wsGroup !== key; });
    tabs.forEach(function (t) { var on = t.dataset.ws === key; t.classList.toggle('active', on); t.setAttribute('aria-selected', on ? 'true' : 'false'); });
  }
  var current = document.querySelector('[data-ws-group] .neo-nav-link.active');
  var key = current ? current.closest('[data-ws-group]').dataset.wsGroup : (localStorage.getItem('neo-ws') || 'home');
  show(key);
  tabs.forEach(function (t) { t.addEventListener('click', function () { localStorage.setItem('neo-ws', t.dataset.ws); show(t.dataset.ws); }); });
})();
