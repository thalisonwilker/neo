// Calendário: Dia/Semana/Mês, lista do período abaixo e modal de evento (HTMX).
document.addEventListener('DOMContentLoaded', function () {
  var app = document.getElementById('cal-app'); if (!app) return;
  var feed = app.dataset.feed, query = app.dataset.query;
  var dlg = document.getElementById('cal-modal');
  var KIND = { event: 'Evento', task: 'Tarefa', meeting: 'Reunião', workspace: 'Prazo', epic: 'Épico', milestone: 'Marco', finance: 'Financeiro' };
  var fmtTime = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' });
  var fmtDay = new Intl.DateTimeFormat('pt-BR', { weekday: 'short', day: '2-digit', month: 'short' });

  function openModal(url) { htmx.ajax('GET', url, { target: '#cal-modal-body', swap: 'innerHTML' }); }
  function newUrl(date) {
    var q = []; if (query) q.push(query); if (date) q.push('data=' + date);
    return app.dataset.new + (q.length ? '?' + q.join('&') : '');
  }

  var cal = new FullCalendar.Calendar(document.getElementById('calendar'), {
    locale: 'pt-br', allDayText: 'Dia todo', initialView: 'dayGridMonth', height: 'auto', headerToolbar: false, nowIndicator: true,
    dayMaxEvents: 3, moreLinkText: function (n) { return '+' + n + ' mais'; }, firstDay: 0, navLinks: false,
    events: feed,
    eventClassNames: function (a) {
      var p = a.event.extendedProps || {};
      return ['neo-ev', 'neo-ev-' + (p.kind || 'event')].concat(p.state ? ['is-' + p.state] : []);
    },
    eventClick: function (info) {
      var id = info.event.id;
      if (id.charAt(0) === 'e') { info.jsEvent.preventDefault(); openModal('/calendario/evento/' + id.slice(1) + '/' + (query ? '?' + query : '')); }
    },
    dateClick: function (i) { openModal(newUrl(i.dateStr.substring(0, 10))); },
    datesSet: function (i) {
      document.getElementById('cal-title').textContent = i.view.title;
      document.querySelectorAll('.neo-seg [data-view]').forEach(function (b) { b.classList.toggle('active', b.dataset.view === i.view.type); });
      renderList();
    },
    eventsSet: renderList
  });
  cal.render();

  function renderList() {
    var v = cal.view; if (!v) return;
    var list = document.getElementById('cal-list'), s = v.activeStart, e = v.activeEnd;
    var items = cal.getEvents().filter(function (ev) { return ev.start && ev.start < e && (ev.end || ev.start) >= s; })
      .sort(function (a, b) { return a.start - b.start; });
    document.getElementById('cal-range').textContent = items.length + (items.length === 1 ? ' item' : ' itens');
    list.innerHTML = '';
    if (!items.length) { list.innerHTML = '<div class="list-group-item neo-text-muted">Nenhum evento neste período.</div>'; return; }
    items.forEach(function (ev) {
      var p = ev.extendedProps || {}, row = document.createElement('div'); row.className = 'list-group-item neo-ev-row';
      var when = fmtDay.format(ev.start) + (ev.allDay ? '' : ' · ' + fmtTime.format(ev.start));
      var a = document.createElement('a'); a.className = 'neo-ev-row-title'; a.textContent = ev.title; a.href = ev.url || '#';
      if (ev.id.charAt(0) === 'e') a.addEventListener('click', function (x) { x.preventDefault(); openModal('/calendario/evento/' + ev.id.slice(1) + '/' + (query ? '?' + query : '')); });
      var dot = document.createElement('span'); dot.className = 'neo-ev-dot neo-ev-' + (p.kind || 'event');
      var meta = document.createElement('span'); meta.className = 'neo-text-muted'; meta.textContent = when + ' · ' + (KIND[p.kind] || 'Evento');
      var main = document.createElement('span'); main.className = 'neo-minw0 flex-fill'; main.append(a, document.createElement('br'), meta);
      row.append(dot, main);
      if (ev.id.charAt(0) === 'e') {
        var edit = document.createElement('button'); edit.type = 'button'; edit.className = 'btn btn-sm'; edit.innerHTML = '<i class="ti ti-edit"></i> Editar';
        edit.addEventListener('click', function () { openModal('/calendario/evento/' + ev.id.slice(1) + '/' + (query ? '?' + query : '')); });
        row.append(edit);
      }
      list.append(row);
    });
  }

  document.querySelectorAll('.neo-seg [data-view]').forEach(function (b) { b.addEventListener('click', function () { cal.changeView(b.dataset.view); }); });
  document.getElementById('cal-prev').addEventListener('click', function () { cal.prev(); });
  document.getElementById('cal-next').addEventListener('click', function () { cal.next(); });
  document.getElementById('cal-today').addEventListener('click', function () { cal.today(); });
  document.getElementById('cal-new').addEventListener('click', function () { openModal(newUrl('')); });
  document.body.addEventListener('neo:calendar-changed', function () { dlg.close(); cal.refetchEvents(); });
});
