/* Lattafa Analytics · E-commerce tab (step 3.4). Reads data/vendas.json (the B2C line of the Sales tab, reused through
   App.salesKit) and data/ecommerce.json (distribution centre stock, paid media funnel, ROI parts per channel).
   Every color comes from the design system tokens; the new pieces (thermometer, funnel) are lt-thermo and lt-funnel. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;
  var state = { period: 'ano', from: App.START, to: App.END, funnel: 'todos' };
  var K = null;

  // Stock status of a SKU at the end of the window. Cover = stock / daily online pace.
  var STATUS = {
    ruptura: { label: 'Ruptura antes da chegada', short: 'Ruptura', color: '--status-bad', badge: 'bad', icon: 'ph-x-circle', rank: 0 },
    baixo: { label: 'Estoque baixo (menos de 3 semanas)', short: 'Baixo', color: '--status-warn', badge: 'warn', icon: 'ph-warning-circle', rank: 1 },
    excesso: { label: 'Excesso (mais de 4 meses)', short: 'Excesso', color: '--data-2', badge: 'info', icon: 'ph-stack', rank: 2 },
    ok: { label: 'Saudável', short: 'Saudável', color: '--status-good', badge: 'good', icon: 'ph-check-circle', rank: 3 }
  };
  // Funnel steps and the conversion of each step from the one before, with a retail reference (order of magnitude).
  var STEPS = [['impressions', 'Impressões', 'ph-eye'], ['clicks', 'Cliques', 'ph-cursor-click'], ['add_to_cart', 'Carrinho', 'ph-shopping-cart'],
               ['begin_checkout', 'Checkout', 'ph-credit-card'], ['orders_paid', 'Venda', 'ph-seal-check']];
  var RATES = [null, ['CTR', 0.015], ['Clique para carrinho', 0.08], ['Carrinho para checkout', 0.45], ['Checkout para venda', 0.5]];
  var FUNNEL_CH = [['todos', 'Todos'], ['google_search', 'Search'], ['google_shopping', 'Shopping'], ['meta_ads', 'Meta'], ['tiktok_ads', 'TikTok']];
  var ROAS_REF = 4;

  function tok(n) { return App.css(n); }
  function sum(a, idx) { return App.sum(a, idx); }

  // ---------------------------------------------------------------- stock at the end of the window
  function stockRows(e, idx) {
    var end = idx[idx.length - 1], first = idx[0];
    return e.products.map(function (p) {
      // daily pace: the middle two of the last four weeks, so one promotion week does not set off the alerts
      var weeks = [0, 1, 2, 3].map(function (k) { var t = 0; for (var i = end - 7 * k - 6; i <= end - 7 * k; i++) t += i >= 0 ? p.sold[i] : 0; return t; })
        .sort(function (a, b) { return a - b; });
      var rate = (weeks[1] + weeks[2]) / 14, stock = p.stock[end], nxt = p.next[end];
      var to = nxt === null || nxt === undefined ? null : Math.max(0, nxt - end);
      var cover = rate > 0 ? stock / rate : Infinity;
      var st = stock <= 0 || (to !== null && cover < to) || (to === null && cover < 14) ? 'ruptura'
        : cover < 21 ? 'baixo' : cover > 120 ? 'excesso' : 'ok';
      var start = first === 0 ? p.open : p.stock[first - 1];
      return { p: p, stock: stock, rate: rate, cover: cover, to: to, onOrder: p.on_order[end], st: st,
               sold: sum(p.sold, idx), received: sum(p.received, idx), start: start };
    }).filter(function (r) { return r.stock > 0 || r.sold > 0 || r.onOrder > 0; });
  }
  function days(n) { return n === Infinity ? 'sem venda recente' : F.int(Math.round(n)) + (Math.round(n) === 1 ? ' dia' : ' dias'); }
  function badge(kind, icon, text) { return '<span class="lt-badge lt-badge--' + kind + '"><i class="ph-fill ' + icon + '"></i>' + text + '</span>'; }

  // ---------------------------------------------------------------- big numbers added to the Sales ones
  function extraTiles(d, e, idx, rows) {
    var spend = 0, rev = 0;
    d.media.forEach(function (m) {
      if (m.line !== 'b2c') return;
      var s = sum(m.spend, idx);
      if (s > 0 && m.channel !== 'affiliates' && m.channel !== 'influencers') { spend += s; rev += sum(m.revenue_new, idx) + sum(m.revenue_repeat, idx); }
    });
    var roas = spend ? rev / spend : 0;
    var units = rows.reduce(function (t, r) { return t + r.stock; }, 0);
    var count = { ruptura: 0, baixo: 0, excesso: 0, ok: 0 };
    rows.forEach(function (r) { count[r.st]++; });
    var healthy = rows.length ? count.ok / rows.length : 0;
    var coming = rows.filter(function (r) { return r.to !== null; });
    var next = coming.length ? Math.min.apply(null, coming.map(function (r) { return r.to; })) : null;
    var stockBadge = count.ruptura ? badge('bad', 'ph-x-circle', count.ruptura + ' em ruptura · ' + count.baixo + ' baixos')
      : count.baixo ? badge('warn', 'ph-warning-circle', count.baixo + ' produtos baixos') : badge('good', 'ph-check-circle', 'Todos com cobertura');
    var nextBadge = count.ruptura ? badge('bad', 'ph-x-circle', count.ruptura + (count.ruptura === 1 ? ' produto zera' : ' produtos zeram') + ' antes da reposição')
      : badge('good', 'ph-check-circle', 'Nenhum zera antes');
    return [
      K.tile('ROAS da mídia paga', F.ratio(roas) + '×', roas / ROAS_REF, F.ratio(ROAS_REF) + '×', 'receita por R$ 1 em anúncios'),
      '<article class="lt-material lt-kpi"><span class="footnote sec">Estoque no CD</span><span class="lt-num num-l">' + F.int(units) + ' un</span>' + stockBadge +
        '<span class="caption-1 lt-kpi__goal">' + F.pct(healthy, 0) + ' dos produtos saudáveis · ' + count.excesso + ' com excesso</span></article>',
      '<article class="lt-material lt-kpi"><span class="footnote sec">Próxima chegada</span><span class="lt-num num-l">' +
        (next === null ? 'nenhuma' : next === 0 ? 'hoje' : 'em ' + days(next)) + '</span>' + nextBadge +
        '<span class="caption-1 lt-kpi__goal">' + F.int(coming.reduce(function (t, r) { return t + r.onOrder; }, 0)) + ' un a caminho em ' + coming.length + ' produtos</span></article>'
    ];
  }

  // ---------------------------------------------------------------- product lists (stock, restock)
  // HTML rows in a native scroll box, so the wheel and the trackpad glide. Hovering a row shows the glass card with the
  // photo (lt-peek, as in the Sales tab); a click opens the product sheet, whose photo flies from the row's thumbnail.
  var CAP = 90;
  var CATEGORY = { edp: 'Eau de parfum', body: 'Body mist e spray', decant: 'Decant', kit: 'Kit', premium: 'Linha premium' };
  var sheetChart = null;
  function sortStock(rows) { return rows.slice().sort(function (a, b) { return STATUS[a.st].rank - STATUS[b.st].rank || b.stock - a.stock; }); }
  function sortRestock(rows) {
    var slack = function (r) { return r.to === null ? 999 : Math.min(r.cover, 999) - r.to; };
    return rows.slice().sort(function (a, b) { return STATUS[a.st].rank - STATUS[b.st].rank || slack(a) - slack(b); });
  }
  function thumb(r) {
    return r.p.photo ? '<img class="lt-prodrow__ph" src="img/products/thumb/' + r.p.sku + '.webp" alt="" loading="lazy" decoding="async">'
      : '<span class="lt-prodrow__ph lt-prodrow__ph--none"><i class="ph ph-drop"></i></span>';
  }
  function prodList(kind, rows) {
    var list = kind === 'stock' ? sortStock(rows) : sortRestock(rows);
    var max = Math.max.apply(null, list.map(function (r) { return r.stock; }).concat([1]));
    var ruler = kind !== 'restock' ? '' : '<div class="lt-prodlist__ruler caption-2 sec" aria-hidden="true"><span></span><span></span><span class="lt-prodlist__scale">' +
      [0, 15, 30, 45, 60, 75, 90].map(function (t) { return '<span style="left:' + (t / CAP * 100).toFixed(2) + '%">' + (t === CAP ? '90+ d' : t + ' d') + '</span>'; }).join('') +
      '</span><span></span></div>';
    return '<div class="lt-prodlist">' + ruler + '<div class="lt-prodlist__rows lt-scroll">' + list.map(function (r, k) {
      var c = 'var(' + STATUS[r.st].color + ')', lane, val;
      if (kind === 'stock') {
        lane = '<span class="lt-prodrow__bar" style="--c:' + c + ';--w:' + Math.max(1.5, r.stock / max * 100).toFixed(2) + '%"></span>';
        val = F.int(r.stock) + ' un';
      } else {
        var cov = r.cover === Infinity ? CAP : Math.min(CAP, r.cover);
        lane = '<span class="lt-prodrow__bar" style="--c:' + c + ';--w:' + Math.max(1.5, cov / CAP * 100).toFixed(2) + '%"></span>' +
          (r.to === null ? '' : '<span class="lt-prodrow__tick" style="--x:' + (Math.min(CAP, r.to) / CAP * 100).toFixed(2) + '%"><span class="caption-2">' +
            (r.to === 0 ? 'chega hoje' : 'chega em ' + r.to + ' d') + '</span></span>');
        val = r.cover === Infinity ? 'sem venda' : F.int(Math.round(r.cover)) + ' d';
      }
      return '<button type="button" class="lt-prodrow" data-sku="' + r.p.sku + '" style="--i:' + Math.min(k, 14) + '">' + thumb(r) +
        '<span class="subhead lt-prodrow__name">' + r.p.name + '</span><span class="lt-prodrow__lane">' + lane + '</span>' +
        '<span class="lt-num lt-prodrow__val">' + val + '</span></button>';
    }).join('') + '</div></div>';
  }
  function peekHtml(r) {
    var s = STATUS[r.st];
    return (r.p.photo ? '<img src="img/products/' + r.p.sku + '@2x.webp" alt="">' : '<span class="lt-peek__ph"><i class="ph ph-drop"></i></span>') +
      '<div class="lt-peek__body"><span class="headline">' + r.p.name + '</span><span class="caption-1 sec">' + (CATEGORY[r.p.category] || 'Produto') + '</span>' +
      '<span class="lt-num">' + F.int(r.stock) + ' un no CD</span><span class="caption-1 sec">Dura ' + days(r.cover) + ' · ' +
      (r.to === null ? 'nada a caminho' : 'chega ' + (r.to === 0 ? 'hoje' : 'em ' + days(r.to))) + '</span>' +
      badge(s.badge, s.icon, s.short) + '</div>';
  }
  function closeSheet(now) {
    document.querySelectorAll('.lt-prodsheet').forEach(function (sh) {
      var done = function () { if (sheetChart && sheetChart.__sheet === sh) { sheetChart.dispose(); sheetChart = null; } sh.remove(); };
      if (now || !sh.animate) return done();
      sh.classList.add('is-out');
      sh.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.98) translateY(6px)' }], { duration: 200, easing: 'ease-in', fill: 'forwards' }).onfinish = done;
    });
  }
  function openSheet(stage, btn, r, idx) {
    closeSheet(true);
    var s = STATUS[r.st];
    var facts = [['Estoque no CD', F.int(r.stock) + ' un'], ['Ritmo de venda', F.ratio(r.rate) + ' un/dia'], ['Cobertura', days(r.cover)],
      ['Próxima chegada', r.to === null ? 'nenhuma' : r.to === 0 ? 'hoje' : 'em ' + days(r.to)], ['A caminho', F.int(r.onOrder) + ' un'],
      ['Vendidas no período', F.int(r.sold) + ' un']];
    var sh = document.createElement('div');
    sh.className = 'lt-prodsheet';
    sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-label', r.p.name);
    sh.innerHTML = (r.p.photo ? '<img class="lt-prodsheet__ph" src="img/products/' + r.p.sku + '@2x.webp" alt="Frasco do ' + r.p.name + '">'
        : '<span class="lt-prodsheet__ph lt-peek__ph"><i class="ph ph-drop"></i></span>') +
      '<div class="lt-prodsheet__body"><div class="lt-prodsheet__head"><div><p class="title-2">' + r.p.name + '</p><p class="caption-1 sec">' + (CATEGORY[r.p.category] || 'Produto') +
      ' · ' + r.p.sku + '</p></div><button type="button" class="lt-date-range__btn lt-glass" data-close><i class="ph ph-x"></i><span>Fechar</span></button></div>' +
      badge(s.badge, s.icon, s.label) +
      '<dl class="lt-prodsheet__facts">' + facts.map(function (f) { return '<div><dt class="caption-1 sec">' + f[0] + '</dt><dd class="lt-num num-m">' + f[1] + '</dd></div>'; }).join('') + '</dl>' +
      '<div class="lt-prodsheet__chart"><span class="caption-1 sec">Estoque no CD no período · os pontos são as chegadas</span><div class="echart"></div></div></div>';
    stage.appendChild(sh);
    sh.querySelector('[data-close]').addEventListener('click', function () { closeSheet(); });
    var ph = sh.querySelector('.lt-prodsheet__ph'), from = btn.querySelector('.lt-prodrow__ph');
    if (ph.animate && from && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      var a = from.getBoundingClientRect(), b = ph.getBoundingClientRect();
      ph.animate([{ transform: 'translate(' + (a.left - b.left) + 'px,' + (a.top - b.top) + 'px) scale(' + (a.width / b.width) + ')', borderRadius: '40%' }, { transform: 'none' }],
        { duration: 560, easing: 'cubic-bezier(0.32, 0.72, 0, 1)' });
      sh.animate([{ backgroundColor: 'transparent', boxShadow: 'none' }, {}], { duration: 360, easing: 'ease-out' });
      sh.querySelector('.lt-prodsheet__body').animate([{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay: 80, easing: 'cubic-bezier(0.32, 0.72, 0, 1)', fill: 'backwards' });
    }
    var el = sh.querySelector('.echart');
    if (!window.echarts) return;
    var o = K.base(idx.map(function (i) { return App.dayLabel(i); }));
    o.grid = { left: 8, right: 12, top: 12, bottom: 4, containLabel: true };
    o.yAxis.axisLabel.formatter = function (v) { return F.int(v); };
    o.tooltip.valueFormatter = function (v) { return F.int(v) + ' un'; };
    o.xAxis.axisLabel = { color: tok('--ink-secondary'), fontSize: 11, hideOverlap: true };
    var line = K.lineSeries('Estoque', idx.map(function (i) { return r.p.stock[i]; }), tok(STATUS[r.st].color), true);
    line.showSymbol = false;
    o.series = [line, { name: 'Chegada', type: 'scatter', symbolSize: 8, z: 3, color: tok('--ink'),
      itemStyle: { borderColor: tok('--surface-solid'), borderWidth: 2 },
      tooltip: { valueFormatter: null, formatter: function (p) { return App.dayLabel(idx[p.value[0]]) + '<br>Chegaram ' + F.int(r.p.received[idx[p.value[0]]]) + ' un'; } },
      data: idx.map(function (i, k) { return r.p.received[i] > 0 ? [k, r.p.stock[i]] : null; }).filter(Boolean) }];
    o.tooltip.trigger = 'axis';
    o.animationDuration = 700;
    setTimeout(function () {
      if (!el.isConnected) return;
      sheetChart = echarts.init(el, null, { renderer: 'svg' });
      sheetChart.__sheet = sh;
      sheetChart.setOption(o);
    }, 160);
  }
  function prodInteractions(root, rows, idx) {
    var by = {};
    rows.forEach(function (r) { by[r.p.sku] = r; });
    root.querySelectorAll('.lt-prodlist').forEach(function (list) {
      var stage = list.parentNode, box = list.querySelector('.lt-prodlist__rows'), raf = 0, cur = null;
      var peek = document.createElement('div');
      peek.className = 'lt-peek lt-material lt-material--thick'; peek.hidden = true;
      stage.appendChild(peek);
      function place() {
        if (!cur) return;
        var sr = stage.getBoundingClientRect(), br = cur.getBoundingClientRect(), h = peek.offsetHeight || 320;
        var top = Math.max(0, Math.min(stage.clientHeight - h, br.top - sr.top + br.height / 2 - h / 2));
        peek.style.transform = 'translate(' + Math.round(br.left - sr.left + 232) + 'px,' + Math.round(top) + 'px)';
      }
      function show(btn) {
        var r = by[btn.getAttribute('data-sku')];
        if (!r || stage.querySelector('.lt-prodsheet')) return;
        if (cur !== btn) {
          cur = btn;
          peek.innerHTML = peekHtml(r);
          peek.hidden = false;
          peek.classList.remove('is-in'); void peek.offsetWidth; peek.classList.add('is-in');
        }
        place();
      }
      function hide() { cur = null; peek.hidden = true; }
      box.addEventListener('pointerover', function (ev) { var b = ev.target.closest('.lt-prodrow'); if (b && ev.pointerType === 'mouse') show(b); });
      box.addEventListener('pointerleave', hide);
      box.addEventListener('scroll', function () { cancelAnimationFrame(raf); raf = requestAnimationFrame(place); }, { passive: true });
      box.addEventListener('click', function (ev) {
        var b = ev.target.closest('.lt-prodrow');
        if (b) { hide(); openSheet(stage, b, by[b.getAttribute('data-sku')], idx); }
      });
    });
  }

  // ---------------------------------------------------------------- sell-out thermometer (HTML, lt-thermo): lying down
  function thermo(rows) {
    var sold = 0, base = 0;
    rows.forEach(function (r) { sold += r.sold; base += r.start + r.received; });
    var p = base ? sold / base : 0;
    var count = { ruptura: 0, baixo: 0, excesso: 0, ok: 0 };
    rows.forEach(function (r) { count[r.st]++; });
    var ticks = [0, 25, 50, 75, 100].map(function (t) { return '<span style="left:' + t + '%">' + t + '%</span>'; }).join('');
    var legend = ['ruptura', 'baixo', 'ok', 'excesso'].map(function (k) {
      var s = STATUS[k];
      return '<div class="lt-thermo__row"><i style="background:var(' + s.color + ')"></i><span class="subhead">' + s.short + '</span><span class="lt-num num-m">' + count[k] + '</span></div>';
    }).join('');
    return '<div class="lt-thermo"><div class="lt-thermo__top"><span class="lt-num num-xl">' + F.pct(p, 0) + '</span>' +
      '<span class="caption-1 sec">' + F.int(sold) + ' un vendidas de ' + F.int(base) + ' disponíveis (estoque inicial + recebido)</span></div>' +
      '<div class="lt-thermo__gauge"><span class="lt-thermo__bulb"></span><span class="lt-thermo__tube"><span class="lt-thermo__fill" data-p="' + (100 * Math.min(1, p)).toFixed(1) + '"></span></span></div>' +
      '<div class="lt-thermo__scale caption-2" aria-hidden="true">' + ticks + '</div>' +
      '<div class="lt-thermo__legend"><span class="footnote sec">Produtos por situação no fim do período</span>' + legend + '</div></div>';
  }

  // ---------------------------------------------------------------- ROAS and ROI by channel (HTML bar rows)
  function channelRatios(d, e, idx) {
    var out = [];
    d.media.forEach(function (m) {
      if (m.line !== 'b2c') return;
      var s = sum(m.spend, idx), rev = sum(m.revenue_new, idx) + sum(m.revenue_repeat, idx), g = e.roi[m.channel];
      var den = g ? sum(g.den, idx) : 0;
      out.push({ ch: m.channel, rev: rev, spend: s, roas: s > 0 ? rev / s : null, roi: den ? sum(g.num, idx) / den : null });
    });
    return out;
  }
  function ratioRows(list, key, fmt) {
    var rows = list.slice().sort(function (a, b) { return (b[key] === null ? -1e9 : b[key]) - (a[key] === null ? -1e9 : a[key]); });
    var max = Math.max.apply(null, rows.map(function (r) { return r[key] || 0; }).concat([0.0001]));
    return rows.map(function (r) {
      var c = K.CHANNELS[r.ch] || [r.ch, 'ph-circle'], v = r[key];
      var fill = v === null ? '' : '<span style="width:' + (Math.max(0, v) / max * 100).toFixed(1) + '%;background:var(' + (v < 0 ? '--status-bad' : '--data-1') + ')"></span>';
      return '<div class="lt-bar-row"><span class="lt-logo-tile"><i class="ph ' + c[1] + '"></i></span><span class="subhead lt-bar-row__name">' + c[0] + '</span>' +
        '<span class="lt-bar-track">' + fill + '</span><span class="lt-num num-m' + (v === null ? ' sec' : '') + '">' + (v === null ? 'sem anúncio' : fmt(v)) + '</span></div>';
    }).join('');
  }
  // ROAS bars with the revenue line above them: two plots stacked on the same channels, each with its own axis (never
  // two scales on one plot).
  function roasChart(list) {
    var rows = list.filter(function (r) { return r.roas !== null; }).sort(function (a, b) { return b.roas - a.roas; });
    var names = rows.map(function (r) { return K.chName(r.ch); }), ink2 = tok('--ink-secondary'), sep = tok('--separator');
    var o = K.base(names);
    o.legend = K.legendTop();
    o.grid = [{ left: 64, right: 16, top: 44, height: '22%' }, { left: 64, right: 16, top: '48%', bottom: 28 }];
    o.xAxis = [{ type: 'category', data: names, gridIndex: 0, boundaryGap: true, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { show: false } },
               { type: 'category', data: names, gridIndex: 1, boundaryGap: true, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: ink2, fontSize: 12 } }];
    o.yAxis = [{ type: 'value', gridIndex: 0, splitNumber: 2, splitLine: { lineStyle: { color: sep } }, axisLabel: { color: ink2, fontSize: 11, formatter: K.brlFmt } },
               { type: 'value', gridIndex: 1, splitLine: { lineStyle: { color: sep } }, axisLabel: { color: ink2, fontSize: 11, formatter: function (v) { return F.int(v) + '×'; } } }];
    o.axisPointer = { link: [{ xAxisIndex: 'all' }] };
    o.tooltip.formatter = function (ps) {
      var r = rows[ps[0].dataIndex];
      return '<b>' + K.chName(r.ch) + '</b><br>Receita ' + F.brl(r.rev) + '<br>Investimento ' + F.brl(r.spend) + '<br>ROAS ' + F.ratio(r.roas) + '×';
    };
    o.series = [
      Object.assign(K.lineSeries('Receita', rows.map(function (r) { return r.rev; }), tok('--data-2'), true), { xAxisIndex: 0, yAxisIndex: 0, smooth: 0.25, showSymbol: true }),
      { name: 'ROAS', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, barWidth: '46%', barMaxWidth: 44, color: tok('--data-1'),
        itemStyle: { borderRadius: [8, 8, 0, 0] }, showBackground: true, backgroundStyle: { color: tok('--surface-sunken'), borderRadius: [8, 8, 0, 0] },
        label: { show: true, position: 'top', color: ink2, fontSize: 11, formatter: function (p) { return F.ratio(p.value) + '×'; } },
        data: rows.map(function (r) { return r.roas; }) }
    ];
    o.animationDuration = 800;
    return o;
  }

  // ---------------------------------------------------------------- funnel (HTML, lt-funnel)
  function funnelHtml(e, idx) {
    var keys = state.funnel === 'todos' ? Object.keys(e.funnel) : [state.funnel];
    var v = STEPS.map(function (s) { return keys.reduce(function (t, ch) { return t + (e.funnel[ch] ? sum(e.funnel[ch][s[0]], idx) : 0); }, 0); });
    if (!v[0]) return '<p class="footnote sec empty">Sem mídia paga no período.</p>';
    var lo = Math.log10(Math.max(1, v[v.length - 1])), hi = Math.log10(v[0]);
    var conv = v.map(function (x, k) { return k ? (v[k - 1] ? x / v[k - 1] : 0) : null; });
    var worst = -1, worstAtt = 1;
    conv.forEach(function (c, k) { if (k && c / RATES[k][1] < worstAtt) { worstAtt = c / RATES[k][1]; worst = k; } });
    return '<div class="lt-funnel">' + STEPS.map(function (s, k) {
      var w = 22 + 78 * (hi > lo ? (Math.log10(Math.max(1, v[k])) - lo) / (hi - lo) : 1);
      var gap = '';
      if (k) {
        var att = conv[k] / RATES[k][1], kind = att >= 1 ? 'good' : att >= 0.85 ? 'warn' : 'bad';
        gap = '<div class="lt-funnel__gap"><span class="lt-badge lt-badge--' + kind + '"><i class="ph-fill ph-arrow-down"></i>' + RATES[k][0] + ' ' + F.pct(conv[k], conv[k] < 0.1 ? 1 : 0) +
          '</span><span class="caption-1 sec">referência ' + F.pct(RATES[k][1], RATES[k][1] < 0.1 ? 1 : 0) + '</span>' +
          (k === worst ? '<span class="lt-badge lt-badge--bad"><i class="ph-fill ph-lightning"></i>Ponto de atrito</span>' : '') + '</div>';
      }
      return gap + '<div class="lt-funnel__step' + (k === worst ? ' is-friction' : '') + '"><span class="lt-funnel__name"><i class="ph ' + s[2] + '"></i><span class="subhead">' + s[1] + '</span></span>' +
        '<span class="lt-funnel__lane"><span class="lt-funnel__bar" data-w="' + w.toFixed(1) + '"></span></span>' +
        '<span class="lt-num num-m">' + F.int(v[k]) + '</span><span class="caption-1 sec lt-funnel__share">' + (k ? F.pct(v[k] / v[0], v[k] / v[0] < 0.01 ? 2 : 1) + ' das impressões' : 'topo') + '</span></div>';
    }).join('') + '</div>';
  }
  function grow(root) {   // bars and the thermometer grow from zero on the next frame (CSS transitions)
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        root.querySelectorAll('.lt-funnel__bar').forEach(function (b) { b.style.width = b.getAttribute('data-w') + '%'; });
        root.querySelectorAll('.lt-thermo__fill').forEach(function (b) { b.style.width = b.getAttribute('data-p') + '%'; });
        root.querySelectorAll('.lt-prodlist').forEach(function (l) { l.classList.add('is-grown'); });
      });
    });
  }

  // ---------------------------------------------------------------- cancellation rate over time
  function cancelChart(d, idx) {
    var bk = K.buckets(idx), st = d.status.b2c;
    var rate = bk.map(function (b) {
      var c = sum(st.canceled, b.idx), all = c + sum(st.paid, b.idx) + sum(st.refunded, b.idx);
      return all ? c / all : null;
    });
    var c = 0, all = 0;
    idx.forEach(function (i) { c += st.canceled[i]; all += st.canceled[i] + st.paid[i] + st.refunded[i]; });
    var avg = all ? c / all : 0;
    var o = K.base(bk.map(function (b) { return b.label; }));
    o.yAxis.axisLabel.formatter = function (v) { return F.pct(v, 1); };
    o.yAxis.scale = true;
    o.tooltip.valueFormatter = function (v) { return v === null ? '–' : F.pct(v, 1); };
    var s = K.lineSeries('Taxa de cancelamento', rate, tok('--data-3'), true);
    s.markLine = { symbol: 'none', silent: true, lineStyle: { color: tok('--ink-tertiary'), type: 'dashed', width: 1 },
      label: { color: tok('--ink-secondary'), fontSize: 11, formatter: 'média ' + F.pct(avg, 1), position: 'insideEndTop' }, data: [{ yAxis: avg }] };
    o.series = [s];
    return { option: o, avg: avg, canceled: c, all: all };
  }

  // ---------------------------------------------------------------- page
  function seg(name, opts, cur) {
    return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
      return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
  }
  function render(view, all, e) {
    K.dispose();
    closeSheet(true);
    // online only: the store counters (PDV) have their own tab
    var d = Object.assign({}, all, { media: all.media.filter(function (m) { return m.channel !== 'pdv_fisico'; }) });
    var over = { noProfit: true, line: 'b2c', period: state.period, from: state.from, to: state.to };
    var idx = App.window(state.period, state.from, state.to), span = App.span(state.period, state.from, state.to);
    var when = App.periodLabel(state.period, state.from, state.to), step = idx.length <= K.DAILY_MAX ? 'por dia' : 'por mês';
    var rows = stockRows(e, idx), ratios = channelRatios(d, e, idx), cancel = cancelChart(d, idx);
    var rn = d.kpi.receita_nova.b2c;
    var rev = sum(rn.actual, idx), target = sum(rn.target, idx);
    var tiles = K.run(over, function () { return K.kpiTiles(d, idx); });
    tiles = tiles.replace('<section class="kpis">', '<section class="kpis kpis--4">').replace('</section>', extraTiles(d, e, idx, rows).join('') + '</section>');
    var risky = rows.filter(function (r) { return r.st === 'ruptura'; }).length;
    var legend = ['ruptura', 'baixo', 'ok', 'excesso'].map(function (k) {
      return '<span><i class="sw" style="background:var(' + STATUS[k].color + ')"></i>' + STATUS[k].short + '</span>'; }).join('');
    var legend2 = '<div class="legend caption-1 sec"><span><i class="sw" style="background:var(--data-1)"></i>Receita Nova</span><span><i class="sw" style="background:var(--data-2)"></i>Receita Líquida</span></div>';
    var C = K.card;
    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">E-commerce</h1>' +
        '<p class="body concl">' + when + ': <b>' + F.brl(rev) + '</b> de Receita Nova (' + F.pct(rev < target ? Math.floor(rev / target * 100) / 100 : rev / target, 0) + ' da meta), ' +
        F.pct(cancel.avg, 1) + ' dos pedidos cancelados e ' + (risky ? '<b>' + risky + (risky === 1 ? ' produto' : ' produtos') + ' em risco de ruptura</b>.' : 'nenhum produto em risco de ruptura.') + '</p></div>' +
        '<div class="tools">' + seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano'], ['custom', 'Personalizado']], state.period) +
        App.dateRange(state.period === 'custom' ? App.rangeLabel(App.dayIso(span[0]), App.dayIso(span[1])) : 'Escolher datas', state.period === 'custom') + '</div></header>' +
      tiles +
      '<section class="grid">' + K.run(over, function () { return K.highlights(d, idx); }) +
        '<h2 class="headline section-title">Estoque e reposição · fim de ' + when + '</h2>' +
        C('span-8 chart-card chart-card--fill', 'Estoque por produto', 'Unidades no CD do e-commerce · alertas primeiro · passe o mouse para ver o produto, clique para abrir', '<div class="lt-chart-stage">' + prodList('stock', rows) + '</div>', '<div class="legend caption-1 sec">' + legend + '</div>') +
        C('span-4 chart-card chart-card--fill', 'Sell-out', 'Quanto do estoque disponível no período virou venda', thermo(rows)) +
        C('span-12 chart-card chart-card--fill', 'Reposição: cobertura x chegada', 'A barra é quantos dias o estoque dura no ritmo típico das últimas 4 semanas; o traço é o dia em que o próximo pedido chega. Se a barra termina antes do traço, o produto zera.', '<div class="lt-chart-stage">' + prodList('restock', rows) + '</div>', '<div class="legend caption-1 sec">' + legend + '<span><i class="sw sw--tick"></i>Chegada</span></div>') +
        '<h2 class="headline section-title">Ao longo do período · ' + when + '</h2>' +
        C('span-7 chart-card', 'Receita Nova e Receita Líquida', 'R$ ' + step + ' · E-commerce (B2C)', '<div class="echart" id="ch-rev"></div>', legend2) +
        C('span-5 chart-card', 'Ticket médio B2C', 'Receita Nova por pedido pago, ' + step, '<div class="echart" id="ch-ticket-b2c"></div>') +
        '<h2 class="headline section-title">Mídia e canais · ' + when + '</h2>' +
        C('span-6 list-card', 'Maiores ROAS por canal', 'Receita por R$ 1 investido em anúncios', '<div class="lt-bars">' + ratioRows(ratios, 'roas', function (v) { return F.ratio(v) + '×'; }) + '</div>') +
        C('span-6 list-card', 'Maiores ROI por canal', 'Margem de contribuição sobre o custo de vender: mídia, produto e frete', '<div class="lt-bars">' + ratioRows(ratios, 'roi', function (v) { return F.pct(v, 0); }) + '</div>') +
        C('span-12 chart-card chart-card--tall', 'ROAS e receita por canal', 'Canais com anúncio · a linha de cima é a receita, as barras de baixo o ROAS, cada uma com sua escala', '<div class="echart" id="ch-roas"></div>') +
        K.run(over, function () {
          return C('span-6 list-card', 'Vendas por origem', 'Pedidos pagos', '<div class="lt-bars">' + K.channelRows(d, idx, 'sales') + '</div>', K.splitLegend()) +
            C('span-6 list-card', 'Receita por origem', 'Receita Nova', '<div class="lt-bars">' + K.channelRows(d, idx, 'revenue') + '</div>', K.splitLegend()) +
            C('span-6 list-card', 'Clientes novos por origem', 'Primeira compra de quem se cadastrou no período', '<div class="lt-bars">' + K.channelRows(d, idx, 'new') + '</div>');
        }) +
        C('span-6 chart-card chart-card--fill', 'Investimento x vendas', 'Cada ponto é um canal pago em um mês', '<div class="echart" id="ch-scatter"></div>') +
        '<h2 class="headline section-title">Funil e cancelamento · ' + when + '</h2>' +
        C('span-12 list-card', 'Funil da mídia paga', 'Impressões e cliques dos anúncios, carrinho e checkout do site, vendas aprovadas · barras em escala logarítmica · o ponto de atrito é o passo mais abaixo da referência',
          '<div id="ecom-funnel">' + funnelHtml(e, idx) + '</div>', seg('funnel', FUNNEL_CH, state.funnel)) +
        C('span-7 chart-card', 'Taxa de cancelamento', 'Pedidos cancelados sobre todos os pedidos, ' + step + ' · ' + F.int(cancel.canceled) + ' de ' + F.int(cancel.all), '<div class="echart" id="ch-cancel"></div>') +
        C('span-5 chart-card', 'Aprovadas, canceladas e estornadas', 'Pedidos do período', '<div class="echart" id="ch-status"></div>') +
      '</section>' +
      '<p class="footnote foot">Estoque do centro de distribuição do e-commerce, sem as lojas físicas. Referências do funil e do ROAS: ordem de grandeza do varejo online. ' +
      'Fotos dos produtos: site oficial da marca, uso ilustrativo. Período: ' + when + '.</p>';

    App.seg(view, function (name, value) {
      if (name === 'funnel') {
        state.funnel = value;
        var box = document.getElementById('ecom-funnel');
        box.innerHTML = funnelHtml(e, App.window(state.period, state.from, state.to));
        grow(box);
        return;
      }
      if (name === 'period' && value === 'custom') { var s = App.span(state.period, state.from, state.to); state.from = App.dayIso(s[0]); state.to = App.dayIso(s[1]); }
      state[name] = value; render(view, all, e);
    });
    App.bindDateRange(view, App.dayIso(span[0]), App.dayIso(span[1]), function (from, to) {
      state.period = 'custom'; state.from = from; state.to = to; render(view, all, e);
    });
    K.run(over, function () { K.drawCharts(d, idx); });
    prodInteractions(view, rows, idx);
    K.mount('ch-roas', roasChart(ratios));
    K.mount('ch-cancel', cancel.option);
    grow(view);
  }

  App.pages.ecommerce = function (view) {
    K = App.salesKit;
    Promise.all([App.load('vendas'), App.load('ecommerce')]).then(function (r) {
      render(view, r[0], r[1]);
      var onTheme = function () { render(view, r[0], r[1]); };
      window.addEventListener('resize', K.resize);
      var onKey = function (ev) { if (ev.key === 'Escape') closeSheet(); };
      window.addEventListener('lt-theme', onTheme);
      document.addEventListener('keydown', onKey);
      App.dispose = function () {
        K.dispose();
        closeSheet(true);
        window.removeEventListener('resize', K.resize);
        window.removeEventListener('lt-theme', onTheme);
        document.removeEventListener('keydown', onKey);
      };
    });
  };
})();
