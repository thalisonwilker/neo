// Tarefas: filtros com envio automático, linhas/cards clicáveis e Kanban com arrastar-e-soltar.
(function () {
  document.querySelectorAll('form[data-autosubmit]').forEach(function (f) {
    f.addEventListener('change', function () { f.requestSubmit(); });
    var q = f.querySelector('input[type=search]'), t;
    if (q) q.addEventListener('input', function () { clearTimeout(t); t = setTimeout(function () { f.requestSubmit(); }, 450); });
  });

  // Clicar na linha ou no card abre a tarefa (links, botões e campos mantêm o próprio comportamento).
  document.addEventListener('click', function (e) {
    var el = e.target.closest && e.target.closest('[data-href]');
    if (!el || e.target.closest('a, button, select, input, label')) return;
    if (window.getSelection && String(window.getSelection())) return;
    location.href = el.dataset.href;
  });

  var board = document.getElementById('task-board'); if (!board) return;
  var csrf = board.dataset.csrf, dragging = null;

  function refreshCounts() {
    board.querySelectorAll('.neo-board-col').forEach(function (col) {
      var n = col.querySelectorAll('.neo-board-card').length;
      var count = col.querySelector('[data-count]'); count.textContent = n + Number(count.dataset.hidden || 0);
      var empty = col.querySelector('.neo-board-empty'); if (empty) empty.hidden = n > 0;
    });
  }
  function body(key) { return board.querySelector('.neo-board-body[data-column="' + key + '"]'); }
  function syncSelect(card, key) {
    var s = card.querySelector('select'); if (!s) return;
    var late = s.querySelector('option[value=""]'); if (late) late.remove();
    if (key === 'late') { var o = new Option('Em atraso', '', true, true); o.disabled = true; s.add(o); } else { s.value = key; }
  }

  function move(card, status, origin) {
    var from = card.parentNode;
    var data = new URLSearchParams({ status: status });
    card.classList.add('is-saving');
    return fetch(card.dataset.url, { method: 'POST', body: data, credentials: 'same-origin',
      headers: { 'X-CSRFToken': csrf, 'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest' } })
      .then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
      .then(function (res) {
        card.classList.remove('is-saving');
        if (!res.ok) { window.neoToast && neoToast(res.message || 'Não foi possível mover a tarefa.'); syncSelect(card, origin); return; }
        // recarrega para perguntar sobre as subtarefas ou mostrar o tempo recém-calculado no card
        if (res.reload || res.column === 'done') { location.reload(); return; }
        var target = body(res.column) || from;
        target.insertBefore(card, target.querySelector('.neo-board-empty'));
        syncSelect(card, res.column);
        refreshCounts();
        if (res.late && status !== 'done') window.neoToast && neoToast('A tarefa continua em atraso: ajuste o prazo para tirá-la dessa coluna.');
      })
      .catch(function () { card.classList.remove('is-saving'); syncSelect(card, origin); window.neoToast && neoToast('Falha ao mover a tarefa. Tente novamente.'); });
  }

  board.addEventListener('dragstart', function (e) {
    var c = e.target.closest('.neo-board-card'); if (!c) return;
    dragging = c; c.classList.add('is-dragging'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', c.dataset.id);
  });
  board.addEventListener('dragend', function () {
    if (dragging) dragging.classList.remove('is-dragging'); dragging = null;
    board.querySelectorAll('.drag-over').forEach(function (c) { c.classList.remove('drag-over'); });
  });
  board.addEventListener('dragover', function (e) {
    var b = e.target.closest('.neo-board-body'); if (!b || !dragging) return;
    if (b.dataset.drop) { e.preventDefault(); b.classList.add('drag-over'); }
  });
  board.addEventListener('dragleave', function (e) {
    var b = e.target.closest('.neo-board-body'); if (b && !b.contains(e.relatedTarget)) b.classList.remove('drag-over');
  });
  board.addEventListener('drop', function (e) {
    var b = e.target.closest('.neo-board-body'); if (!b || !dragging || !b.dataset.drop) return;
    e.preventDefault(); b.classList.remove('drag-over');
    var card = dragging, origin = card.parentNode.dataset.column;
    if (origin === b.dataset.column) return;
    move(card, b.dataset.drop, origin);
  });
  // alternativa para toque/teclado
  board.addEventListener('change', function (e) {
    var s = e.target.closest('.neo-board-move select'); if (!s || !s.value) return;
    var card = s.closest('.neo-board-card'); move(card, s.value, card.parentNode.dataset.column);
  });
})();
