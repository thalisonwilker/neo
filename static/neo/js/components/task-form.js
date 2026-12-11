// Formulário de tarefa: projeto, tarefa pai, épico e marco só mostram itens do workspace escolhido.
(function () {
  var mapEl = document.getElementById('task-scope-map');
  var ws = document.getElementById('id_project');
  if (!mapEl || !ws) return;
  var map = JSON.parse(mapEl.textContent);
  var fields = { work_project: document.getElementById('id_work_project'), epic: document.getElementById('id_epic'),
                 milestone: document.getElementById('id_milestone'), parent: document.getElementById('id_parent') };
  function apply() {
    var cur = ws.value;
    Object.keys(fields).forEach(function (name) {
      var sel = fields[name]; if (!sel) return;
      var m = map[name] || {};
      Array.prototype.forEach.call(sel.options, function (o) {
        if (!o.value) { o.hidden = false; return; }
        var ok = String(m[o.value] === null || m[o.value] === undefined ? '' : m[o.value]) === String(cur);
        o.hidden = !ok; o.disabled = !ok;
        if (!ok && o.selected) sel.value = '';
      });
      // sem workspace (caixa de entrada) só a tarefa pai faz sentido
      sel.disabled = !cur && name !== 'parent';
    });
  }
  ws.addEventListener('change', apply); apply();
})();
