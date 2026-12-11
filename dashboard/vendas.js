/* Lattafa Analytics · Sales tab (step 3.2). Reads data/vendas.json (one value per day); every color comes from the
   design system tokens. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;

  var CHANNELS = {
    google_search: ['Google Search', 'ph-google-logo'], google_shopping: ['Google Shopping', 'ph-shopping-cart'],
    meta_ads: ['Meta Ads', 'ph-meta-logo'], tiktok_ads: ['TikTok Ads', 'ph-tiktok-logo'], affiliates: ['Afiliados', 'ph-link'],
    influencers: ['Influenciadores', 'ph-star'], pdv_fisico: ['PDV físico', 'ph-map-pin'],
    google_search_b2b: ['Google Search B2B', 'ph-google-logo'], linkedin_ads: ['LinkedIn Ads', 'ph-linkedin-logo'],
    trade_shows: ['Feiras', 'ph-storefront'], organic_inbound: ['Inbound orgânico', 'ph-magnifying-glass'],
    outbound_sdr: ['Prospecção SDR', 'ph-phone-outgoing'], referral: ['Indicação', 'ph-users-three'],
    nao_informado: ['Não informado', 'ph-question']
  };
  var LINE_NAME = { total: 'Ambos', b2c: 'E-commerce (B2C)', b2b: 'Comercial (B2B)' };
  var DAILY_MAX = 92;   // up to about 3 months the line charts show one point per day, above that one per month
  var state = { line: 'total', period: 'ano', from: App.START, to: App.END };
  var charts = [];
  var stackMeta = null;
  var CATEGORY = { edp: 'Eau de parfum', body: 'Body mist e spray', decant: 'Decant', kit: 'Kit', premium: 'Linha premium' };

  // ---------------------------------------------------------------- helpers
  function tok(name) { return App.css(name); }
  function chName(ch) { return (CHANNELS[ch] || [ch])[0]; }
  function idxNow() { return App.window(state.period, state.from, state.to); }
  function sumKpi(d, kpi, line, idx) {
    var s = d.kpi[kpi][line];
    return { actual: App.sum(s.actual, idx), target: App.sum(s.target, idx) };
  }
  // Ratio: numerator and denominator added up over the days; target: the monthly target averaged over the days.
  function ratio(d, name, line, idx, invert) {
    var p = d.parts[name][line], t = d.kpi[name][line].target;
    var actual = App.sum(p.num, idx) / App.sum(p.den, idx);
    var target = App.sum(t, idx) / idx.length;
    return { actual: actual, target: target, att: invert ? target / actual : actual / target };
  }
  function lines() { return state.line === 'total' ? ['b2c', 'b2b'] : [state.line]; }
  // Buckets of the line charts: days for a short range, months (partial at the edges) for a long one.
  function buckets(idx) {
    if (idx.length <= DAILY_MAX) return idx.map(function (i) { return { label: App.dayLabel(i), idx: [i] }; });
    return byMonth(idx);
  }
  function byMonth(idx) {
    var out = [], by = {};
    idx.forEach(function (i) {
      var m = App.monthIndex(i);
      if (!by[m]) { by[m] = { label: App.MONTHS[m], idx: [] }; out.push(by[m]); }
      by[m].idx.push(i);
    });
    return out;
  }

  // ---------------------------------------------------------------- KPI tiles
  function tile(label, value, att, goal, hint) {
    return '<article class="lt-material lt-kpi"><span class="footnote sec">' + label + '</span>' +
      '<span class="lt-num num-l">' + value + '</span>' + App.status(att) +
      '<span class="caption-1 lt-kpi__goal">meta ' + goal + (hint ? ' · ' + hint : '') + '</span></article>';
  }
  function kpiTiles(d, idx) {
    var L = state.line, out = [];
    [['receita_nova', 'Receita Nova'], ['receita_liquida_nova', 'Receita Líquida Nova'], ['receita_mensal', 'Receita mensal'],
     ['lucro_novo', 'Lucro Novo']].filter(function (k) { return !state.noProfit || k[0] !== 'lucro_novo'; }).forEach(function (k) {
      var v = sumKpi(d, k[0], L, idx);
      out.push(tile(k[1], F.brl(v.actual), v.actual / v.target, F.brl(v.target)));
    });
    // Lucro mensal: what came in during the period minus the line's own costs, before the payroll of the other areas.
    // In Ambos it is the sum of the two lines; the operating profit (after that payroll) belongs to the Administrativo
    // tab, as "Lucro operacional mensal".
    var lm = lines().reduce(function (t, ln) {
      var v = sumKpi(d, 'lucro_mensal', ln, idx);
      return { actual: t.actual + v.actual, target: t.target + v.target };
    }, { actual: 0, target: 0 });
    if (!state.noProfit) out.push(tile('Lucro mensal', F.brl(lm.actual), lm.actual / lm.target, F.brl(lm.target), 'antes da folha das outras áreas'));
    var roi = ratio(d, 'roi', L, idx);
    out.push(tile('ROI', F.pct(roi.actual, 0), roi.att, F.pct(roi.target, 0)));
    if (L === 'total') {
      var c1 = ratio(d, 'cac', 'b2c', idx, true), c2 = ratio(d, 'cac', 'b2b', idx, true);
      out.push('<article class="lt-material lt-kpi"><span class="footnote sec">CAC</span><div class="lt-kpi__pair">' +
        '<div><span class="caption-1 sec">B2C</span><span class="lt-num num-m">' + F.brl(c1.actual) + '</span>' + App.status(c1.att) + '</div>' +
        '<div><span class="caption-1 sec">B2B</span><span class="lt-num num-m">' + F.brl(c2.actual) + '</span>' + App.status(c2.att) + '</div>' +
        '</div><span class="caption-1 lt-kpi__goal">metas ' + F.brl(c1.target) + ' e ' + F.brl(c2.target) + '</span></article>');
    } else {
      var c = ratio(d, 'cac', L, idx, true);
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
      var closers = d.sellers.filter(function (s) { return s.role === 'closer'; });
      var su = best(closers, 'units', idx), sr = best(closers, 'revenue', idx);
      var simg = function (s) { return s.photo ? 'img/sellers/seller-' + (s.id < 10 ? '0' : '') + s.id + '@2x.webp' : null; };
      cards.push(photoCard('Closer com mais contratos', su.name, F.brl(App.sum(su.revenue, idx)) + ' fechados', F.int(App.sum(su.units, idx)) + ' contratos', simg(su), 'ph-user'));
      cards.push(photoCard('Closer de maior receita', sr.name, F.int(App.sum(sr.units, idx)) + ' contratos', F.brl(App.sum(sr.revenue, idx)), simg(sr), 'ph-user'));
    }
    var cls = cards.length === 4 ? 'span-3' : 'span-6 lt-photo-card--wide';
    return cards.map(function (c) { return c.replace('class="lt-material lt-photo-card', 'class="lt-material ' + cls + ' lt-photo-card'); }).join('');
  }

  // ---------------------------------------------------------------- channel bars (HTML, design system rows)
  // In Ambos each line gets its own group. Orders and contracts are not on the same scale, so each group has its own
  // maximum; revenue is in R$ for both, so its two groups share one maximum and stay comparable.
  function channelRows(d, idx, mode) {
    if (state.line !== 'total') return channelGroup(d, idx, mode, [state.line]);
    var unit = { sales: 'pedidos', revenue: 'receita', 'new': 'clientes' }[mode];
    var max = mode === 'revenue' ? Math.max.apply(null, d.media.map(function (m) { return App.sum(m.revenue_new, idx) + App.sum(m.revenue_repeat, idx); })) : null;
    return ['b2c', 'b2b'].map(function (ln) {
      return '<p class="caption-1 sec">' + (ln === 'b2c' ? 'E-commerce · ' + unit : 'Comercial · ' + (mode === 'revenue' ? 'receita' : 'contratos')) + '</p>' +
        channelGroup(d, idx, mode, [ln], max);
    }).join('');
  }
  function channelGroup(d, idx, mode, want, shared) {
    var rows = d.media.filter(function (m) { return want.indexOf(m.line) >= 0; }).map(function (m) {
      var a, b;
      if (mode === 'sales') { a = App.sum(m.sales_new, idx); b = App.sum(m.sales_repeat, idx); }
      else if (mode === 'revenue') { a = App.sum(m.revenue_new, idx); b = App.sum(m.revenue_repeat, idx); }
      else { a = App.sum(m.new_customers, idx); b = 0; }
      return { m: m, a: a, b: b, t: a + b };
    }).filter(function (r) { return r.t > 0; }).sort(function (x, y) { return y.t - x.t; });
    if (!rows.length) return '<p class="footnote sec empty">Nenhuma venda no período.</p>';
    var max = shared || rows[0].t;
    var fmt = mode === 'revenue' ? F.brl : F.int;
    var split = mode !== 'new' && state.line === 'b2c';
    return rows.map(function (r) {
      var c = CHANNELS[r.m.channel] || [r.m.channel, 'ph-circle'];
      var segs = split
        ? '<span style="width:' + (r.a / max * 100) + '%;background:var(--data-1)"></span><span style="width:' + (r.b / max * 100) + '%;background:var(--data-2)"></span>'
        : '<span style="width:' + (r.t / max * 100) + '%;background:var(--data-1)"></span>';
      var tip = split ? ' title="Novos: ' + fmt(r.a) + ' · Recorrentes: ' + fmt(r.b) + '"' : '';
      return '<div class="lt-bar-row"' + tip + '><span class="lt-logo-tile"><i class="ph ' + c[1] + '"></i></span>' +
        '<span class="subhead lt-bar-row__name">' + c[0] + '</span><span class="lt-bar-track">' + segs + '</span>' +
        '<span class="lt-num num-m">' + fmt(r.t) + '</span></div>';
    }).join('');
  }
  function splitLegend() {
    return state.line === 'b2c'
      ? '<div class="legend caption-1 sec"><span><i class="sw" style="background:var(--data-1)"></i>Cliente novo</span><span><i class="sw" style="background:var(--data-2)"></i>Recorrente</span></div>'
      : '<div class="legend caption-1 sec">' + (state.line === 'b2b' ? 'Todo contrato é de loja nova' : 'Filtre por E-commerce para ver novo x recorrente') + '</div>';
  }

  // ---------------------------------------------------------------- ECharts theme from tokens
  function base(labels) {
    var ink2 = tok('--ink-secondary'), sep = tok('--separator');
    return {
      textStyle: { fontFamily: tok('--font-text'), color: ink2 },
      grid: { left: 8, right: 16, top: 28, bottom: 4, containLabel: true },
      tooltip: { trigger: 'axis', backgroundColor: tok('--surface-solid'), borderWidth: 0, padding: [8, 12],
        textStyle: { color: tok('--ink'), fontFamily: tok('--font-text'), fontSize: 13 },
        extraCssText: 'border-radius:14px;box-shadow:' + tok('--shadow-float') },
      xAxis: { type: 'category', data: labels, boundaryGap: false, axisLine: { show: false }, axisTick: { show: false },
        axisLabel: { color: ink2, fontSize: 12, hideOverlap: true } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: sep } }, axisLabel: { color: ink2, fontSize: 12 } }
    };
  }
  function legendTop() {
    return { top: 0, left: 0, icon: 'roundRect', itemWidth: 10, itemHeight: 10, itemGap: 14, textStyle: { color: tok('--ink-secondary'), fontSize: 12 } };
  }
  function mount(id, option) {
    var el = document.getElementById(id);
    if (!el || !window.echarts) return;
    var ch = echarts.init(el, null, { renderer: 'svg' });
    ch.setOption(option);
    charts.push(ch);
    if (option.dataZoom) scrollIndicator(ch);
  }
  // Indicador de rolagem do design system (.lt-scroll): pílula de 6 px na cor do texto a 30%, sem trilho. Aparece ao
  // passar o mouse ou rolar e some 1,2 s depois de parar.
  function scrollIndicator(ch) {
    var ink = tok('--ink'), timer = null;
    function rgba(a) { var h = ink.replace('#', ''); return 'rgba(' + [0, 2, 4].map(function (k) { return parseInt(h.substr(k, 2), 16); }).join(',') + ',' + a + ')'; }
    function show(a) { if (!ch.__focus) ch.setOption({ dataZoom: [{}, { fillerColor: rgba(a) }] }); }
    function later() { clearTimeout(timer); timer = setTimeout(function () { show(0); }, 1200); }
    var zr = ch.getZr();
    zr.on('mousemove', function () { show(0.3); later(); });
    zr.on('mousewheel', function () { show(0.45); later(); });
    zr.on('globalout', function () { clearTimeout(timer); show(0); });
  }
  function lineSeries(name, data, color, area) {
    return { name: name, type: 'line', data: data, smooth: 0.35, symbol: 'circle', symbolSize: 7, showSymbol: false, connectNulls: true,
      lineStyle: { width: 2.5, color: color }, itemStyle: { color: color, borderColor: tok('--surface-solid'), borderWidth: 2 },
      areaStyle: area ? { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: color + '47' }, { offset: 1, color: color + '00' }]) } : undefined };
  }
  function brlFmt(v) { return F.brl(v).replace('R$ ', ''); }
  function brlAxis(o) { o.yAxis.axisLabel.formatter = brlFmt; return o; }
  function tipBrl(o) { o.tooltip.valueFormatter = function (v) { return F.brl(v); }; return o; }

  // Revenue by product, stacked by origin. B2C products split by the month's origin mix of each product; B2B plans by
  // the origin of each contract. In Ambos both enter the same ranking (all in R$).
  function productStack(d, idx) {
    var L = state.line, items = [];
    if (L !== 'b2b') {
      d.products.forEach(function (p) {
        var by = {}, total = 0;
        byMonth(idx).forEach(function (b) {
          var rev = App.sum(p.revenue, b.idx), m = App.monthIndex(b.idx[0]), mixTotal = 0;
          Object.keys(p.mix).forEach(function (ch) { mixTotal += p.mix[ch][m] || 0; });
          if (!rev || !mixTotal) return;
          Object.keys(p.mix).forEach(function (ch) { by[ch] = (by[ch] || 0) + rev * (p.mix[ch][m] || 0) / mixTotal; });
          total += rev;
        });
        if (total > 0) items.push({ name: p.name, by: by, total: total, thumb: p.photo ? 'img/products/thumb/' + p.sku + '.webp' : null,
          photo: p.photo ? 'img/products/' + p.sku + '@2x.webp' : null, category: p.category });
      });
    }
    if (L !== 'b2c') {
      d.plans.forEach(function (p) {
        var by = {}, total = 0;
        Object.keys(p.by_channel).forEach(function (ch) { var v = App.sum(p.by_channel[ch], idx); if (v) { by[ch] = v; total += v; } });
        if (total > 0) items.push({ name: p.name + (L === 'total' ? ' · B2B' : ''), by: by, total: total, plan: true });
      });
    }
    items.sort(function (a, b) { return b.total - a.total; });
    // every product, largest first; the chart shows ROWS at a time and scrolls (wheel or drag) through the rest
    var top = items, ROWS = 12;
    // the 5 origins with most revenue among the bars keep a color; the rest fold into "Outras origens"
    var chTotal = {};
    top.forEach(function (it) { Object.keys(it.by).forEach(function (ch) { chTotal[ch] = (chTotal[ch] || 0) + it.by[ch]; }); });
    var origins = Object.keys(chTotal).sort(function (a, b) { return chTotal[b] - chTotal[a]; });
    var keep = origins.slice(0, 5), colors = ['--data-1', '--data-2', '--data-3', '--data-4', '--data-5'];
    var series = keep.map(function (ch, k) {
      return { name: chName(ch), ch: [ch], color: tok(colors[k]) };
    });
    if (origins.length > 5) series.push({ name: 'Outras origens', ch: origins.slice(5), color: tok('--data-muted') });
    var cats = top.map(function (it) { return it.name; });
    var o = base(cats);
    o.legend = legendTop();
    // fixed left margin: the chart does not measure labels with an image, and the longest label (20 characters,
    // 8 px gap and the 28 px thumbnail) fits in 184 px
    o.grid = { left: 184, right: top.length > ROWS ? 40 : 24, top: 56, bottom: 24, containLabel: false };
    o.tooltip.axisPointer = { type: 'shadow', shadowStyle: { color: tok('--separator'), opacity: 0.35 } };
    // fixed scale while scrolling, so a bar keeps its length when it moves up or down
    var maxTotal = top.length ? top[0].total : 0, step = Math.pow(10, Math.floor(Math.log10(maxTotal || 1)));
    var xMax = Math.ceil(maxTotal / (step / 2)) * (step / 2);
    o.tooltip.valueFormatter = function (v) { return F.brl(v); };
    o.xAxis = { type: 'value', min: 0, max: xMax, splitLine: { show: false }, axisLabel: { color: tok('--ink-secondary'), fontSize: 12, formatter: brlFmt, hideOverlap: true } };
    // name, then a 28 px thumbnail next to the bars, so the photos line up in one column. The thumbnails are square
    // with the corners baked in (scripts/product_thumbs.py); with no photo, the design system's rose placeholder.
    var rich = { n: { color: tok('--ink'), fontSize: 12, padding: [0, 8, 0, 0] },
      ph: { width: 28, height: 28, borderRadius: 6, backgroundColor: tok('--rose-100') } };
    var key = {};
    top.forEach(function (it, k) {
      key[it.name] = it.thumb ? 'p' + k : 'ph';
      if (it.thumb) rich['p' + k] = { width: 28, height: 28, backgroundColor: { image: it.thumb } };
    });
    o.yAxis = { type: 'category', inverse: true, data: cats, axisLine: { show: false }, axisTick: { show: false },
      axisLabel: { rich: rich, formatter: function (v) {
        var name = v.length > 20 ? v.slice(0, 19).trim() + '…' : v;
        return '{n|' + name + '}{' + key[v] + '|}';
      } } };
    // Marks in the design system's lt-bar-track: every row is a 12 px pill track (surface-sunken) and every segment a
    // pill of its own, with no outline; the round ends of neighbouring segments leave a notch of track between them.
    // Hovering a segment highlights that origin in every product.
    var vals = series.map(function (s) { return top.map(function (it) { return s.ch.reduce(function (t, ch) { return t + (it.by[ch] || 0); }, 0); }); });
    o.animationDurationUpdate = 650;
    o.animationEasingUpdate = 'cubicInOut';
    o.series = series.map(function (s, k) {
      return { id: 'o' + k, name: s.name, type: 'bar', stack: 'rev', barWidth: 12, barMaxWidth: 12, color: s.color, cursor: 'pointer',
        showBackground: k === 0, backgroundStyle: { color: tok('--surface-sunken'), borderRadius: 6 },
        itemStyle: { borderWidth: 0, borderRadius: 6 },
        emphasis: { focus: 'series', blurScope: 'coordinateSystem' }, blur: { itemStyle: { opacity: 0.3 } },
        data: vals[k] };
    });
    o.yAxis.triggerEvent = true;
    // the tooltip lists only the origins the product actually has, largest first
    o.tooltip.formatter = function (ps) {
      var rows = ps.filter(function (q) { return q.value > 0; }).sort(function (a, b) { return b.value - a.value; });
      return '<b>' + ps[0].name + '</b>' + rows.map(function (q) {
        return '<br>' + q.marker + q.seriesName + '&nbsp;&nbsp;<b style="float:right;margin-left:16px">' + F.brl(q.value) + '</b>'; }).join('');
    };
    stackMeta = { items: top, series: series, vals: vals, xMax: xMax, rows: ROWS };
    if (top.length > ROWS) {
      var win = { yAxisIndex: 0, startValue: 0, endValue: ROWS - 1, zoomLock: true, filterMode: 'filter' };
      o.dataZoom = [
        Object.assign({ type: 'inside', zoomOnMouseWheel: false, moveOnMouseWheel: true, moveOnMouseMove: true }, win),
        Object.assign({ type: 'slider', right: 6, top: 58, bottom: 26, width: 6, showDetail: false, brushSelect: false, showDataShadow: false,
          borderColor: 'transparent', backgroundColor: 'transparent', fillerColor: 'rgba(0,0,0,0)', borderRadius: 3,
          handleSize: 0, handleStyle: { opacity: 0 }, moveHandleSize: 0, emphasis: { handleStyle: { opacity: 0 }, moveHandleStyle: { opacity: 0 } } }, win)
      ];
    }
    return o;
  }

  // Product chart interactions.
  // Hover on a product name or photo: a glass card with the photo at full size, the revenue and the main origin.
  // Click on a bar: the chart keeps only that product, its bar stretches to the full width (the scale becomes its own
  // total) and a breakdown lists every origin with R$ and share, so even the thin segments can be read. A click on the
  // bar again, on "Todos os produtos", on empty space or Esc brings the full ranking back, at the same scroll position.
  function stackInteractions(ch, full) {
    var el = document.getElementById('ch-stack');
    if (!ch || !el || !stackMeta) return;
    var meta = stackMeta, host = el.parentNode, peek = document.createElement('div'), focus = document.createElement('div');
    peek.className = 'lt-peek lt-material lt-material--thick'; peek.hidden = true;
    focus.className = 'lt-focus'; focus.hidden = true;
    host.appendChild(peek); host.appendChild(focus);
    function item(name) { for (var j = 0; j < meta.items.length; j++) if (meta.items[j].name === name) return meta.items[j]; return null; }
    function parts(it) {
      var r = meta.items.indexOf(it);
      return meta.series.map(function (s, k) { return { name: s.name, color: s.color, v: meta.vals[k][r] }; }).filter(function (q) { return q.v > 0; });
    }
    function showPeek(name, y) {
      var it = item(name);
      if (!it || ch.__focus) return;
      var main = parts(it).sort(function (a, b) { return b.v - a.v; })[0];
      if (peek.getAttribute('data-name') !== name) {
        peek.setAttribute('data-name', name);
        peek.innerHTML = (it.photo ? '<img src="' + it.photo + '" alt="">' : '<span class="lt-peek__ph"><i class="ph ph-' + (it.plan ? 'handshake' : 'drop') + '"></i></span>') +
          '<div class="lt-peek__body"><span class="headline">' + it.name + '</span><span class="caption-1 sec">' + (it.plan ? 'Plano B2B' : (CATEGORY[it.category] || 'Produto')) + '</span>' +
          '<span class="lt-num">' + F.brl(it.total) + '</span>' + (main ? '<span class="caption-1 sec">Maior origem: ' + main.name + ' · ' + F.pct(main.v / it.total, 0) + '</span>' : '') + '</div>';
        peek.hidden = false;
        peek.classList.remove('is-in'); void peek.offsetWidth; peek.classList.add('is-in');
      }
      var h = peek.offsetHeight || 300, top = Math.max(0, Math.min(host.clientHeight - h, y - h / 2));
      peek.style.transform = 'translate(196px,' + top + 'px)';
    }
    function hidePeek() { peek.hidden = true; peek.removeAttribute('data-name'); }
    ch.on('mousemove', 'yAxis', function (p) { showPeek(p.value, p.event.offsetY); });
    ch.on('mouseout', 'yAxis', hidePeek);
    ch.getZr().on('globalout', hidePeek);

    var keep = null, enteredAt = 0;
    function enter(name) {
      var it = item(name);
      if (!it) return;
      // the breakdown lists every origin of the product by its own name, also those folded into "Outras origens"
      var r = meta.items.indexOf(it), opt = ch.getOption(), h = ch.getHeight();
      var list = Object.keys(it.by).filter(function (c) { return it.by[c] > 0; }).map(function (c) {
        var s = meta.series.filter(function (x) { return x.ch.indexOf(c) >= 0; })[0];
        return { name: chName(c), color: s ? s.color : tok('--data-muted'), v: it.by[c] };
      }).sort(function (a, b) { return b.v - a.v; });
      keep = opt.dataZoom && opt.dataZoom.length ? { start: opt.dataZoom[0].startValue, end: opt.dataZoom[0].endValue } : null;
      ch.__focus = name;
      enteredAt = performance.now();
      hidePeek();
      ch.setOption({
        grid: { top: 56, bottom: Math.max(24, h - 128) },
        xAxis: { max: it.total },
        yAxis: { data: [name] },
        series: meta.series.map(function (s, k) {
          return { id: 'o' + k, barWidth: 20, barMaxWidth: 20, backgroundStyle: { borderRadius: 10 }, itemStyle: { borderRadius: 10 }, data: [meta.vals[k][r]] };
        }),
        dataZoom: []
      }, { replaceMerge: ['dataZoom'] });
      focus.innerHTML = '<div class="lt-focus__head"><button type="button" class="lt-date-range__btn lt-glass" data-back><i class="ph ph-arrow-left"></i><span>Todos os produtos</span></button>' +
        '<span class="caption-1 sec">' + list.length + (list.length === 1 ? ' origem' : ' origens') + ' · ' + F.brl(it.total) + '</span></div>' +
        '<div class="lt-focus__rows lt-scroll">' + list.map(function (q) {
          return '<div class="lt-focus__row"><i style="background:' + q.color + '"></i><span class="subhead">' + q.name + '</span>' +
            '<span class="lt-meter"><span style="background:' + q.color + ';width:' + (100 * q.v / it.total).toFixed(1) + '%"></span></span>' +
            '<span class="lt-num">' + F.brl(q.v) + '</span><span class="caption-1 sec">' + F.pct(q.v / it.total, 1) + '</span></div>';
        }).join('') + '</div>';
      focus.hidden = false;
      focus.classList.remove('is-in'); void focus.offsetWidth; focus.classList.add('is-in');
      focus.querySelector('[data-back]').addEventListener('click', leave);
    }
    function leave() {
      // the click that opened the focus also reaches the empty-space handler once the bars move: ignore it
      if (!ch.__focus || performance.now() - enteredAt < 400) return;
      ch.__focus = null;
      focus.hidden = true;
      var back = Object.assign({}, full, { grid: full.grid, xAxis: full.xAxis, yAxis: full.yAxis, series: full.series });
      if (full.dataZoom && keep) back.dataZoom = full.dataZoom.map(function (z) { return Object.assign({}, z, { startValue: keep.start, endValue: keep.end }); });
      ch.setOption(back, { replaceMerge: ['dataZoom'] });
    }
    ch.on('click', 'series', function (p) { if (ch.__focus) leave(); else enter(p.name); });
    ch.on('click', 'yAxis', function (p) { if (ch.__focus) leave(); else enter(p.value); });
    ch.getZr().on('click', function (e) { if (!e.target && ch.__focus) leave(); });
    document.addEventListener('keydown', function esc(e) {
      if (!host.isConnected) { document.removeEventListener('keydown', esc); return; }
      if (e.key === 'Escape') leave();
    });
  }

  // Revenue (bars) and investment (line) of each origin that had investment in the period: media, events or, for SDR
  // prospecting, the SDRs' payroll. One axis in R$ for both.
  function revenueInvest(d, idx) {
    var rows = d.media.filter(function (m) { return lines().indexOf(m.line) >= 0; }).map(function (m) {
      return { name: chName(m.channel),
        rev: App.sum(m.revenue_new, idx) + App.sum(m.revenue_repeat, idx), inv: App.sum(m.invest, idx) };
    }).filter(function (r) { return r.inv > 0; }).sort(function (a, b) { return b.rev - a.rev; });
    var o = base(rows.map(function (r) { return r.name; }));
    o.legend = legendTop();
    o.grid = { left: 8, right: 16, top: 36, bottom: 4, containLabel: true };
    o.xAxis.boundaryGap = true;
    o.xAxis.axisLabel = { color: tok('--ink-secondary'), fontSize: 11, interval: 0, rotate: 32 };
    brlAxis(o);
    o.tooltip.formatter = function (ps) {
      var r = rows[ps[0].dataIndex];
      return '<b>' + r.name + '</b><br>Receita ' + F.brl(r.rev) + '<br>Investimento ' + F.brl(r.inv) +
        '<br>Receita por R$ 1 investido: R$ ' + F.ratio(r.rev / r.inv);
    };
    o.series = [
      { name: 'Receita', type: 'bar', barWidth: '52%', color: tok('--data-1'), itemStyle: { borderRadius: [4, 4, 0, 0] },
        data: rows.map(function (r) { return r.rev; }) },
      { name: 'Investimento', type: 'line', color: tok('--data-2'), symbol: 'circle', symbolSize: 8, z: 3,
        lineStyle: { width: 2 }, itemStyle: { borderColor: tok('--surface-solid'), borderWidth: 2 },
        data: rows.map(function (r) { return r.inv; }) }
    ];
    return o;
  }

  function drawCharts(d, idx) {
    var L = state.line, c1 = tok('--data-1'), c2 = tok('--data-2');
    var bk = buckets(idx), labels = bk.map(function (b) { return b.label; });
    var per = function (arr) { return bk.map(function (b) { return App.sum(arr, b.idx); }); };
    // Receita Nova x Receita Líquida
    var o = tipBrl(brlAxis(base(labels)));
    o.series = [lineSeries('Receita Nova', per(d.kpi.receita_nova[L].actual), c1, true),
                lineSeries('Receita Líquida Nova', per(d.kpi.receita_liquida_nova[L].actual), c2, false)];
    mount('ch-rev', o);
    // Lucro Novo
    o = tipBrl(brlAxis(base(labels)));
    o.series = [lineSeries('Lucro Novo', per(d.kpi.lucro_novo[L].actual), c1, true)];
    mount('ch-profit', o);
    // Ticket médio: one small chart per line, each with its own scale; a day with no sale has no point
    lines().forEach(function (ln) {
      var p = d.parts.ticket[ln];
      var t = tipBrl(brlAxis(base(labels)));
      t.yAxis.scale = true;
      t.series = [lineSeries('Ticket médio ' + ln.toUpperCase(), bk.map(function (b) {
        var den = App.sum(p.den, b.idx); return den ? App.sum(p.num, b.idx) / den : null; }), ln === 'b2c' ? c1 : c2, true)];
      mount('ch-ticket-' + ln, t);
    });
    var stackOpt = productStack(d, idx);
    mount('ch-stack', stackOpt);
    stackInteractions(charts[charts.length - 1], stackOpt);
    mount('ch-invest', revenueInvest(d, idx));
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
    // Scatter: one point per paid channel per month of the range
    var paid = d.media.filter(function (m) { return lines().indexOf(m.line) >= 0 && App.sum(m.spend, App.window('ano')) > 0; });
    var palette = ['--data-1', '--data-2', '--data-3', '--data-4', '--data-5', '--data-6'];
    var months = byMonth(idx), series;
    if (L === 'total') {
      series = ['b2c', 'b2b'].map(function (ln, k) {
        return scatter(ln === 'b2c' ? 'E-commerce (pedidos)' : 'Comercial (contratos)', tok(palette[k]),
          paid.filter(function (m) { return m.line === ln; }), months);
      });
    } else {
      series = paid.map(function (m, k) { return scatter(chName(m.channel), tok(palette[k % 6]), [m], months); });
    }
    var so = base([]);
    so.tooltip = Object.assign(so.tooltip, { trigger: 'item', formatter: function (p) {
      return '<b>' + p.data[2] + '</b> · ' + p.data[3] + '<br>Investimento ' + F.brl(p.data[0]) + '<br>Vendas ' + F.int(p.data[1]); } });
    so.xAxis = { type: 'value', name: 'Investimento', nameLocation: 'middle', nameGap: 28, splitLine: { show: false },
      axisLabel: { color: tok('--ink-secondary'), formatter: brlFmt }, axisLine: { lineStyle: { color: tok('--separator') } } };
    so.yAxis = { type: L === 'total' ? 'log' : 'value', splitLine: { lineStyle: { color: tok('--separator') } }, axisLabel: { color: tok('--ink-secondary') } };
    so.grid = { left: 8, right: 24, top: L === 'total' ? 36 : 60, bottom: 32, containLabel: true };
    so.legend = legendTop();
    so.series = series;
    mount('ch-scatter', so);
  }
  function scatter(name, color, rows, months) {
    var pts = [];
    rows.forEach(function (m) {
      months.forEach(function (b) {
        var s = App.sum(m.spend, b.idx), v = App.sum(m.sales_new, b.idx) + App.sum(m.sales_repeat, b.idx);
        if (s > 0 && v > 0) pts.push([s, v, chName(m.channel), b.label]);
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
        formatter: function (n) { var p = data.filter(function (x) { return x.name === n; })[0]; return n + '  ' + (total ? F.pct(p.value / total) : '–'); } },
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
    var idx = idxNow(), L = state.line;
    var rn = sumKpi(d, 'receita_nova', L, idx), ln = sumKpi(d, 'lucro_novo', L, idx);
    var when = App.periodLabel(state.period, state.from, state.to);
    var step = idx.length <= DAILY_MAX ? 'por dia' : 'por mês';
    var seg = function (name, opts, cur) {
      return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
        return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
    };
    var tickets = lines().map(function (l) {
      return card(lines().length === 2 ? 'span-6 chart-card' : 'span-12 chart-card', 'Ticket médio ' + (l === 'b2c' ? 'B2C' : 'B2B'),
        (l === 'b2c' ? 'Receita Nova por pedido pago, ' : 'Valor total do contrato, ') + step, '<div class="echart" id="ch-ticket-' + l + '"></div>');
    }).join('');
    var legend2 = '<div class="legend caption-1 sec"><span><i class="sw" style="background:var(--data-1)"></i>Receita Nova</span><span><i class="sw" style="background:var(--data-2)"></i>Receita Líquida</span></div>';
    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">Vendas</h1>' +
        '<p class="body concl">' + LINE_NAME[L] + ', ' + when + ': <b>' + F.brl(rn.actual) + '</b> de Receita Nova (' + F.pct(rn.actual / rn.target, 0) +
        ' da meta) e <b>' + F.brl(ln.actual) + '</b> de Lucro Novo.</p></div>' +
        '<div class="tools">' + seg('line', [['total', 'Ambos'], ['b2c', 'E-commerce B2C'], ['b2b', 'Comercial B2B']], L) +
        seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano'], ['custom', 'Personalizado']], state.period) +
        App.dateRange(state.period === 'custom' ? App.rangeLabel(App.dayIso(App.span(state.period, state.from, state.to)[0]), App.dayIso(App.span(state.period, state.from, state.to)[1])) : 'Escolher datas', state.period === 'custom') + '</div></header>' +
      kpiTiles(d, idx) +
      '<section class="grid">' + highlights(d, idx) +
        '<h2 class="headline section-title">Ao longo do período · ' + when + '</h2>' +
        card('span-7 chart-card', 'Receita Nova e Receita Líquida', 'R$ ' + step + ' · ' + LINE_NAME[L], '<div class="echart" id="ch-rev"></div>', legend2) +
        card('span-5 chart-card', 'Lucro Novo', 'Margem de contribuição das vendas novas, R$ ' + step, '<div class="echart" id="ch-profit"></div>') +
        tickets +
        '<h2 class="headline section-title">Canais e produtos · ' + when + '</h2>' +
        card('span-6 list-card', 'Vendas por origem', L === 'b2b' ? 'Contratos assinados' : 'Pedidos pagos', '<div class="lt-bars">' + channelRows(d, idx, 'sales') + '</div>', splitLegend()) +
        card('span-6 list-card', 'Receita por origem', 'Receita Nova', '<div class="lt-bars">' + channelRows(d, idx, 'revenue') + '</div>', splitLegend()) +
        card('span-6 list-card', 'Clientes novos por origem', L === 'b2b' ? 'Lojas novas (contratos)' : 'Primeira compra de quem se cadastrou no período', '<div class="lt-bars">' + channelRows(d, idx, 'new') + '</div>') +
        card('span-6 chart-card chart-card--fill', 'Receita por produto', (L === 'b2b' ? 'Planos' : 'Todos os produtos, do maior para o menor · role para ver mais') + ' · cada cor é uma origem', '<div class="lt-chart-stage"><div class="echart" id="ch-stack"></div></div>') +
        card('span-6 chart-card chart-card--tall', 'Receita x investimento por origem', 'Só origens com investimento: mídia, feiras e a folha dos SDRs', '<div class="echart" id="ch-invest"></div>') +
        card('span-6 chart-card chart-card--tall', 'Investimento x vendas', 'Cada ponto é um canal pago em um mês' + (L === 'total' ? ' · vendas em escala logarítmica' : ''), '<div class="echart" id="ch-scatter"></div>') +
        card('span-6 chart-card', L === 'b2b' ? 'Contratos por plano' : 'Vendas por produto', L === 'b2b' ? 'Contratos assinados' : 'Unidades vendidas · 5 maiores e o resto', '<div class="echart" id="ch-products"></div>') +
        card('span-6 chart-card', 'Aprovadas, canceladas e estornadas', L === 'b2b' ? 'Contratos assinados no período' : 'Pedidos do período', '<div class="echart" id="ch-status"></div>') +
      '</section>' +
      '<p class="footnote foot">Retratos gerados por IA. Fotos dos produtos: site oficial da marca, uso ilustrativo. Período: ' + when +
      '. Metas e custos mensais entram proporcionais aos dias do recorte.</p>';
    App.seg(view, function (name, value) {
      if (name === 'period' && value === 'custom') { var s = App.span(state.period, state.from, state.to); state.from = App.dayIso(s[0]); state.to = App.dayIso(s[1]); }
      state[name] = value; render(view, d);
    });
    var s = App.span(state.period, state.from, state.to);
    App.bindDateRange(view, App.dayIso(s[0]), App.dayIso(s[1]), function (from, to) {
      state.period = 'custom'; state.from = from; state.to = to; render(view, d);
    });
    drawCharts(d, idx);
  }

  function resize() { charts.forEach(function (c) { c.resize(); }); }

  // The pieces the E-commerce tab reuses (step 3.4). It renders with its own filters: run() swaps them into this tab's
  // state for the duration of one synchronous call, so the Sales tab keeps its own choices.
  App.salesKit = {
    run: function (over, fn) {
      var keep = Object.assign({}, state);
      Object.assign(state, over);
      try { return fn(); } finally {
        Object.keys(over).forEach(function (k) { if (!(k in keep)) delete state[k]; });
        Object.assign(state, keep);
      }
    },
    kpiTiles: kpiTiles, highlights: highlights, channelRows: channelRows, splitLegend: splitLegend, drawCharts: drawCharts,
    card: card, tile: tile, base: base, legendTop: legendTop, lineSeries: lineSeries, brlAxis: brlAxis, tipBrl: tipBrl,
    brlFmt: brlFmt, buckets: buckets, byMonth: byMonth, donut: donut, chName: chName, CHANNELS: CHANNELS, DAILY_MAX: DAILY_MAX,
    mount: function (id, option) { var n = charts.length; mount(id, option); return charts.length > n ? charts[charts.length - 1] : null; },
    dispose: function () { charts.forEach(function (c) { c.dispose(); }); charts = []; },
    resize: resize
  };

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
