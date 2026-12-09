/* Lattafa Analytics · Sales tab (step 3.2). Reads data/vendas.json; every color comes from the design system tokens. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;

  var CHANNELS = {
    google_search: ['Google Search', 'ph-google-logo'], google_shopping: ['Google Shopping', 'ph-shopping-cart'],
    meta_ads: ['Meta Ads', 'ph-meta-logo'], tiktok_ads: ['TikTok Ads', 'ph-tiktok-logo'], affiliates: ['Afiliados', 'ph-link'],
    influencers: ['Influenciadores', 'ph-star'], sem_custo: ['Sem custo', 'ph-cursor-click'],
    google_search_b2b: ['Google Search B2B', 'ph-google-logo'], linkedin_ads: ['LinkedIn Ads', 'ph-linkedin-logo'],
    trade_shows: ['Feiras', 'ph-storefront'], organic_inbound: ['Inbound orgânico', 'ph-magnifying-glass'],
    outbound_sdr: ['Prospecção SDR', 'ph-phone-outgoing'], referral: ['Indicação', 'ph-users-three'],
    nao_informado: ['Não informado', 'ph-question']
  };
  var LINE_NAME = { total: 'Ambos', b2c: 'E-commerce (B2C)', b2b: 'Comercial (B2B)' };
  var state = { line: 'total', period: 'ano' };
  var charts = [];

  // ---------------------------------------------------------------- helpers
  function tok(name) { return App.css(name); }
  function sumKpi(d, kpi, line, idx) {
    var s = d.kpi[kpi][line];
    return { actual: App.sum(s.actual, idx), target: App.sum(s.target, idx) };
  }
  function ratio(d, name, line, idx, kpi, invert) {
    var p = d.parts[name][line];
    var actual = App.sum(p.num, idx) / App.sum(p.den, idx);
    var tg = idx.map(function (i) { return d.kpi[kpi][line].target[i]; }).filter(function (v) { return v !== null; });
    var target = tg.reduce(function (a, b) { return a + b; }, 0) / tg.length;
    return { actual: actual, target: target, att: invert ? target / actual : actual / target };
  }
  function lines() { return state.line === 'total' ? ['b2c', 'b2b'] : [state.line]; }

  // ---------------------------------------------------------------- KPI tiles
  function tile(label, value, att, goal, hint) {
    return '<article class="lt-material lt-kpi"><span class="footnote sec">' + label + '</span>' +
      '<span class="lt-num num-l">' + value + '</span>' + App.status(att) +
      '<span class="caption-1 lt-kpi__goal">meta ' + goal + (hint ? ' · ' + hint : '') + '</span></article>';
  }
  function kpiTiles(d, idx) {
    var L = state.line, out = [];
    [['receita_nova', 'Receita Nova'], ['receita_liquida_nova', 'Receita Líquida Nova'], ['receita_mensal', 'Receita mensal'],
     ['lucro_novo', 'Lucro Novo']].forEach(function (k) {
      var v = sumKpi(d, k[0], L, idx);
      out.push(tile(k[1], F.brl(v.actual), v.actual / v.target, F.brl(v.target)));
    });
    var lm = sumKpi(d, 'lucro_mensal', L, idx);
    out.push(tile(L === 'total' ? 'Lucro mensal' : 'Margem de contribuição', F.brl(lm.actual), lm.actual / lm.target, F.brl(lm.target),
      L === 'total' ? 'operacional' : 'da linha'));
    var roi = ratio(d, 'roi', L, idx, 'roi');
    out.push(tile('ROI', F.pct(roi.actual, 0), roi.att, F.pct(roi.target, 0)));
    if (L === 'total') {
      var c1 = ratio(d, 'cac', 'b2c', idx, 'cac', true), c2 = ratio(d, 'cac', 'b2b', idx, 'cac', true);
      out.push('<article class="lt-material lt-kpi"><span class="footnote sec">CAC</span><div class="lt-kpi__pair">' +
        '<div><span class="caption-1 sec">B2C</span><span class="lt-num num-m">' + F.brl(c1.actual) + '</span>' + App.status(c1.att) + '</div>' +
        '<div><span class="caption-1 sec">B2B</span><span class="lt-num num-m">' + F.brl(c2.actual) + '</span>' + App.status(c2.att) + '</div>' +
        '</div><span class="caption-1 lt-kpi__goal">metas ' + F.brl(c1.target) + ' e ' + F.brl(c2.target) + '</span></article>');
    } else {
      var c = ratio(d, 'cac', L, idx, 'cac', true);
      out.push(tile('CAC', F.brl(c.actual), c.att, F.brl(c.target), 'menor é melhor'));
    }
    return '<section class="kpis">' + out.join('') + '</section>';
  }

  // ---------------------------------------------------------------- highlights (photo cards)
  function photoCard(badge, name, sub, value, img, icon) {
    var media = img ? '<img src="' + img + '" alt="' + name + '"' + (icon === 'ph-user' ? ' class="lt-photo-card__portrait"' : '') + '>' : '<span class="lt-photo-card__ph"><i class="ph ' + icon + '"></i></span>';
    return '<article class="lt-material lt-photo-card lt-photo-card--sm">' + media +
      '<span class="lt-badge lt-badge--rose"><i class="ph-fill ph-crown-simple"></i>' + badge + '</span>' +
      '<div class="lt-glass lt-glass--clear lt-photo-card__strip"><div><p class="headline">' + name + '</p><p class="footnote lt-photo-card__sub">' + sub + '</p></div>' +
      '<p class="lt-num num-l">' + value + '</p></div></article>';
  }
  function best(list, key, idx) {
    return list.slice().sort(function (a, b) { return App.sum(b[key], idx) - App.sum(a[key], idx); })[0];
  }
  function highlights(d, idx) {
    var cards = [];
    if (state.line !== 'b2b') {
      var pu = best(d.products, 'units', idx), pr = best(d.products, 'revenue', idx);
      var pimg = function (p) { return p.photo ? 'img/products/' + p.sku + '@2x.webp' : null; };
      cards.push(photoCard('Produto mais vendido', pu.name, F.brl(App.sum(pu.revenue, idx)) + ' em vendas', F.int(App.sum(pu.units, idx)) + ' un.', pimg(pu), 'ph-drop'));
      cards.push(photoCard('Produto de maior receita', pr.name, F.int(App.sum(pr.units, idx)) + ' unidades', F.brl(App.sum(pr.revenue, idx)), pimg(pr), 'ph-drop'));
    }
    if (state.line !== 'b2c') {
      {
        var closers = d.sellers.filter(function (s) { return s.role === 'closer'; });
        var su = best(closers, 'units', idx), sr = best(closers, 'revenue', idx);
        var simg = function (s) { return s.photo ? 'img/sellers/seller-' + (s.id < 10 ? '0' : '') + s.id + '@2x.webp' : null; };
        cards.push(photoCard('Closer com mais contratos', su.name, F.brl(App.sum(su.revenue, idx)) + ' fechados', F.int(App.sum(su.units, idx)) + ' contratos', simg(su), 'ph-user'));
        cards.push(photoCard('Closer de maior receita', sr.name, F.int(App.sum(sr.units, idx)) + ' contratos', F.brl(App.sum(sr.revenue, idx)), simg(sr), 'ph-user'));
      }
    }
    var cls = cards.length === 4 ? 'span-3' : 'span-6 lt-photo-card--wide';
    return cards.map(function (c) { return c.replace('class="lt-material lt-photo-card', 'class="lt-material ' + cls + ' lt-photo-card'); }).join('');
  }

  // ---------------------------------------------------------------- channel bars (HTML, design system rows)
  // Orders and contracts are not on the same scale, so in Ambos each line gets its own group and its own maximum
  // (revenue is in R$ for both and stays in one list).
  function channelRows(d, idx, mode) {
    if (state.line === 'total' && mode !== 'revenue') {
      return ['b2c', 'b2b'].map(function (ln) {
        return '<p class="caption-1 sec">' + (ln === 'b2c' ? 'E-commerce · ' + (mode === 'new' ? 'clientes' : 'pedidos') : 'Comercial · contratos') + '</p>' +
          channelGroup(d, idx, mode, [ln]);
      }).join('');
    }
    return channelGroup(d, idx, mode, lines());
  }
  function channelGroup(d, idx, mode, want) {
    var rows = d.media.filter(function (m) { return want.indexOf(m.line) >= 0; }).map(function (m) {
      var a, b;
      if (mode === 'sales') { a = App.sum(m.sales_new, idx); b = App.sum(m.sales_repeat, idx); }
      else if (mode === 'revenue') { a = App.sum(m.revenue_new, idx); b = App.sum(m.revenue_repeat, idx); }
      else { a = App.sum(m.new_customers, idx); b = 0; }
      return { m: m, a: a, b: b, t: a + b };
    }).filter(function (r) { return r.t > 0; }).sort(function (x, y) { return y.t - x.t; });
    var max = rows.length ? rows[0].t : 1;
    var fmt = mode === 'revenue' ? F.brl : F.int;
    var split = mode !== 'new' && state.line === 'b2c';
    return rows.map(function (r) {
      var c = CHANNELS[r.m.channel] || [r.m.channel, 'ph-circle'];
      var name = c[0] + (state.line === 'total' && mode === 'revenue' ? ' <span class="caption-2 sec">' + r.m.line.toUpperCase() + '</span>' : '');
      var segs = split
        ? '<span style="width:' + (r.a / max * 100) + '%;background:var(--data-1)"></span><span style="width:' + (r.b / max * 100) + '%;background:var(--data-2)"></span>'
        : '<span style="width:' + (r.t / max * 100) + '%;background:var(--data-1)"></span>';
      var tip = split ? ' title="Novos: ' + fmt(r.a) + ' · Recorrentes: ' + fmt(r.b) + '"' : '';
      return '<div class="lt-bar-row"' + tip + '><span class="lt-logo-tile"><i class="ph ' + c[1] + '"></i></span>' +
        '<span class="subhead lt-bar-row__name">' + name + '</span><span class="lt-bar-track">' + segs + '</span>' +
        '<span class="lt-num num-m">' + fmt(r.t) + '</span></div>';
    }).join('');
  }
  function splitLegend() {
    return state.line === 'b2c'
      ? '<div class="legend caption-1 sec"><span><i class="sw" style="background:var(--data-1)"></i>Cliente novo</span><span><i class="sw" style="background:var(--data-2)"></i>Recorrente</span></div>'
      : '<div class="legend caption-1 sec">' + (state.line === 'b2b' ? 'Todo contrato é de loja nova' : 'Filtre por E-commerce para ver novo x recorrente') + '</div>';
  }

  // ---------------------------------------------------------------- ECharts theme from tokens
  function base() {
    var ink2 = tok('--ink-secondary'), sep = tok('--separator');
    return {
      textStyle: { fontFamily: tok('--font-text'), color: ink2 },
      grid: { left: 8, right: 16, top: 28, bottom: 4, containLabel: true },
      tooltip: { trigger: 'axis', backgroundColor: tok('--surface-solid'), borderWidth: 0, padding: [8, 12],
        textStyle: { color: tok('--ink'), fontFamily: tok('--font-text'), fontSize: 13 },
        extraCssText: 'border-radius:14px;box-shadow:' + tok('--shadow-float') },
      xAxis: { type: 'category', data: App.MONTHS, boundaryGap: false, axisLine: { show: false }, axisTick: { show: false },
        axisLabel: { color: ink2, fontSize: 12 } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: sep } }, axisLabel: { color: ink2, fontSize: 12 } }
    };
  }
  function mount(id, option) {
    var el = document.getElementById(id);
    if (!el || !window.echarts) return;
    var ch = echarts.init(el, null, { renderer: 'svg' });
    ch.setOption(option);
    charts.push(ch);
  }
  function periodArea(idx) {
    if (idx.length === 12) return {};
    return { silent: true, itemStyle: { color: tok('--ink'), opacity: 0.05 },
      data: [[{ xAxis: App.MONTHS[idx[0]] }, { xAxis: App.MONTHS[idx[idx.length - 1]] }]] };
  }
  function lineSeries(name, data, color, area, idx) {
    return { name: name, type: 'line', data: data, smooth: 0.35, symbol: 'circle', symbolSize: 7, showSymbol: false,
      lineStyle: { width: 2.5, color: color }, itemStyle: { color: color, borderColor: tok('--surface-solid'), borderWidth: 2 },
      areaStyle: area ? { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: color + '47' }, { offset: 1, color: color + '00' }]) } : undefined,
      markArea: periodArea(idx) };
  }
  function brlAxis(o) { o.yAxis.axisLabel.formatter = function (v) { return F.brl(v).replace('R$ ', ''); }; return o; }
  function tipBrl(o) { o.tooltip.valueFormatter = function (v) { return F.brl(v); }; return o; }

  function drawCharts(d, idx) {
    var L = state.line, c1 = tok('--data-1'), c2 = tok('--data-2');
    // Receita Nova x Receita Líquida
    var o = tipBrl(brlAxis(base()));
    o.series = [lineSeries('Receita Nova', d.kpi.receita_nova[L].actual, c1, true, idx),
                lineSeries('Receita Líquida Nova', d.kpi.receita_liquida_nova[L].actual, c2, false, idx)];
    mount('ch-rev', o);
    // Lucro Novo
    o = tipBrl(brlAxis(base()));
    o.series = [lineSeries('Lucro Novo', d.kpi.lucro_novo[L].actual, c1, true, idx)];
    mount('ch-profit', o);
    // Ticket médio: one small chart per line, each with its own scale
    lines().forEach(function (ln) {
      var p = d.parts.ticket[ln];
      var t = tipBrl(brlAxis(base()));
      t.yAxis.scale = true;
      t.series = [lineSeries('Ticket médio ' + ln.toUpperCase(), p.num.map(function (v, i) { return p.den[i] ? v / p.den[i] : null; }), ln === 'b2c' ? c1 : c2, true, idx)];
      mount('ch-ticket-' + ln, t);
    });
    // Donut: products (B2C) or plans (B2B); in Ambos the B2C products
    var src = L === 'b2b' ? d.plans : d.products;
    var ranked = src.map(function (p) { return { name: p.name, value: App.sum(p.units, idx) }; }).sort(function (a, b) { return b.value - a.value; });
    var top = ranked.slice(0, 5), rest = ranked.slice(5).reduce(function (t, p) { return t + p.value; }, 0);
    if (rest > 0) top.push({ name: 'Outros (' + (ranked.length - 5) + ')', value: rest });
    mount('ch-products', donut(top, ['--data-1', '--data-2', '--data-3', '--data-4', '--data-5', '--data-muted'], L === 'b2b' ? 'contratos' : 'unidades'));
    // Donut: sale status
    var st = [];
    if (L !== 'b2b') {
      st.push({ name: 'Pedidos aprovados', value: App.sum(d.status.b2c.paid, idx) }, { name: 'Pedidos cancelados', value: App.sum(d.status.b2c.canceled, idx) },
              { name: 'Pedidos estornados', value: App.sum(d.status.b2c.refunded, idx) });
    }
    if (L !== 'b2c') {
      st.push({ name: 'Contratos ativos', value: App.sum(d.status.b2b.active, idx) }, { name: 'Contratos cancelados', value: App.sum(d.status.b2b.canceled, idx) });
    }
    mount('ch-status', donut(st, ['--data-1', '--data-3', '--data-6', '--data-2', '--data-4'], 'vendas'));
    // Scatter: paid channel x month
    var paid = d.media.filter(function (m) { return lines().indexOf(m.line) >= 0 && App.sum(m.spend, [0,1,2,3,4,5,6,7,8,9,10,11]) > 0; });
    var palette = ['--data-1', '--data-2', '--data-3', '--data-4', '--data-5', '--data-6'];
    var series;
    if (L === 'total') {
      series = ['b2c', 'b2b'].map(function (ln, k) {
        return scatter(ln === 'b2c' ? 'E-commerce (pedidos)' : 'Comercial (contratos)', tok(palette[k]),
          paid.filter(function (m) { return m.line === ln; }), idx);
      });
    } else {
      series = paid.map(function (m, k) { return scatter((CHANNELS[m.channel] || [m.channel])[0], tok(palette[k % 6]), [m], idx); });
    }
    var so = base();
    so.tooltip = Object.assign(so.tooltip, { trigger: 'item', formatter: function (p) {
      return '<b>' + p.data[2] + '</b> · ' + App.MONTHS[p.data[3]] + '<br>Investimento ' + F.brl(p.data[0]) + '<br>Vendas ' + F.int(p.data[1]); } });
    so.xAxis = { type: 'value', name: 'Investimento', nameLocation: 'middle', nameGap: 28, splitLine: { show: false },
      axisLabel: { color: tok('--ink-secondary'), formatter: function (v) { return F.brl(v).replace('R$ ', ''); } }, axisLine: { lineStyle: { color: tok('--separator') } } };
    so.yAxis = { type: L === 'total' ? 'log' : 'value', name: 'Vendas', splitLine: { lineStyle: { color: tok('--separator') } }, axisLabel: { color: tok('--ink-secondary') } };
    so.grid = { left: 8, right: 24, top: 36, bottom: 32, containLabel: true };
    so.legend = { top: 0, left: 0, icon: 'roundRect', itemWidth: 10, itemHeight: 10, textStyle: { color: tok('--ink-secondary'), fontSize: 12 } };
    so.series = series;
    mount('ch-scatter', so);
  }
  function scatter(name, color, rows, idx) {
    var pts = [];
    rows.forEach(function (m) {
      idx.forEach(function (i) {
        var s = m.spend[i], v = m.sales_new[i] + m.sales_repeat[i];
        if (s > 0 && v > 0) pts.push([s, v, (CHANNELS[m.channel] || [m.channel])[0], i]);
      });
    });
    return { name: name, type: 'scatter', data: pts, symbolSize: 11,
      itemStyle: { color: color, opacity: 0.85, borderColor: tok('--surface-solid'), borderWidth: 2 } };
  }
  function donut(data, colors, unit) {
    var total = data.reduce(function (t, p) { return t + p.value; }, 0);
    return {
      textStyle: { fontFamily: tok('--font-text') },
      tooltip: { trigger: 'item', backgroundColor: tok('--surface-solid'), borderWidth: 0, padding: [8, 12],
        textStyle: { color: tok('--ink'), fontSize: 13 }, extraCssText: 'border-radius:14px;box-shadow:' + tok('--shadow-float'),
        formatter: function (p) { return '<b>' + p.name + '</b><br>' + F.int(p.value) + ' ' + unit + ' · ' + F.pct(p.value / total); } },
      legend: { orient: 'vertical', right: 0, top: 'middle', icon: 'roundRect', itemWidth: 10, itemHeight: 10, itemGap: 10,
        textStyle: { color: tok('--ink-secondary'), fontSize: 12 },
        formatter: function (n) { var p = data.filter(function (x) { return x.name === n; })[0]; return n + '  ' + F.pct(p.value / total); } },
      title: { text: F.int(total), subtext: unit, left: '29%', top: '41%', textAlign: 'center',
        textStyle: { color: tok('--ink'), fontFamily: tok('--font-display'), fontSize: 22, fontWeight: 600 },
        subtextStyle: { color: tok('--ink-secondary'), fontSize: 12 } },
      series: [{ type: 'pie', radius: ['56%', '80%'], center: ['30%', '50%'], padAngle: 1.5, itemStyle: { borderRadius: 6 },
        label: { show: false }, data: data.map(function (p, k) { return Object.assign({ itemStyle: { color: tok(colors[k]) } }, p); }) }]
    };
  }

  // ---------------------------------------------------------------- page
  function card(cls, title, sub, body, extra) {
    return '<article class="lt-material card ' + cls + '"><div class="card-head"><div><h3 class="title-3">' + title + '</h3>' +
      '<p class="footnote sec">' + sub + '</p></div>' + (extra || '') + '</div>' + body + '</article>';
  }
  function render(view, d) {
    charts.forEach(function (c) { c.dispose(); }); charts = [];
    var idx = App.window(state.period), L = state.line;
    var rn = sumKpi(d, 'receita_nova', L, idx), ln = sumKpi(d, 'lucro_novo', L, idx);
    var when = App.periodLabel(state.period);
    var seg = function (name, opts, cur) {
      return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
        return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
    };
    var tickets = lines().map(function (l) {
      return card(lines().length === 2 ? 'span-6 chart-card' : 'span-12 chart-card', 'Ticket médio ' + (l === 'b2c' ? 'B2C' : 'B2B'),
        l === 'b2c' ? 'Receita Nova por pedido pago, por mês' : 'Valor total do contrato, por mês', '<div class="echart" id="ch-ticket-' + l + '"></div>');
    }).join('');
    var legend2 = '<div class="legend caption-1 sec"><span><i class="sw" style="background:var(--data-1)"></i>Receita Nova</span><span><i class="sw" style="background:var(--data-2)"></i>Receita Líquida</span></div>';
    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">Vendas</h1>' +
        '<p class="body concl">' + LINE_NAME[L] + ', ' + when + ': <b>' + F.brl(rn.actual) + '</b> de Receita Nova (' + F.pct(rn.actual / rn.target, 0) +
        ' da meta) e <b>' + F.brl(ln.actual) + '</b> de Lucro Novo.</p></div>' +
        '<div class="tools">' + seg('line', [['total', 'Ambos'], ['b2c', 'E-commerce B2C'], ['b2b', 'Comercial B2B']], L) +
        seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano']], state.period) + '</div></header>' +
      kpiTiles(d, idx) +
      '<section class="grid">' + highlights(d, idx) +
        '<h2 class="headline section-title">Ao longo do ano</h2>' +
        card('span-7 chart-card', 'Receita Nova e Receita Líquida', 'R$ por mês · ' + LINE_NAME[L], '<div class="echart" id="ch-rev"></div>', legend2) +
        card('span-5 chart-card', 'Lucro Novo', 'Margem de contribuição das vendas novas, R$ por mês', '<div class="echart" id="ch-profit"></div>') +
        tickets +
        '<h2 class="headline section-title">Canais e produtos · ' + when + '</h2>' +
        card('span-6 list-card', 'Vendas por origem', L === 'b2b' ? 'Contratos assinados' : 'Pedidos pagos', '<div class="lt-bars">' + channelRows(d, idx, 'sales') + '</div>', splitLegend()) +
        card('span-6 list-card', 'Receita por origem', 'Receita Nova', '<div class="lt-bars">' + channelRows(d, idx, 'revenue') + '</div>', splitLegend()) +
        card('span-5 list-card', 'Clientes novos por origem', L === 'b2b' ? 'Lojas novas (contratos)' : 'Primeira compra de quem se cadastrou no período', '<div class="lt-bars">' + channelRows(d, idx, 'new') + '</div>') +
        card('span-7 chart-card chart-card--tall', 'Investimento x vendas', 'Cada ponto é um canal pago em um mês' + (L === 'total' ? ' · vendas em escala logarítmica' : ''), '<div class="echart" id="ch-scatter"></div>') +
        card('span-6 chart-card', L === 'b2b' ? 'Contratos por plano' : 'Vendas por produto', L === 'b2b' ? 'Contratos assinados' : 'Unidades vendidas · 5 maiores e o resto', '<div class="echart" id="ch-products"></div>') +
        card('span-6 chart-card', 'Aprovadas, canceladas e estornadas', L === 'b2b' ? 'Contratos assinados no período' : 'Pedidos do período', '<div class="echart" id="ch-status"></div>') +
      '</section>' +
      '<p class="footnote foot">Retratos gerados por IA. Fotos dos produtos: site oficial da marca, uso ilustrativo. Período fechado em ' + when + '.</p>';
    App.seg(view, function (name, value) { state[name] = value; render(view, d); });
    drawCharts(d, idx);
  }

  function resize() { charts.forEach(function (c) { c.resize(); }); }

  App.pages.vendas = function (view) {
    App.load('vendas').then(function (d) {
      render(view, d);
      var onTheme = function () { render(view, d); };
      window.addEventListener('resize', resize);
      window.addEventListener('lt-theme', onTheme);
      App.dispose = function () {
        charts.forEach(function (c) { c.dispose(); }); charts = [];
        window.removeEventListener('resize', resize);
        window.removeEventListener('lt-theme', onTheme);
      };
    });
  };
})();
