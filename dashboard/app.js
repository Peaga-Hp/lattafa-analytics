/* Lattafa Analytics · app shell: routing between tabs, theme, data loading and number formats. */
(function () {
  'use strict';

  var App = window.LattafaApp = { pages: {}, data: {} };
  var MONTHS = ['dez', 'jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov'];
  App.MONTHS = MONTHS;
  App.FICTION = 'Dez 2025 a nov 2026 · Lattafa fictícia, sem afiliação com a Lattafa Perfumes · dados simulados';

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
    var p = App.fmt.pct(attainment, 0);
    if (attainment >= 1) return '<span class="lt-badge lt-badge--good"><i class="ph-fill ph-check-circle"></i>Na meta · ' + p + '</span>';
    if (attainment >= 0.9) return '<span class="lt-badge lt-badge--warn"><i class="ph-fill ph-warning-circle"></i>Perto · ' + p + '</span>';
    return '<span class="lt-badge lt-badge--bad"><i class="ph-fill ph-x-circle"></i>Abaixo · ' + p + '</span>';
  };

  // ---------------------------------------------------------------- months of a period (the last month, quarter or year)
  App.window = function (period) {
    if (period === 'mes') return [11];
    if (period === 'trimestre') return [9, 10, 11];
    return [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
  };
  App.periodLabel = function (period) {
    return { mes: 'nov 2026', trimestre: 'set a nov 2026', ano: 'dez 2025 a nov 2026' }[period];
  };
  App.sum = function (arr, idx) { return idx.reduce(function (t, i) { return t + (arr[i] || 0); }, 0); };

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

  // ---------------------------------------------------------------- Home
  App.pages.home = function (view) {
    return App.load('vendas').then(function (d) {
      var all = App.window('ano');
      var k = d.kpi;
      var rn = App.sum(k.receita_nova.total.actual, all), rnT = App.sum(k.receita_nova.total.target, all);
      var ln = App.sum(k.lucro_novo.total.actual, all), lnT = App.sum(k.lucro_novo.total.target, all);
      var soon = function (icon, name, what) {
        return '<article class="lt-material card tab-card is-soon" aria-disabled="true">' +
          '<div class="tab-top"><span class="tab-icon"><i class="ph ' + icon + '"></i></span>' +
          '<span class="lt-badge lt-badge--rose"><i class="ph ph-hourglass-medium"></i>Em breve</span></div>' +
          '<h2 class="title-2">' + name + '</h2><p class="subhead sec">' + what + '</p></article>';
      };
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
          soon('ph-receipt', 'Administrativo', 'DRE do mês, lucro operacional e a previsão dos próximos três meses.') +
          soon('ph-handshake', 'Comercial', 'Funil B2B, contratos e a meta de cada SDR e closer.') +
          soon('ph-shopping-bag-open', 'E-commerce', 'Pedidos, produtos, recompra e os alertas da receita diária.') +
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
  }
  window.addEventListener('hashchange', route);
  window.addEventListener('DOMContentLoaded', route);
})();
