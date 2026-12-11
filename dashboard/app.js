/* Lattafa Analytics · app shell: routing between tabs, theme, data loading and number formats. */
(function () {
  'use strict';

  var App = window.LattafaApp = { pages: {}, data: {} };
  var MONTHS = ['dez', 'jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov'];
  App.MONTHS = MONTHS;
  App.FICTION = 'Projeto fictício de portfólio · apenas inspirado na Lattafa, sem afiliação com a Lattafa Perfumes · dez 2025 a nov 2026, dados simulados';

  // ---------------------------------------------------------------- formats (pt-BR)
  var nf = function (d) { return new Intl.NumberFormat('pt-BR', { minimumFractionDigits: d, maximumFractionDigits: d }); };
  App.fmt = {
    brl: function (v) {
      if (v === null || v === undefined || isNaN(v)) return '–';
      var a = Math.abs(v), s = v < 0 ? '−' : '';
      if (a >= 1e6) return s + 'R$ ' + nf(a >= 1e7 ? 1 : 2).format(a / 1e6) + ' mi';
      if (a >= 1e4) return s + 'R$ ' + nf(1).format(a / 1e3) + ' mil';
      return s + 'R$ ' + nf(0).format(a);
    },
    int: function (v) { return nf(0).format(v); },
    pct: function (v, d) { return nf(d === undefined ? 1 : d).format(v * 100) + '%'; },
    ratio: function (v) { return nf(2).format(v); }
  };

  // ---------------------------------------------------------------- target status (verde ≥ 100%, amarelo 90–100%, vermelho < 90%)
  App.status = function (attainment) {
    if (attainment === null || attainment === undefined || !isFinite(attainment)) return '';
    // below the target the percent rounds down, so 99.5% never reads as 100% next to a yellow badge
    var p = App.fmt.pct(attainment < 1 ? Math.floor(attainment * 100) / 100 : attainment, 0);
    if (attainment >= 1) return '<span class="lt-badge lt-badge--good"><i class="ph-fill ph-check-circle"></i>Na meta · ' + p + '</span>';
    if (attainment >= 0.9) return '<span class="lt-badge lt-badge--warn"><i class="ph-fill ph-warning-circle"></i>Perto · ' + p + '</span>';
    return '<span class="lt-badge lt-badge--bad"><i class="ph-fill ph-x-circle"></i>Abaixo · ' + p + '</span>';
  };

  // ---------------------------------------------------------------- days of a period
  // Every series has one value per day from 1 Dec 2025 (index 0) to 30 Nov 2026 (index 364).
  App.START = '2025-12-01';
  App.END = '2026-11-30';
  var DAY = 86400000;
  function utc(iso) { var p = iso.split('-'); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
  App.dayIndex = function (iso) { return Math.round((utc(iso) - utc(App.START)) / DAY); };
  App.dayDate = function (i) { return new Date(utc(App.START) + i * DAY); };
  App.dayIso = function (i) { return App.dayDate(i).toISOString().slice(0, 10); };
  App.monthIndex = function (i) { var d = App.dayDate(i); return (d.getUTCFullYear() - 2025) * 12 + d.getUTCMonth() - 11; };
  // [first, last] day of a preset (the last month, quarter or year) or of a custom range
  App.span = function (period, from, to) {
    if (period === 'mes') return [App.dayIndex('2026-11-01'), 364];
    if (period === 'trimestre') return [App.dayIndex('2026-09-01'), 364];
    if (period === 'custom') {
      var a = Math.max(0, Math.min(364, App.dayIndex(from))), b = Math.max(0, Math.min(364, App.dayIndex(to)));
      return a <= b ? [a, b] : [b, a];
    }
    return [0, 364];
  };
  App.window = function (period, from, to) {
    var s = App.span(period, from, to), out = [];
    for (var i = s[0]; i <= s[1]; i++) out.push(i);
    return out;
  };
  App.dayLabel = function (i, year) {
    var d = App.dayDate(i);
    return d.getUTCDate() + ' ' + MONTHS[(d.getUTCMonth() + 1) % 12] + (year ? ' ' + d.getUTCFullYear() : '');
  };
  App.periodLabel = function (period, from, to) {
    var fixed = { mes: 'nov 2026', trimestre: 'set a nov 2026', ano: 'dez 2025 a nov 2026' }[period];
    if (fixed) return fixed;
    var s = App.span(period, from, to);
    return s[0] === s[1] ? App.dayLabel(s[0], true) : App.dayLabel(s[0], true) + ' a ' + App.dayLabel(s[1], true);
  };
  // Rótulo curto da pílula de datas: "3 a 20 out 2026", "28 nov a 4 dez 2025", "30 nov 2025 a 2 jan 2026".
  App.rangeLabel = function (from, to) {
    var a = App.dayDate(App.dayIndex(from)), b = App.dayDate(App.dayIndex(to));
    var m = function (d) { return MONTHS[(d.getUTCMonth() + 1) % 12]; };
    if (+a === +b) return a.getUTCDate() + ' ' + m(a) + ' ' + a.getUTCFullYear();
    if (a.getUTCFullYear() !== b.getUTCFullYear()) return a.getUTCDate() + ' ' + m(a) + ' ' + a.getUTCFullYear() + ' a ' + b.getUTCDate() + ' ' + m(b) + ' ' + b.getUTCFullYear();
    return a.getUTCDate() + (a.getUTCMonth() === b.getUTCMonth() ? '' : ' ' + m(a)) + ' a ' + b.getUTCDate() + ' ' + m(b) + ' ' + b.getUTCFullYear();
  };
  App.sum = function (arr, idx) { var t = 0; for (var k = 0; k < idx.length; k++) t += arr[idx[k]] || 0; return t; };

  // ---------------------------------------------------------------- data
  App.load = function (name) {
    if (App.data[name]) return Promise.resolve(App.data[name]);
    return fetch('data/' + name + '.json').then(function (r) { return r.json(); }).then(function (d) { App.data[name] = d; return d; });
  };

  // ---------------------------------------------------------------- theme
  App.css = function (name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); };
  var themeBtn = document.getElementById('theme');
  function setTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    themeBtn.innerHTML = t === 'dark' ? '<i class="ph ph-sun"></i>' : '<i class="ph ph-moon"></i>';
    themeBtn.title = t === 'dark' ? 'Tema claro' : 'Tema Espresso';
    try { localStorage.setItem('lt-theme', t); } catch (e) { /* private mode */ }
    window.dispatchEvent(new Event('lt-theme'));
  }
  themeBtn.addEventListener('click', function () {
    setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  });
  var saved = null;
  try { saved = localStorage.getItem('lt-theme'); } catch (e) { /* private mode */ }
  setTheme(saved || 'light');

  // ---------------------------------------------------------------- segmented controls (thumb that slides)
  App.seg = function (root, onChange) {
    root.querySelectorAll('.lt-seg').forEach(function (seg) {
      var thumb = seg.querySelector('.lt-seg__thumb');
      function place() {
        var on = seg.querySelector('[aria-pressed="true"]');
        if (on) { thumb.style.left = on.offsetLeft + 'px'; thumb.style.width = on.offsetWidth + 'px'; }
      }
      seg.querySelectorAll('button').forEach(function (b) {
        b.addEventListener('click', function () {
          seg.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
          place();
          if (onChange) onChange(seg.getAttribute('data-seg'), b.getAttribute('data-value'));
        });
      });
      place();
      if (document.fonts) document.fonts.ready.then(place);
    });
  };

  // ---------------------------------------------------------------- Intervalo de datas (DateRange do design system)
  // Pílula de vidro que abre um calendário de material espesso. Primeiro toque marca o início, o segundo o fim;
  // "Aplicar" chama onApply(fromIso, toIso). Só os dias dos dados (App.START..App.END) são escolhíveis.
  var MONTH_FULL = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
  App.dateRange = function (label, on) {
    return '<div class="lt-date-range' + (on ? ' is-on' : '') + '">' +
      '<button type="button" class="lt-date-range__btn lt-glass" aria-haspopup="dialog" aria-expanded="false">' +
      '<i class="ph ph-calendar-blank"></i><span>' + label + '</span><i class="ph ph-caret-down"></i></button></div>';
  };
  App.bindDateRange = function (root, from, to, onApply) {
    var host = root.querySelector('.lt-date-range');
    if (!host) return;
    var btn = host.querySelector('.lt-date-range__btn'), pop = null;
    var a = App.dayIndex(from), b = App.dayIndex(to), hover = null;
    var last = App.dayIndex(App.END);
    var view = monthOf(a);
    function monthOf(i) { var d = App.dayDate(i); return { y: d.getUTCFullYear(), m: d.getUTCMonth() }; }
    function idxOf(y, m, day) { return App.dayIndex(new Date(Date.UTC(y, m, day)).toISOString().slice(0, 10)); }
    function draw() {
      var lo = a, hi = b !== null ? b : (hover !== null ? hover : a);
      if (hi < lo) { var t = lo; lo = hi; hi = t; }
      var first = new Date(Date.UTC(view.y, view.m, 1)).getUTCDay(), n = new Date(Date.UTC(view.y, view.m + 1, 0)).getUTCDate();
      var html = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'].map(function (w) { return '<span class="lt-cal__wd" aria-hidden="true">' + w + '</span>'; }).join('');
      for (var k = 0; k < first; k++) html += '<span></span>';
      for (var day = 1; day <= n; day++) {
        var i = idxOf(view.y, view.m, day), col = (first + day - 1) % 7, cls = 'lt-cal__day', inR = i >= lo && i <= hi && lo !== hi;
        if (inR) cls += ' is-in';
        if (i === lo) cls += ' is-start';
        if (i === hi) cls += ' is-end';
        if (inR && (col === 0 || day === 1)) cls += ' is-row-start';
        if (inR && (col === 6 || day === n)) cls += ' is-row-end';
        html += '<button type="button" class="' + cls + '" data-i="' + i + '"' + (i < 0 || i > last ? ' disabled' : '') +
          ' aria-pressed="' + (i >= lo && i <= hi) + '" aria-label="' + day + ' de ' + MONTH_FULL[view.m] + '"><span>' + day + '</span></button>';
      }
      var days = hi - lo + 1;
      pop.querySelector('.lt-cal__title').textContent = MONTH_FULL[view.m] + ' ' + view.y;
      pop.querySelector('.lt-cal__grid').innerHTML = html;
      pop.querySelector('[data-nav="-1"]').disabled = idxOf(view.y, view.m, 1) <= 0;
      pop.querySelector('[data-nav="1"]').disabled = idxOf(view.y, view.m + 1, 1) > last;
      pop.querySelector('.lt-cal__sum').textContent = b === null ? 'Toque no último dia' : days + (days === 1 ? ' dia' : ' dias');
    }
    function close() {
      if (!pop) return;
      pop.remove(); pop = null; host.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false');
      document.removeEventListener('mousedown', outside, true); document.removeEventListener('keydown', esc);
    }
    function outside(e) { if (!host.contains(e.target)) close(); }
    function esc(e) { if (e.key === 'Escape') { close(); btn.focus(); } }
    function open() {
      a = App.dayIndex(from); b = App.dayIndex(to); hover = null; view = monthOf(b);
      pop = document.createElement('div');
      pop.className = 'lt-cal lt-material--thick';
      pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', 'Escolher período');
      pop.innerHTML = '<div class="lt-cal__head"><span class="lt-cal__title"></span><div class="lt-cal__nav">' +
        '<button type="button" data-nav="-1" aria-label="Mês anterior"><i class="ph ph-caret-left"></i></button>' +
        '<button type="button" data-nav="1" aria-label="Próximo mês"><i class="ph ph-caret-right"></i></button></div></div>' +
        '<div class="lt-cal__grid"></div><div class="lt-cal__foot"><span class="lt-cal__sum"></span>' +
        '<button type="button" class="lt-btn lt-btn--primary lt-btn--small" data-apply>Aplicar</button></div>';
      host.appendChild(pop); host.classList.add('is-open'); btn.setAttribute('aria-expanded', 'true');
      pop.addEventListener('click', function (e) {
        var nav = e.target.closest('[data-nav]'), d = e.target.closest('.lt-cal__day'), ap = e.target.closest('[data-apply]');
        if (nav) { var m = view.m + Number(nav.getAttribute('data-nav')); view = { y: view.y + Math.floor(m / 12), m: (m + 12) % 12 }; draw(); }
        else if (d && !d.disabled) {
          var i = Number(d.getAttribute('data-i'));
          if (b === null && i >= a) b = i; else { a = i; b = null; }
          hover = null; draw();
        } else if (ap) {
          var hi = b === null ? a : b; close(); onApply(App.dayIso(a), App.dayIso(hi));
        }
      });
      pop.addEventListener('mouseover', function (e) {
        var d = e.target.closest('.lt-cal__day');
        if (b === null && d && !d.disabled) { var i = Number(d.getAttribute('data-i')); if (i !== hover && i >= a) { hover = i; draw(); } }
      });
      document.addEventListener('mousedown', outside, true); document.addEventListener('keydown', esc);
      draw();
    }
    btn.addEventListener('click', function () { if (pop) close(); else open(); });
  };

  // ---------------------------------------------------------------- Home
  App.pages.home = function (view) {
    return App.load('vendas').then(function (d) {
      var all = App.window('ano');
      var k = d.kpi;
      var rn = App.sum(k.receita_nova.total.actual, all), rnT = App.sum(k.receita_nova.total.target, all);
      var ln = App.sum(k.lucro_novo.total.actual, all), lnT = App.sum(k.lucro_novo.total.target, all);
      // Product of the year: most units sold, shown with its photo.
      function leader(d, idx) {
        var best = d.products.slice().sort(function (a, b) { return App.sum(b.units, idx) - App.sum(a.units, idx); })[0];
        var img = best.photo ? '<img src="img/products/' + best.sku + '@2x.webp" alt="Frasco do ' + best.name + '">' : '';
        return '<article class="lt-material lt-photo-card">' + img +
          '<span class="lt-badge lt-badge--rose"><i class="ph-fill ph-crown-simple"></i>Produto líder do ano</span>' +
          '<div class="lt-glass lt-glass--clear lt-photo-card__strip"><div><p class="title-2">' + best.name + '</p>' +
          '<p class="footnote lt-photo-card__sub">' + App.fmt.int(App.sum(best.units, idx)) + ' unidades vendidas</p></div>' +
          '<p class="lt-num num-l">' + App.fmt.brl(App.sum(best.revenue, idx)) + '</p></div></article>';
      }
      view.innerHTML =
        '<header class="head"><div>' +
          '<p class="footnote eyebrow">' + App.FICTION + '</p>' +
          '<h1 class="large-title">Bem-vindo à central Lattafa!</h1>' +
          '<p class="body concl">O ano fechou com <b>' + App.fmt.brl(rn) + '</b> em vendas novas e <b>' + App.fmt.brl(ln) +
          '</b> de lucro sobre elas. Escolha uma aba para ver os detalhes.</p>' +
        '</div></header>' +
        '<section class="grid">' +
          '<a class="lt-material card tab-card tab-card--main" href="#vendas">' +
            '<div class="tab-top"><span class="tab-icon"><i class="ph ph-chart-line-up"></i></span>' +
            '<span class="tab-go subhead">Abrir <i class="ph ph-arrow-right"></i></span></div>' +
            '<div><h2 class="title-2">Vendas</h2><p class="subhead sec">E-commerce e comercial juntos: receita, lucro, canais e destaques.</p></div>' +
            '<div class="tab-kpis">' +
              '<div class="tab-kpi"><span class="footnote sec">Receita Nova no ano</span><span class="lt-num num-l">' + App.fmt.brl(rn) + '</span>' + App.status(rn / rnT) + '</div>' +
              '<div class="tab-kpi"><span class="footnote sec">Lucro Novo no ano</span><span class="lt-num num-l">' + App.fmt.brl(ln) + '</span>' + App.status(ln / lnT) + '</div>' +
            '</div></a>' +
          leader(d, all) +
          '<a class="lt-material card tab-card" href="#administrativo"><div class="tab-top"><span class="tab-icon"><i class="ph ph-receipt"></i></span>' +
            '<span class="tab-go subhead">Abrir <i class="ph ph-arrow-right"></i></span></div>' +
            '<h2 class="title-2">Administrativo</h2><p class="subhead sec">Da receita ao Lucro real, os gastos abertos em partes, o ROI de cada origem e a liquidez.</p></a>' +
          '<a class="lt-material card tab-card" href="#comercial"><div class="tab-top"><span class="tab-icon"><i class="ph ph-handshake"></i></span>' +
            '<span class="tab-go subhead">Abrir <i class="ph ph-arrow-right"></i></span></div>' +
            '<h2 class="title-2">Comercial</h2><p class="subhead sec">Funil B2B do clique ao fechamento, reuniões agendadas e a conversão de cada closer.</p></a>' +
          '<a class="lt-material card tab-card" href="#ecommerce"><div class="tab-top"><span class="tab-icon"><i class="ph ph-shopping-bag-open"></i></span>' +
            '<span class="tab-go subhead">Abrir <i class="ph ph-arrow-right"></i></span></div>' +
            '<h2 class="title-2">E-commerce</h2><p class="subhead sec">Estoque e reposição, ROAS e ROI por canal, o funil da mídia paga e o cancelamento.</p></a>' +
        '</section>' +
        '<p class="footnote foot">Retratos dos vendedores gerados por IA. Fotos dos produtos: site oficial da marca, uso ilustrativo.</p>';
    });
  };

  // ---------------------------------------------------------------- router
  var view = document.getElementById('view');
  function route() {
    var tab = (location.hash || '#home').slice(1);
    if (!App.pages[tab]) tab = 'home';
    document.querySelectorAll('.lt-rail__item[data-tab]').forEach(function (a) {
      if (a.getAttribute('data-tab') === tab) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    if (App.dispose) { App.dispose(); App.dispose = null; }
    view.innerHTML = '';
    App.pages[tab](view);
    window.scrollTo(0, 0);
    showFiction();
  }
  // Fiction notice: shows up on every tab change for a few seconds, then leaves.
  var fictionTimer = 0;
  function showFiction() {
    var note = document.querySelector('.fiction-note');
    if (!note) return;
    clearTimeout(fictionTimer);
    note.classList.remove('is-in'); void note.offsetWidth; note.classList.add('is-in');
    fictionTimer = setTimeout(function () { note.classList.remove('is-in'); }, 5000);
  }
  window.addEventListener('hashchange', route);
  window.addEventListener('DOMContentLoaded', route);
})();
