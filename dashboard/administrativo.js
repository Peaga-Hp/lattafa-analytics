/* Lattafa Analytics · Administrativo tab (step 3.6). Reads data/vendas.json (KPIs of the whole company, through
   App.salesKit) and data/admin.json (each cost per day split into its parts, the company areas, the acquisition DRE of
   each origin, the current liquidity per month and the headcount). Every cost chart opens into its parts on a click:
   the bars of lt-drill split into the categorical colours, the waterfall and the investment bars turn into stacks. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;
  var state = { period: 'ano', from: App.START, to: App.END };
  var K = null;
  var drill = { fall: null, invest: false };
  var LIQUIDITY_TARGET = 1.5;   // finance target for current assets over current liabilities

  var CAT = {
    impostos: ['Impostos', 'ph-bank'], cmv: ['Custo dos produtos', 'ph-package'], frete: ['Frete líquido', 'ph-truck'],
    marketing: ['Marketing e mídia', 'ph-megaphone'], folha: ['Folha de pagamento', 'ph-users-three']
  };
  var CAT_ORDER = ['impostos', 'cmv', 'frete', 'marketing', 'folha'];
  var PART = {
    b2c_edp: 'Eau de parfum', b2c_premium: 'Linha premium', b2c_decant: 'Decants', b2c_body: 'Body mist e spray', b2c_kit: 'Kits',
    b2b_essencial: 'Plano Essencial (B2B)', b2b_vitrine: 'Plano Vitrine (B2B)', b2b_premium: 'Plano Premium (B2B)',
    b2c_nacional: 'E-commerce, Brasil', b2c_internacional: 'E-commerce, exterior', b2b: 'Lojistas (B2B)'
  };
  var AREA = {
    commercial: ['Comercial', 'ph-handshake'], customer_service: ['Atendimento', 'ph-headset'], executive: ['Diretoria', 'ph-briefcase'],
    finance_admin: ['Financeiro e administrativo', 'ph-calculator'], marketing: ['Marketing', 'ph-megaphone'],
    operations: ['Operações e logística', 'ph-warehouse'], technology: ['Tecnologia', 'ph-cpu']
  };
  var KIND = { salario: 'Salários', comissao: 'Comissões', encargos: 'Encargos', midia: 'Mídia paga', feiras: 'Feiras e eventos', frete: 'Frete líquido' };
  var KIND_ORDER = ['salario', 'encargos', 'comissao', 'midia', 'feiras', 'frete'];
  var COLORS = ['--data-1', '--data-2', '--data-3', '--data-4', '--data-5', '--data-6'];

  function tok(n) { return App.css(n); }
  function sum(a, idx) { return App.sum(a, idx); }
  function add(list, idx) { return list.reduce(function (t, a) { return t + sum(a, idx); }, 0); }
  function partName(cat, key) {
    if (cat === 'marketing') return (K.CHANNELS[key] || [key])[0];
    if (cat === 'folha') return (AREA[key] || [key])[0];
    return PART[key] || key;
  }
  function ratio(v) { return v === null || !isFinite(v) ? '–' : v.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function pct(v, d) { return v === null || !isFinite(v) ? '–' : F.pct(v, d === undefined ? 1 : d); }

  // ---------------------------------------------------------------- colours that follow the part, not its rank
  // Each set of parts keeps one order for the whole year (by its yearly total), so a period never repaints a part.
  // Up to six parts take the six categorical colours; above that the first five keep theirs and the rest fold into
  // "Outros", in the tertiary ink (the legend still lists each one).
  var ALL = null;
  function palette(keys, yearly) {
    var order = keys.slice().sort(function (a, b) { return yearly(b) - yearly(a); }), map = {};
    var many = order.length > 6;
    order.forEach(function (k, n) { map[k] = many && n >= 5 ? null : COLORS[n]; });
    return map;
  }
  function colorsFor(a) {
    var map = { cat: {}, area: {} };
    Object.keys(a.costs).forEach(function (cat) {
      map.cat[cat] = palette(Object.keys(a.costs[cat]), function (k) { return sum(a.costs[cat][k], ALL); });
    });
    Object.keys(a.areas).forEach(function (ar) {
      var m = {};
      KIND_ORDER.forEach(function (k, n) { m[k] = COLORS[n]; });
      map.area[ar] = m;
    });
    return map;
  }

  // ---------------------------------------------------------------- totals of the period
  function totals(d, a, idx) {
    var t = { rev: sum(a.revenue, idx) }, tax = 0;
    CAT_ORDER.forEach(function (c) { t[c] = add(Object.keys(a.costs[c]).map(function (k) { return a.costs[c][k]; }), idx); });
    idx.forEach(function (i) { tax += a.revenue[i] * a.tax_rate[i]; });
    var kp = d.kpi;
    t.profit = sum(kp.lucro_mensal.total.actual, idx);
    t.profitT = sum(kp.lucro_mensal.total.target, idx);
    t.revT = sum(kp.receita_mensal.total.target, idx);
    t.netT = idx.reduce(function (s, i) { return s + kp.receita_mensal.total.target[i] * (1 - a.tax_rate[i]); }, 0);
    t.net = t.rev - t.impostos;
    t.costs = t.cmv + t.frete + t.marketing + t.folha;
    t.roi = t.costs ? t.profit / t.costs : null;
    t.roiT = t.netT - t.profitT ? t.profitT / (t.netT - t.profitT) : null;
    t.margin = t.rev ? t.profit / t.rev : null;
    t.marginT = t.revT ? t.profitT / t.revT : null;
    var months = [];
    idx.forEach(function (i) { var m = App.monthIndex(i); if (months.indexOf(m) < 0) months.push(m); });
    t.months = months;
    t.liq = a.liquidity[months[months.length - 1]];
    t.heads = months.reduce(function (s, m) { return s + a.headcount[m]; }, 0) / months.length;
    return t;
  }

  // ---------------------------------------------------------------- big numbers
  function kpi(label, value, att, goal) {
    return '<article class="lt-material lt-kpi"><span class="footnote sec">' + label + '</span>' +
      '<span class="lt-num num-l">' + value + '</span>' + App.status(att) + '<span class="caption-1 lt-kpi__goal">' + goal + '</span></article>';
  }
  function ref(label, value, note, goal) {
    return '<article class="lt-material lt-kpi"><span class="footnote sec">' + label + '</span>' +
      '<span class="lt-num num-l">' + value + '</span><span class="caption-1 lt-kpi__kind lt-kpi__kind--ref">' + note + '</span>' +
      '<span class="caption-1 lt-kpi__goal">' + goal + '</span></article>';
  }
  function kpiRows(d, a, idx, t) {
    var kp = d.kpi, out = '';
    var n = function (k) { return { v: sum(kp[k].total.actual, idx), t: sum(kp[k].total.target, idx) }; };
    var rn = n('receita_nova'), rl = n('receita_liquida_nova'), ln = n('lucro_novo');
    out += '<p class="footnote kpis-title">Aquisição · o que as vendas novas trouxeram</p><section class="kpis kpis--4">' +
      kpi('Receita Nova', F.brl(rn.v), rn.v / rn.t, 'meta ' + F.brl(rn.t)) +
      kpi('Receita Líquida Nova', F.brl(rl.v), rl.v / rl.t, 'meta ' + F.brl(rl.t)) +
      kpi('Lucro Novo', F.brl(ln.v), ln.v / ln.t, 'meta ' + F.brl(ln.t)) +
      kpi('Taxa de liquidez', ratio(t.liq.current_ratio), t.liq.current_ratio / LIQUIDITY_TARGET,
        'meta ' + ratio(LIQUIDITY_TARGET) + ' · ativo ÷ passivo circulante, fim de ' + App.MONTHS[t.months[t.months.length - 1]]) + '</section>';
    out += '<p class="footnote kpis-title">Operação · o que a empresa realizou no período</p><section class="kpis kpis--5">' +
      kpi('Receita real', F.brl(t.rev), t.rev / t.revT, 'meta ' + F.brl(t.revT)) +
      kpi('Receita líquida real', F.brl(t.net), t.net / t.netT, 'meta ' + F.brl(t.netT) + ' · sem impostos') +
      kpi('Margem real', pct(t.margin), t.marginT > 0 ? t.margin / t.marginT : null, 'meta ' + pct(t.marginT) + ' · lucro ÷ receita') +
      kpi('Lucro real', F.brl(t.profit), t.profitT > 0 ? t.profit / t.profitT : null, 'meta ' + F.brl(t.profitT) + ' · depois de toda a folha') +
      kpi('ROI real', pct(t.roi, 0), t.roiT > 0 && t.roi !== null ? t.roi / t.roiT : null, 'meta ' + pct(t.roiT, 0) + ' · lucro ÷ custos') + '</section>';
    // Audit: what administrative dashboards of retail and beauty usually add (order of magnitude references).
    var gross = t.net ? (t.net - t.cmv - t.frete) / t.net : null;
    var varCost = t.impostos + t.cmv + t.frete + t.marketing, mc = t.rev ? (t.rev - varCost) / t.rev : null;
    var be = mc > 0 ? t.folha / mc : null, safety = be !== null && t.rev ? (t.rev - be) / t.rev : null;
    var perHead = t.heads ? t.rev * 365 / idx.length / t.heads : null;
    out += '<p class="footnote kpis-title">Auditoria · indicadores que o mercado acompanha, com a referência do setor</p><section class="kpis kpis--4">' +
      ref('Margem bruta', pct(gross, 0), 'referência: 40% a 60% no varejo de perfumaria', 'receita líquida menos CMV e frete, sobre a receita líquida') +
      ref('Ponto de equilíbrio', be === null ? '–' : F.brl(be), 'margem de segurança ' + pct(safety, 0) + ' · saudável acima de 20%',
        'receita que paga a folha com a margem de contribuição de ' + pct(mc, 0)) +
      ref('Folha sobre receita', pct(t.rev ? t.folha / t.rev : null, 1), 'referência: 10% a 20% no varejo', F.brl(t.folha) + ' de folha, com encargos e comissões') +
      ref('Receita por funcionário', perHead === null ? '–' : F.brl(perHead), 'por ano · referência: R$ 0,5 a 1,5 mi no varejo',
        Math.round(t.heads).toLocaleString('pt-BR') + ' pessoas em média no período') + '</section>';
    return out;
  }

  // ---------------------------------------------------------------- lt-drill rows (cost categories, company areas)
  function drillRows(items, unit) {
    var max = Math.max.apply(null, items.map(function (r) { return r.value; }).concat([1]));
    return '<div class="lt-drill">' + items.map(function (r) {
      var colored = r.parts.filter(function (p) { return p.color; }), folded = r.parts.filter(function (p) { return !p.color; });
      var segs = colored.map(function (p) { return { v: p.value, c: 'var(' + p.color + ')' }; });
      if (folded.length) segs.push({ v: folded.reduce(function (s, p) { return s + p.value; }, 0), c: 'var(--ink-tertiary)' });
      var whole = segs.reduce(function (s, x) { return s + Math.max(0, x.v); }, 0) || 1;
      return '<div class="lt-drill__item" data-key="' + r.key + '"><button type="button" class="lt-drill__row" aria-expanded="false">' +
        '<span class="lt-logo-tile"><i class="ph ' + r.icon + '"></i></span><span class="subhead lt-drill__name">' + r.name + '</span>' +
        '<span class="lt-drill__lane"><span class="lt-drill__bar" style="--w:' + Math.max(1.5, r.value / max * 100).toFixed(2) + '%">' +
        segs.map(function (x, k) { return '<span style="--c:' + x.c + ';--k:' + k + ';width:' + (Math.max(0, x.v) / whole * 100).toFixed(3) + '%"></span>'; }).join('') +
        '</span></span><span class="lt-num num-m lt-drill__val">' + F.brl(r.value) + '</span>' +
        '<span class="caption-1 sec lt-drill__share">' + pct(r.share, 1) + '</span><i class="ph ph-caret-right lt-drill__chev"></i></button>' +
        '<div class="lt-drill__detail"><div><div class="lt-drill__parts">' + r.parts.map(function (p) {
          return '<div class="lt-drill__part caption-1"><i class="sw" style="background:var(' + (p.color || '--ink-tertiary') + ')"></i><span>' + p.name + '</span>' +
            '<span class="lt-num">' + F.brl(p.value) + '</span><span class="sec">' + pct(r.value ? p.value / r.value : null, 0) + '</span></div>';
        }).join('') + '</div></div></div></div>';
    }).join('') + '</div><p class="caption-1 sec drill-unit">' + unit + '</p>';
  }
  function costItems(a, idx, t, colors) {
    return CAT_ORDER.map(function (cat) {
      var parts = Object.keys(a.costs[cat]).map(function (k) {
        return { key: k, name: partName(cat, k), value: sum(a.costs[cat][k], idx), color: colors.cat[cat][k] };
      }).filter(function (p) { return Math.abs(p.value) >= 1; });
      parts.sort(function (x, y) { return (x.color ? COLORS.indexOf(x.color) : 99) - (y.color ? COLORS.indexOf(y.color) : 99) || y.value - x.value; });
      return { key: cat, name: CAT[cat][0], icon: CAT[cat][1], value: t[cat], share: t.rev ? t[cat] / t.rev : null, parts: parts };
    }).sort(function (x, y) { return y.value - x.value; });
  }
  function areaItems(a, idx, colors) {
    var items = Object.keys(a.areas).map(function (ar) {
      var parts = KIND_ORDER.filter(function (k) { return a.areas[ar][k]; }).map(function (k) {
        return { key: k, name: KIND[k], value: sum(a.areas[ar][k], idx), color: colors.area[ar][k] };
      }).filter(function (p) { return Math.abs(p.value) >= 1; });
      return { key: ar, name: (AREA[ar] || [ar])[0], icon: (AREA[ar] || [0, 'ph-circle'])[1], value: parts.reduce(function (s, p) { return s + p.value; }, 0), parts: parts };
    });
    var all = items.reduce(function (s, r) { return s + r.value; }, 0);
    items.forEach(function (r) { r.share = all ? r.value / all : null; });
    return items.sort(function (x, y) { return y.value - x.value; });
  }
  function bindDrill(root) {
    root.querySelectorAll('.lt-drill').forEach(function (list) {
      list.addEventListener('click', function (ev) {
        var row = ev.target.closest('.lt-drill__row');
        if (!row) return;
        var item = row.parentNode, open = !item.classList.contains('is-open');
        list.querySelectorAll('.lt-drill__item.is-open').forEach(function (x) {
          x.classList.remove('is-open'); x.querySelector('.lt-drill__row').setAttribute('aria-expanded', 'false');
        });
        if (open) { item.classList.add('is-open'); row.setAttribute('aria-expanded', 'true'); }
      });
    });
  }

  // ---------------------------------------------------------------- waterfall: revenue down to Lucro real
  // A custom series draws each step as a [low, high] rectangle, so a step can cross zero and can split into its parts
  // (a click on a cost step stacks its parts inside the same span).
  function fallOption(a, idx, t, colors) {
    var cats = ['Receita'].concat(CAT_ORDER.map(function (c) { return CAT[c][0].replace(' (CMV)', ''); })).concat(['Lucro real']);
    var items = [], level = t.rev, ink2 = tok('--ink-secondary');
    items.push({ x: 0, lo: 0, hi: t.rev, color: tok('--data-2'), name: 'Receita real', value: t.rev, label: true });
    CAT_ORDER.forEach(function (cat, n) {
      var top = level, bottom = level - t[cat];
      if (drill.fall === cat) {
        var parts = costItems(a, idx, t, colors).filter(function (r) { return r.key === cat; })[0].parts, at = top;
        parts.forEach(function (p) {
          items.push({ x: n + 1, lo: at - p.value, hi: at, color: tok(p.color || '--ink-tertiary'), name: p.name, value: p.value, part: true, cat: cat });
          at -= p.value;
        });
        items[items.length - 1].label = true; items[items.length - 1].labelValue = t[cat];
      } else {
        items.push({ x: n + 1, lo: bottom, hi: top, color: tok('--data-1'), name: CAT[cat][0], value: t[cat], cat: cat, label: true });
      }
      level = bottom;
    });
    items.push({ x: cats.length - 1, lo: Math.min(0, t.profit), hi: Math.max(0, t.profit), color: tok('--data-2'), name: 'Lucro real', value: t.profit, label: true, end: true });
    var o = K.base(cats);
    K.brlAxis(o);
    o.xAxis.boundaryGap = true;
    o.grid.top = 30;
    o.tooltip = Object.assign(o.tooltip, { trigger: 'item', formatter: function (p) {
      var it = items[p.dataIndex], s = it.part ? CAT[it.cat][0] + ' · ' : '';
      return s + '<b>' + it.name + '</b><br>' + (it.cat ? '− ' : '') + F.brl(it.value) + (t.rev ? ' · ' + pct(it.value / t.rev, 1) + ' da receita' : '') +
        (it.cat && !it.part ? '<br><span style="opacity:.7">clique para abrir</span>' : '') + (it.part ? '<br><span style="opacity:.7">clique para fechar</span>' : '');
    } });
    o.series = [{
      type: 'custom', id: 'fall', data: items.map(function (it) { return [it.x, it.lo, it.hi]; }),
      encode: { x: 0, y: [1, 2] }, cursor: 'pointer',
      renderItem: function (params, api) {
        var it = items[params.dataIndex], w = api.size([1, 0])[0] * 0.56;
        var p1 = api.coord([api.value(0), api.value(2)]), p2 = api.coord([api.value(0), api.value(1)]);
        var y = Math.min(p1[1], p2[1]), h = Math.max(1, Math.abs(p2[1] - p1[1]));
        if (it.part) { y += 1; h = Math.max(1, h - 2); }
        var kids = [{ type: 'rect', shape: { x: p1[0] - w / 2, y: y, width: w, height: h, r: it.part ? 3 : 6 }, style: { fill: it.color } }];
        if (it.label) {
          var lv = it.labelValue !== undefined ? it.labelValue : it.value;
          var top = it.end && t.profit < 0 ? Math.max(p1[1], p2[1]) + 16 : (it.part ? api.coord([api.value(0), it.hi + (it.labelValue - it.value) * 0])[1] : y) - 6;
          if (it.part) top = api.coord([api.value(0), items.filter(function (x) { return x.cat === it.cat; })[0].hi])[1] - 6;
          kids.push({ type: 'text', style: { text: (it.cat ? '−' : '') + F.brl(lv), x: p1[0], y: top, textAlign: 'center', textVerticalAlign: 'bottom',
            fill: ink2, font: '500 12px ' + tok('--font-text') } });
        }
        return { type: 'group', children: kids };
      },
      animationDurationUpdate: 520, animationEasingUpdate: 'cubicOut'
    }];
    return { option: o, items: items };
  }

  // ---------------------------------------------------------------- investments and the return (Lucro real)
  function investOption(a, idx, d) {
    var bk = K.buckets(idx), channels = Object.keys(a.costs.marketing);
    var parts = channels.map(function (ch) { return { key: ch, name: partName('marketing', ch), series: a.costs.marketing[ch] }; });
    parts.push({ key: 'team', name: 'Time comercial', series: a.areas.commercial ? Object.keys(a.areas.commercial).filter(function (k) {
      return ['salario', 'comissao', 'encargos'].indexOf(k) >= 0; }).map(function (k) { return a.areas.commercial[k]; }) : [] });
    var val = function (p, b) { return Array.isArray(p.series[0]) ? add(p.series, b.idx) : sum(p.series, b.idx); };
    var order = parts.slice().sort(function (x, y) { return val(y, { idx: ALL }) - val(x, { idx: ALL }); });
    var shown = order.slice(0, 5), rest = order.slice(5);
    var o = K.base(bk.map(function (b) { return b.label; }));
    K.brlAxis(o); K.tipBrl(o);
    o.xAxis.boundaryGap = true;
    o.legend = Object.assign(K.legendTop(), { data: (drill.invest ? shown.map(function (p) { return p.name; }).concat(rest.length ? ['Outros'] : []) : ['Investimento']).concat(['Lucro real']) });
    o.grid.top = 36;
    var bars;
    if (drill.invest) {
      bars = shown.map(function (p, n) {
        return { name: p.name, type: 'bar', stack: 'inv', barMaxWidth: 30, color: tok(COLORS[n]), itemStyle: { borderColor: tok('--surface-solid'), borderWidth: 1, borderRadius: 3 },
          data: bk.map(function (b) { return val(p, b); }) };
      });
      if (rest.length) bars.push({ name: 'Outros', type: 'bar', stack: 'inv', barMaxWidth: 30, color: tok('--ink-tertiary'), itemStyle: { borderColor: tok('--surface-solid'), borderWidth: 1, borderRadius: 3 },
        data: bk.map(function (b) { return rest.reduce(function (s, p) { return s + val(p, b); }, 0); }) });
    } else {
      bars = [{ name: 'Investimento', type: 'bar', stack: 'inv', barMaxWidth: 30, color: tok('--data-1'), itemStyle: { borderRadius: [6, 6, 0, 0] },
        data: bk.map(function (b) { return parts.reduce(function (s, p) { return s + val(p, b); }, 0); }) }];
    }
    bars.forEach(function (s) { s.cursor = 'pointer'; s.universalTransition = true; });
    var line = K.lineSeries('Lucro real', bk.map(function (b) { return sum(d.kpi.lucro_mensal.total.actual, b.idx); }), tok('--data-2'));
    line.showSymbol = true; line.z = 5;
    o.series = bars.concat([line]);
    o.animationDurationUpdate = 520;
    return o;
  }

  // ---------------------------------------------------------------- ROI real by origin, with the profit below
  // Two panels on one category axis (never two scales on one panel): ROI on top, profit (R$) underneath.
  function roiOption(a, idx) {
    var rows = a.origins.map(function (o) {
      var inv = sum(o.invest, idx), cost = sum(o.cost, idx), pr = sum(o.profit, idx);
      return { name: (K.CHANNELS[o.channel] || [o.channel])[0] + (o.line === 'b2b' && o.channel === 'google_search_b2b' ? '' : ''), line: o.line, inv: inv, profit: pr, roi: cost ? pr / cost : null };
    }).filter(function (r) { return r.inv > 0 && r.roi !== null; }).sort(function (x, y) { return y.roi - x.roi; });
    var names = rows.map(function (r) { return r.name; }), ink2 = tok('--ink-secondary'), sep = tok('--separator');
    var axisX = function (n, show) {
      return { type: 'category', gridIndex: n, data: names, axisLine: { show: false }, axisTick: { show: false },
        axisLabel: { show: show, color: ink2, fontSize: 11, interval: 0, width: 92, overflow: 'break', lineHeight: 13 } };
    };
    var axisY = function (n, fmt) { return { type: 'value', gridIndex: n, splitNumber: 3, splitLine: { lineStyle: { color: sep } }, axisLabel: { color: ink2, fontSize: 12, formatter: fmt } }; };
    var o = K.base(names);
    delete o.xAxis; delete o.yAxis;
    o.grid = [{ left: 8, right: 16, top: 46, height: '32%', containLabel: true }, { left: 8, right: 16, top: '62%', bottom: 4, containLabel: true }];
    o.xAxis = [axisX(0, false), axisX(1, true)];
    o.yAxis = [axisY(0, function (v) { return F.pct(v, 0); }), axisY(1, K.brlFmt)];
    o.axisPointer = { link: [{ xAxisIndex: 'all' }] };
    o.tooltip.formatter = function (ps) {
      var r = rows[ps[0].dataIndex];
      return '<b>' + r.name + '</b> · ' + (r.line === 'b2b' ? 'Comercial' : 'E-commerce') + '<br>ROI real ' + pct(r.roi, 0) + '<br>Lucro ' + F.brl(r.profit) + '<br>Investimento ' + F.brl(r.inv);
    };
    o.title = [{ text: 'ROI real', left: 0, top: 0, textStyle: { color: ink2, fontSize: 12, fontWeight: 500 } },
               { text: 'Lucro da origem (R$)', left: 0, top: '54%', textStyle: { color: ink2, fontSize: 12, fontWeight: 500 } }];
    o.series = [
      { name: 'ROI real', type: 'bar', xAxisIndex: 0, yAxisIndex: 0, barMaxWidth: 26, color: tok('--data-1'), itemStyle: { borderRadius: 5 },
        label: { show: true, position: 'top', color: ink2, fontSize: 11, formatter: function (p) { return F.pct(p.value, 0); } },
        data: rows.map(function (r) { return r.roi; }) },
      Object.assign(K.lineSeries('Lucro', rows.map(function (r) { return r.profit; }), tok('--data-2')), { xAxisIndex: 1, yAxisIndex: 1, smooth: false, showSymbol: true, symbolSize: 8 })
    ];
    return { option: o, count: rows.length };
  }

  // ---------------------------------------------------------------- Lucro real and the liquidity over time
  function profitOption(d, idx) {
    var bk = K.buckets(idx), kp = d.kpi.lucro_mensal.total;
    var o = K.base(bk.map(function (b) { return b.label; }));
    K.brlAxis(o); K.tipBrl(o);
    o.legend = Object.assign(K.legendTop(), { data: ['Lucro real', 'Meta'] });
    var act = K.lineSeries('Lucro real', bk.map(function (b) { return sum(kp.actual, b.idx); }), tok('--data-2'), true);
    act.markLine = { symbol: 'none', silent: true, label: { show: false }, lineStyle: { color: tok('--ink-tertiary'), type: 'solid', width: 1 }, data: [{ yAxis: 0 }] };
    var tg = K.lineSeries('Meta', bk.map(function (b) { return sum(kp.target, b.idx); }), tok('--ink-tertiary'));
    tg.lineStyle.type = 'dashed'; tg.lineStyle.width = 2;
    o.series = [act, tg];
    return o;
  }
  function liquidityOption(a, t) {
    // A balance is a point in time: the line always shows the twelve months, and the months of the period are shaded.
    var list = a.liquidity, labels = list.map(function (x, m) { return App.MONTHS[m]; });
    var o = K.base(labels);
    o.xAxis.boundaryGap = true;
    o.yAxis.axisLabel.formatter = function (v) { return ratio(v); };
    o.yAxis.min = function (v) { return Math.min(0.8, Math.floor(v.min * 10) / 10); };
    o.tooltip.formatter = function (ps) {
      var x = list[ps[0].dataIndex];
      return '<b>' + ps[0].name + '</b> · liquidez ' + ratio(x.current_ratio) + '<br>Ativo circulante ' + F.brl(x.current_assets) +
        '<br><span style="opacity:.7">caixa ' + F.brl(x.cash) + ' · a receber ' + F.brl(x.receivables) + ' · estoque ' + F.brl(x.stock) + '</span>' +
        '<br>Passivo circulante ' + F.brl(x.current_liabilities) +
        '<br><span style="opacity:.7">fornecedores ' + F.brl(x.suppliers) + ' · impostos ' + F.brl(x.taxes_payable) + ' · folha ' + F.brl(x.payroll_payable) +
        '<br>mídia e frete ' + F.brl(x.other_payables) + ' · empréstimo ' + F.brl(x.loans) + '</span>';
    };
    var s = K.lineSeries('Liquidez corrente', list.map(function (x) { return x.current_ratio; }), tok('--data-4'), true);
    s.showSymbol = true;
    if (t.months.length < list.length) s.markArea = { silent: true, itemStyle: { color: tok('--data-4') + '1f' },
      data: [[{ xAxis: labels[t.months[0]] }, { xAxis: labels[t.months[t.months.length - 1]] }]] };
    s.markLine = { symbol: 'none', silent: true, lineStyle: { color: tok('--ink-tertiary'), type: 'dashed', width: 1.5 },
      label: { color: tok('--ink-secondary'), fontSize: 11, formatter: 'meta ' + ratio(LIQUIDITY_TARGET), position: 'insideEndTop' }, data: [{ yAxis: LIQUIDITY_TARGET }] };
    o.series = [s];
    return o;
  }

  // ---------------------------------------------------------------- page
  function seg(name, opts, cur) {
    return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
      return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
  }
  function backChip(id, label, show) {
    return '<button type="button" class="lt-date-range__btn lt-glass drill-back" id="' + id + '"' + (show ? '' : ' hidden') + '><i class="ph ph-arrow-counter-clockwise"></i><span>' + label + '</span></button>';
  }
  function render(view, d, a) {
    K.dispose();
    var idx = App.window(state.period, state.from, state.to), span = App.span(state.period, state.from, state.to);
    var when = App.periodLabel(state.period, state.from, state.to), step = idx.length <= K.DAILY_MAX ? 'por dia' : 'por mês';
    var t = totals(d, a, idx), colors = colorsFor(a);
    var C = K.card;
    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">Administrativo</h1>' +
        '<p class="body concl">' + when + ': <b>' + F.brl(t.profit) + '</b> de Lucro real (' + pct(t.profitT > 0 ? t.profit / t.profitT : null, 0) + ' da meta) sobre ' +
        F.brl(t.rev) + ' de receita, margem de ' + pct(t.margin) + ' e liquidez de ' + ratio(t.liq.current_ratio) + '.</p></div>' +
        '<div class="tools">' + seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano'], ['custom', 'Personalizado']], state.period) +
        App.dateRange(state.period === 'custom' ? App.rangeLabel(App.dayIso(span[0]), App.dayIso(span[1])) : 'Escolher datas', state.period === 'custom') + '</div></header>' +
      kpiRows(d, a, idx, t) +
      '<section class="grid">' +
        '<h2 class="headline section-title">Para onde vai a receita · ' + when + '</h2>' +
        C('span-12 chart-card chart-card--tall', 'Da receita ao Lucro real', 'Cascata da arrecadação menos os gastos · clique num gasto para abrir as suas partes',
          '<div class="echart" id="ch-fall"></div><div class="legend caption-1 sec" id="fall-legend"></div>', backChip('fall-back', 'Fechar', drill.fall)) +
        C('span-6 list-card', 'Principais gastos', 'Cada gasto e o quanto pesa na receita · clique para abrir as partes', drillRows(costItems(a, idx, t, colors), 'Percentual sobre a receita real do período.')) +
        C('span-6 list-card', 'Despesas por área da empresa', 'Folha, mídia, feiras e frete de cada área · clique para abrir', drillRows(areaItems(a, idx, colors), 'Percentual sobre as despesas das áreas. Impostos e CMV não são despesa de área.')) +
        '<h2 class="headline section-title">Investimento e retorno · ' + when + '</h2>' +
        C('span-12 chart-card chart-card--tall', 'Investimentos e o Lucro real', 'Mídia, feiras e o time comercial, R$ ' + step + ' · a linha é o retorno, o Lucro real · clique numa barra para abrir por investimento',
          '<div class="echart" id="ch-invest"></div>', backChip('invest-back', 'Juntar', drill.invest)) +
        C('span-12 chart-card chart-card--tall', 'ROI real por origem', 'Lucro de cada origem sobre o que ela custou (mídia, time comercial, produto e frete), no regime de aquisição · só origens com investimento',
          '<div class="echart" id="ch-roi"></div>') +
        '<h2 class="headline section-title">Lucro e liquidez · ' + when + '</h2>' +
        C('span-7 chart-card', 'Lucro real ao longo do tempo', 'Receita menos todos os gastos, R$ ' + step, '<div class="echart" id="ch-profit"></div>') +
        C('span-5 chart-card', 'Liquidez corrente', 'Ativo circulante ÷ passivo circulante no fim de cada mês · em destaque, o período', '<div class="echart" id="ch-liq"></div>') +
      '</section>' +
      '<p class="footnote foot">Lucro real é o lucro operacional: a receita menos impostos, CMV, frete, marketing e toda a folha. Os impostos seguem uma alíquota única, ' +
      'repartida entre os tributos por uma premissa. A liquidez é montada a partir dos fluxos (caixa inicial mais o lucro acumulado, recebíveis de cartão e B2B, estoque; ' +
      'fornecedores, impostos, folha, mídia e frete do mês e um empréstimo de curto prazo). Referências de auditoria: ordem de grandeza do setor. Período: ' + when + '.</p>';

    App.seg(view, function (name, value) {
      if (name === 'period' && value === 'custom') { var s = App.span(state.period, state.from, state.to); state.from = App.dayIso(s[0]); state.to = App.dayIso(s[1]); }
      state[name] = value; render(view, d, a);
    });
    App.bindDateRange(view, App.dayIso(span[0]), App.dayIso(span[1]), function (from, to) {
      state.period = 'custom'; state.from = from; state.to = to; render(view, d, a);
    });
    bindDrill(view);
    requestAnimationFrame(function () { requestAnimationFrame(function () { view.querySelectorAll('.lt-drill').forEach(function (l) { l.classList.add('is-grown'); }); }); });

    // waterfall: a click on a cost step opens it; a click on one of its parts (or Fechar) closes it
    var fall = K.mount('ch-fall', fallOption(a, idx, t, colors).option);
    var fallBack = view.querySelector('#fall-back'), fallLegend = view.querySelector('#fall-legend');
    function redrawFall() {
      var f = fallOption(a, idx, t, colors);
      if (fall) fall.setOption(f.option, { replaceMerge: ['series'] });
      fallBack.hidden = !drill.fall;
      fallLegend.innerHTML = drill.fall ? f.items.filter(function (it) { return it.part; }).map(function (it) {
        return '<span><i class="sw" style="background:' + it.color + '"></i>' + it.name + ' · ' + F.brl(it.value) + '</span>'; }).join('') : '';
      if (fall) fall.resize();
      return f;
    }
    var fallState = redrawFall();
    if (fall) fall.on('click', function (p) {
      var it = fallState.items[p.dataIndex];
      if (!it || !it.cat) return;
      drill.fall = it.part ? null : it.cat;
      fallState = redrawFall();
    });
    fallBack.addEventListener('click', function () { drill.fall = null; fallState = redrawFall(); });

    // investments: a click on a bar stacks every bar by investment; Juntar (or a click on a stacked bar) joins them
    var inv = K.mount('ch-invest', investOption(a, idx, d)), invBack = view.querySelector('#invest-back');
    function redrawInvest() { if (inv) inv.setOption(investOption(a, idx, d), { replaceMerge: ['series', 'legend'] }); invBack.hidden = !drill.invest; }
    if (inv) inv.on('click', function (p) { if (p.seriesType !== 'bar') return; drill.invest = !drill.invest; redrawInvest(); });
    invBack.addEventListener('click', function () { drill.invest = false; redrawInvest(); });

    K.mount('ch-roi', roiOption(a, idx).option);
    K.mount('ch-profit', profitOption(d, idx));
    K.mount('ch-liq', liquidityOption(a, t));
  }

  App.pages.administrativo = function (view) {
    K = App.salesKit;
    Promise.all([App.load('vendas'), App.load('admin')]).then(function (r) {
      ALL = r[1].revenue.map(function (_, i) { return i; });
      render(view, r[0], r[1]);
      var onTheme = function () { render(view, r[0], r[1]); };
      window.addEventListener('resize', K.resize);
      window.addEventListener('lt-theme', onTheme);
      App.dispose = function () {
        K.dispose();
        window.removeEventListener('resize', K.resize);
        window.removeEventListener('lt-theme', onTheme);
      };
    });
  };
})();
