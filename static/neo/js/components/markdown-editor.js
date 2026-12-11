// Editor Markdown (Editar / Visualizar) para <textarea data-markdown>. Pré-visualização sanitizada no servidor.
(function () {
  function csrf() { try { return JSON.parse(document.body.getAttribute('hx-headers'))['X-CSRFToken']; } catch (e) { return ''; } }
  document.querySelectorAll('textarea[data-markdown]').forEach(function (ta) {
    var wrap = document.createElement('div'); wrap.className = 'neo-md';
    wrap.innerHTML = '<div class="neo-md-tabs" role="tablist"><button type="button" role="tab" class="active" data-m="edit">Editar</button><button type="button" role="tab" data-m="preview">Visualizar</button><a class="neo-md-help" href="https://www.markdownguide.org/cheat-sheet/" target="_blank" rel="noopener">Ajuda Markdown</a></div><div class="neo-md-preview markdown" hidden></div>';
    ta.parentNode.insertBefore(wrap, ta); wrap.insertBefore(ta, wrap.querySelector('.neo-md-preview'));
    var prev = wrap.querySelector('.neo-md-preview'), tabs = wrap.querySelectorAll('[data-m]');
    tabs.forEach(function (b) {
      b.addEventListener('click', function () {
        tabs.forEach(function (x) { x.classList.toggle('active', x === b); x.setAttribute('aria-selected', x === b); });
        var preview = b.dataset.m === 'preview'; ta.hidden = preview; prev.hidden = !preview;
        if (!preview) return;
        prev.innerHTML = '<span class="neo-spinner"></span>';
        var body = new URLSearchParams({ text: ta.value });
        fetch('/markdown/preview/', { method: 'POST', headers: { 'X-CSRFToken': csrf(), 'Content-Type': 'application/x-www-form-urlencoded' }, body: body, credentials: 'same-origin' })
          .then(function (r) { return r.text(); }).then(function (h) { prev.innerHTML = h; })
          .catch(function () { prev.textContent = 'Não foi possível gerar a visualização.'; });
      });
    });
  });
})();
