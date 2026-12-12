// Formulário em passos (um único POST) e listas de itens repetíveis. Sem JS, todas as seções ficam visíveis.
(function () {
  var form = document.querySelector('[data-neo-steps]');
  if (!form) return;
  var steps = Array.prototype.slice.call(form.querySelectorAll('[data-neo-step]'));
  var links = Array.prototype.slice.call(form.querySelectorAll('[data-neo-step-link]'));
  var prev = form.querySelector('[data-neo-step-prev]'), next = form.querySelector('[data-neo-step-next]');
  var current = 0;

  function show(i, focus) {
    current = Math.max(0, Math.min(steps.length - 1, i));
    steps.forEach(function (s, n) { s.hidden = n !== current; });
    links.forEach(function (a, n) {
      a.classList.toggle('active', n === current);
      if (n === current) a.setAttribute('aria-current', 'step'); else a.removeAttribute('aria-current');
    });
    var list = links[current].closest('ol'); // em telas estreitas, mantém o passo atual à vista
    list.scrollLeft += links[current].getBoundingClientRect().left - list.getBoundingClientRect().left
      - (list.clientWidth - links[current].offsetWidth) / 2;
    var guided = form.hasAttribute('data-neo-steps-guided');
    prev.hidden = !guided || current === 0;
    next.hidden = !guided || current === steps.length - 1;
    history.replaceState(history.state, '', '#' + steps[current].dataset.neoStep);
    if (focus) links[current].focus();
  }
  function indexOf(key) { return steps.findIndex(function (s) { return s.dataset.neoStep === key; }); }

  links.forEach(function (a, n) { a.addEventListener('click', function (e) { e.preventDefault(); show(n); }); });
  prev.addEventListener('click', function () { show(current - 1, true); });
  next.addEventListener('click', function () { show(current + 1, true); });

  // Marca os passos com erro e abre o primeiro deles.
  var first = -1;
  steps.forEach(function (s, n) {
    if (!s.querySelector('.neo-field-error, .neo-alert-danger')) return;
    links[n].querySelector('.neo-step-error').hidden = false;
    if (first < 0) first = n;
  });
  show(first >= 0 ? first : indexOf(location.hash.slice(1)));

  // Prévia do slug (o servidor é quem define: nomes repetidos ganham sufixo).
  var source = form.querySelector('[data-neo-slug-source]');
  var hint = source && source.parentElement.querySelector('.form-hint');
  if (hint) {
    var initial = hint.textContent;
    var preview = function () {
      var slug = source.value.normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase()
        .replace(/[^a-z0-9_\s-]/g, '').replace(/[-\s]+/g, '-').replace(/^[-_]+|[-_]+$/g, '').slice(0, 150);
      hint.textContent = slug ? 'Slug: ' + slug + ' (gerado automaticamente).' : initial;
    };
    source.addEventListener('input', preview);
    preview();
  }

  // Gestão de tarefas: os campos de configuração acompanham o provedor escolhido.
  var provider = form.querySelector('[name=task_provider]');
  var configs = {
    github_projects: ['URL do projeto no GitHub', 'https://github.com/users/voce/projects/1', 'Número do projeto', '1'],
    github_issues: ['URL do repositório', 'https://github.com/org/repositorio', 'Repositório (proprietário/nome)', 'org/repositorio'],
    trello: ['URL do quadro', 'https://trello.com/b/…', 'ID do quadro', ''],
    ocara: ['URL do projeto no Ocara', 'https://…', 'ID do projeto', '']
  };
  if (provider) {
    var configure = function () {
      var config = configs[provider.value];
      ['task_url', 'task_ref'].forEach(function (name, n) {
        var input = form.querySelector('[name=' + name + ']'), box = input.parentElement;
        box.hidden = !config;
        if (!config) return;
        box.querySelector('label').textContent = config[n * 2];
        input.placeholder = config[n * 2 + 1];
      });
    };
    provider.addEventListener('change', configure);
    configure();
  }

  form.addEventListener('click', function (e) {
    var add = e.target.closest('[data-neo-items-add]'), remove = e.target.closest('[data-neo-items-remove]');
    if (add) {
      var box = add.closest('[data-neo-items]');
      var total = box.querySelector('[name$="-TOTAL_FORMS"]');
      var html = box.querySelector('template').innerHTML.replace(/__prefix__/g, total.value);
      box.querySelector('[data-neo-items-list]').insertAdjacentHTML('beforeend', html);
      total.value = Number(total.value) + 1;
      var empty = box.querySelector('[data-neo-items-empty]');
      if (empty) empty.hidden = true;
      box.querySelector('[data-neo-items-list] > :last-child input:not([type=hidden])').focus();
    }
    if (remove) { // linha ainda não salva: esconde e marca DELETE para não desalinhar os índices
      var item = remove.closest('.neo-item');
      item.querySelector('[name$="-DELETE"]').checked = true;
      item.hidden = true;
    }
  });
})();
