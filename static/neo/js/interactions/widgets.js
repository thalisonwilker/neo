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

