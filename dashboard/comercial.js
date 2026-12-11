/* Lattafa Analytics · Commercial tab (step 3.5). Reads data/vendas.json (the B2B line of the Sales tab, reused through
   App.salesKit) and data/comercial.json (B2B funnel per origin and campaign, closers per day). The closer list reuses the
   product list pieces of the E-commerce tab (lt-prodlist, lt-peek, lt-prodsheet); the origin picker is lt-menu. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;
  var state = { period: 'ano', from: App.START, to: App.END, origin: '' };
  var K = null, sheetChart = null;
  // Funnel steps and the conversion of each step from the one before, with a B2B reference (order of magnitude).
  var STEPS = [['clicks', 'Cliques', 'ph-cursor-click'], ['leads', 'Leads', 'ph-user-plus'], ['mqls', 'MQL', 'ph-funnel'],
               ['sals', 'SAL · reunião agendada', 'ph-calendar-check'], ['wins', 'Fechamento', 'ph-handshake']];
  var RATES = [null, ['Clique para lead', 0.05, 'marketing'], ['Lead para MQL', 0.35, 'marketing'], ['MQL para SAL', 0.40, 'SDR'], ['SAL para fechamento', 0.30, 'comercial']];

  function tok(n) { return App.css(n); }
  function sum(a, idx) { return App.sum(a, idx); }
  function campName(c) {
    return c.replace(/^b2b_(google_search|linkedin_ads|trade_shows)_/, '').replace(/_20\d\d$/, '').replace(/_/g, ' ')
      .replace(/^./, function (x) { return x.toUpperCase(); });
  }
  function rows(c) {   // funnel rows of the chosen origin: '' all, 'channel' one origin, 'channel|campaign' one campaign
    if (!state.origin) return c.funnel;
    var p = state.origin.split('|');
    return c.funnel.filter(function (f) { return f.origin === p[0] && (p.length === 1 || f.campaign === p[1]); });
  }
  function totals(list, idx) {
    var t = {};
    STEPS.forEach(function (s) { t[s[0]] = list.reduce(function (a, f) { return a + sum(f[s[0]], idx); }, 0); });
    // the click step only counts the origins with ads, and its rate only their leads
    t.adLeads = list.filter(function (f) { return f.clicks.some(Boolean); }).reduce(function (a, f) { return a + sum(f.leads, idx); }, 0);
    return t;
  }
  function rate(t, k) {
    if (k === 1) return t.clicks ? t.adLeads / t.clicks : null;
    var a = t[STEPS[k - 1][0]], b = t[STEPS[k][0]];
    return a ? b / a : null;
  }
  function pct(v) { return v === null ? '–' : F.pct(v, v < 0.1 ? 1 : 0); }

  // ---------------------------------------------------------------- conversion big numbers (lt-kpi--step)
  function rateTiles(c, idx) {
    var t = totals(c.funnel, idx);
    return '<section class="kpis kpis--4 kpis--steps">' + [1, 2, 3, 4].map(function (k) {
      var r = RATES[k], v = rate(t, k), from = k === 1 ? t.clicks : t[STEPS[k - 1][0]], to = k === 1 ? t.adLeads : t[STEPS[k][0]];
      return '<article class="lt-material lt-kpi lt-kpi--step">' + (k > 1 ? '<span class="lt-kpi__arrow" aria-hidden="true"><i class="ph ph-caret-right"></i></span>' : '') +
        '<span class="footnote sec">' + r[0] + '</span><span class="lt-num num-l">' + pct(v) + '</span>' +
        '<span class="caption-1 lt-kpi__kind lt-kpi__kind--' + r[2] + '">Taxa de conversão de ' + r[2] + '</span>' +
        '<span class="caption-1 lt-kpi__goal">' + F.int(to) + ' de ' + F.int(from) + (k === 1 ? ' cliques (Google e LinkedIn)' : '') + '</span></article>';
    }).join('') + '</section>';
  }

  // ---------------------------------------------------------------- meetings scheduled (SAL) over time
  function meetingsChart(c, idx) {
    var bk = K.buckets(idx);
    var v = bk.map(function (b) { return c.funnel.reduce(function (a, f) { return a + sum(f.sals, b.idx); }, 0); });
    var o = K.base(bk.map(function (b) { return b.label; }));
    o.yAxis.axisLabel.formatter = function (x) { return F.int(x); };
    o.tooltip.valueFormatter = function (x) { return F.int(x) + (x === 1 ? ' reunião' : ' reuniões'); };
    o.xAxis.boundaryGap = true;
    o.series = [{ name: 'Reuniões agendadas', type: 'bar', barMaxWidth: 28, color: tok('--data-1'), itemStyle: { borderRadius: [6, 6, 0, 0] },
      emphasis: { itemStyle: { color: tok('--rose-600') } }, data: v }];
    o.animationDuration = 700;
    return { option: o, total: v.reduce(function (a, x) { return a + x; }, 0) };
  }

  // ---------------------------------------------------------------- funnel (HTML lt-funnel) and the origin picker (lt-menu)
  function funnelHtml(c, idx) {
    var t = totals(rows(c), idx);
    var v = STEPS.map(function (s) { return t[s[0]]; });
    if (!v[1]) return '<p class="footnote sec empty">Nenhum lead desta origem no período.</p>';
    var noAds = !v[0], top = noAds ? v[1] : v[0], mixed = !noAds && t.adLeads < t.leads;
    var lo = Math.log10(Math.max(1, Math.min.apply(null, v.filter(Boolean)))), hi = Math.log10(top);
    var worst = -1, worstAtt = 1;
    for (var k = noAds ? 2 : 1; k < STEPS.length; k++) { var r = rate(t, k); if (r !== null && r / RATES[k][1] < worstAtt) { worstAtt = r / RATES[k][1]; worst = k; } }
    return '<div class="lt-funnel">' + STEPS.map(function (s, k) {
      if (k === 0 && noAds) return '<div class="lt-funnel__step is-off"><span class="lt-funnel__name"><i class="ph ' + s[2] + '"></i><span class="subhead">' + s[1] + '</span></span>' +
        '<span class="lt-funnel__lane caption-1 sec">Origem sem anúncio: o funil começa no lead</span><span></span><span></span></div>';
      var w = 22 + 78 * (hi > lo ? (Math.log10(Math.max(1, v[k])) - lo) / (hi - lo) : 1), gap = '';
      if (k && !(k === 1 && noAds)) {
        var rr = rate(t, k), att = rr / RATES[k][1], kind = att >= 1 ? 'good' : att >= 0.85 ? 'warn' : 'bad';
        gap = '<div class="lt-funnel__gap"><span class="lt-badge lt-badge--' + kind + '"><i class="ph-fill ph-arrow-down"></i>' + RATES[k][0] + ' ' + pct(rr) +
          '</span><span class="caption-1 sec">referência ' + pct(RATES[k][1]) + ' · ' + RATES[k][2] + '</span>' +
          (k === worst ? '<span class="lt-badge lt-badge--bad"><i class="ph-fill ph-lightning"></i>Ponto de atrito</span>' : '') + '</div>';
      }
      return gap + '<div class="lt-funnel__step' + (k === worst ? ' is-friction' : '') + '"><span class="lt-funnel__name"><i class="ph ' + s[2] + '"></i><span class="subhead">' + s[1] + '</span></span>' +
        '<span class="lt-funnel__lane"><span class="lt-funnel__bar" data-w="' + w.toFixed(1) + '"></span></span>' +
        '<span class="lt-num num-m">' + F.int(v[k]) + '</span><span class="caption-1 sec lt-funnel__share">' +
        (k === 0 ? (mixed ? 'só Google e LinkedIn' : 'topo') : k === 1 ? 'base' : F.pct(v[k] / v[1], v[k] / v[1] < 0.01 ? 2 : 1) + ' dos leads') + '</span></div>';
    }).join('') + '</div>';
  }
  function originLabel() {
    if (!state.origin) return 'Todas as origens';
    var p = state.origin.split('|');
    return p.length === 1 ? K.chName(p[0]) : campName(p[1]);
  }
  function originPicker() {
    return '<div class="lt-date-range lt-origin' + (state.origin ? ' is-on' : '') + '"><button type="button" class="lt-date-range__btn lt-glass" aria-haspopup="listbox" aria-expanded="false">' +
      '<i class="ph ph-funnel-simple"></i><span>' + originLabel() + '</span><i class="ph ph-caret-down"></i></button></div>';
  }
  function bindPicker(root, c, idx, onPick) {
    var host = root.querySelector('.lt-origin');
    if (!host) return;
    var btn = host.querySelector('button'), pop = null;
    var groups = {};
    c.funnel.forEach(function (f) {
      var g = groups[f.origin] || (groups[f.origin] = { leads: 0, camps: [] });
      var n = sum(f.leads, idx);
      g.leads += n;
      if (f.campaign) g.camps.push({ key: f.origin + '|' + f.campaign, name: campName(f.campaign), leads: n });
    });
    var all = Object.keys(groups).reduce(function (a, k) { return a + groups[k].leads; }, 0);
    function item(key, icon, name, n, sub) {
      return '<button type="button" role="option" class="lt-menu__item' + (sub ? ' lt-menu__item--sub' : '') + '" data-key="' + key + '" aria-selected="' + (state.origin === key) + '">' +
        (icon ? '<i class="ph ' + icon + '"></i>' : '<span class="lt-menu__dot"></span>') + '<span class="subhead">' + name + '</span><span class="caption-1 sec">' + F.int(n) + ' leads</span>' +
        '<i class="ph-fill ph-check-circle lt-menu__check"></i></button>';
    }
    function close() {
      if (!pop) return;
      pop.remove(); pop = null; host.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false');
      document.removeEventListener('mousedown', outside, true); document.removeEventListener('keydown', esc);
    }
    function outside(e) { if (!host.contains(e.target)) close(); }
    function esc(e) { if (e.key === 'Escape') { close(); btn.focus(); } }
    btn.addEventListener('click', function () {
      if (pop) return close();
      pop = document.createElement('div');
      pop.className = 'lt-menu lt-material--thick lt-scroll';
      pop.setAttribute('role', 'listbox'); pop.setAttribute('aria-label', 'Origem');
      pop.innerHTML = item('', 'ph-squares-four', 'Todas as origens', all) + '<div class="lt-menu__sep"></div>' +
        Object.keys(groups).sort(function (a, b) { return groups[b].leads - groups[a].leads; }).map(function (o) {
          var g = groups[o], ch = K.CHANNELS[o] || [o, 'ph-circle'];
          return item(o, ch[1], ch[0], g.leads) + g.camps.sort(function (a, b) { return b.leads - a.leads; })
            .map(function (k) { return item(k.key, null, k.name, k.leads, true); }).join('');
        }).join('');
      host.appendChild(pop); host.classList.add('is-open'); btn.setAttribute('aria-expanded', 'true');
      pop.addEventListener('click', function (e) {
        var it = e.target.closest('.lt-menu__item');
        if (!it) return;
        state.origin = it.getAttribute('data-key');
        close(); onPick();
      });
      document.addEventListener('mousedown', outside, true); document.addEventListener('keydown', esc);
    });
  }

  // ---------------------------------------------------------------- people lists (lt-prodlist rows with faces)
  // Closers: the bar is the revenue closed (LTV). SDRs: the bar is the meetings scheduled (SAL). Hover shows the
  // portrait (lt-peek); a click opens the person's sheet (lt-prodsheet), whose portrait flies from the row.
  function term(v) { return v === null ? '–' : (Math.round(v * 10) / 10).toLocaleString('pt-BR') + ' meses'; }
  var PEOPLE = {
    closer: {
      role: 'Closer',
      rows: function (c, idx) {
        return c.closers.map(function (s) {
          var n = sum(s.contracts, idx), deals = sum(s.deals, idx);
          return { s: s, contracts: n, deals: deals, ltv: sum(s.ltv, idx), mrr: sum(s.monthly, idx), term: n ? sum(s.term, idx) / n : null,
                   conv: deals ? n / deals : null, bar: sum(s.ltv, idx) };
        }).filter(function (r) { return r.contracts || r.deals; }).sort(function (a, b) { return b.bar - a.bar; });
      },
      value: function (r) { return F.brl(r.ltv); },
      peek: function (r) {
        return '<span class="lt-num">' + F.brl(r.ltv) + '</span><span class="caption-1 sec">' + F.int(r.contracts) + (r.contracts === 1 ? ' contrato' : ' contratos') +
          ' · conversão comercial ' + (r.conv === null ? '–' : F.pct(r.conv, 0)) + '</span>';
      },
      facts: function (r) {
        return [['Contratos fechados', F.int(r.contracts)], ['Receita LTV', F.brl(r.ltv)], ['Receita mensal gerada', F.brl(r.mrr)],
          ['Receita mensal média por contrato', r.contracts ? F.brl(r.mrr / r.contracts) : '–'], ['Tempo médio de contrato', term(r.term)],
          ['Conversão comercial · ' + F.int(r.deals) + ' negócios', r.conv === null ? '–' : F.pct(r.conv, 0)]];
      },
      chart: ['Contratos fechados no período', 'contracts', ' contrato', ' contratos']
    },
    sdr: {
      role: 'SDR',
      rows: function (c, idx) {
        return c.sdrs.map(function (s) {
          var mqls = sum(s.mqls, idx), sals = sum(s.sals, idx);
          return { s: s, leads: sum(s.leads, idx), mqls: mqls, sals: sals, wins: sum(s.wins, idx), conv: mqls ? sals / mqls : null, bar: sals };
        }).filter(function (r) { return r.leads || r.sals; }).sort(function (a, b) { return b.bar - a.bar; });
      },
      value: function (r) { return F.int(r.sals) + (r.sals === 1 ? ' reunião' : ' reuniões'); },
      peek: function (r) {
        return '<span class="lt-num">' + F.int(r.sals) + (r.sals === 1 ? ' reunião' : ' reuniões') + '</span><span class="caption-1 sec">de ' + F.int(r.mqls) +
          ' MQLs · conversão de SDR ' + (r.conv === null ? '–' : F.pct(r.conv, 0)) + '</span>';
      },
      facts: function (r) {
        return [['Reuniões marcadas', F.int(r.sals)], ['Leads recebidos', F.int(r.leads)], ['MQLs', F.int(r.mqls)],
          ['Conversão de SDR · MQL para SAL', r.conv === null ? '–' : F.pct(r.conv, 0)], ['Contratos dos seus leads', F.int(r.wins)],
          ['Reunião que vira contrato', r.sals ? F.pct(r.wins / r.sals, 0) : '–']];
      },
      chart: ['Reuniões marcadas no período', 'sals', ' reunião', ' reuniões']
    }
  };
  function face(r, big) {
    var id = ('0' + r.s.id).slice(-2);
    return r.s.photo ? '<img class="' + (big ? 'lt-prodsheet__ph' : 'lt-prodrow__ph') + '" src="img/sellers/seller-' + id + (big ? '@2x' : '') + '.webp" alt="' + (big ? 'Retrato de ' + r.s.name : '') + '" decoding="async">'
      : '<span class="' + (big ? 'lt-prodsheet__ph lt-peek__ph' : 'lt-prodrow__ph lt-prodrow__ph--none') + '"><i class="ph ph-user"></i></span>';
  }
  function personList(kind, list) {
    var P = PEOPLE[kind], max = Math.max.apply(null, list.map(function (r) { return r.bar; }).concat([1]));
    if (!list.length) return '<p class="footnote sec empty">Ninguém com movimento no período.</p>';
    return '<div class="lt-prodlist lt-prodlist--short"><div class="lt-prodlist__rows lt-scroll">' + list.map(function (r, k) {
      return '<button type="button" class="lt-prodrow lt-prodrow--person" data-id="' + r.s.id + '" style="--i:' + Math.min(k, 14) + '">' + face(r) +
        '<span class="subhead lt-prodrow__name">' + r.s.name + (r.s.left ? ' <span class="caption-2 sec">· desligado</span>' : '') + '</span>' +
        '<span class="lt-prodrow__lane"><span class="lt-prodrow__bar" style="--c:var(' + (kind === 'sdr' ? '--data-2' : '--data-1') + ');--w:' + Math.max(1.5, r.bar / max * 100).toFixed(2) + '%"></span></span>' +
        '<span class="lt-num lt-prodrow__val">' + P.value(r) + '</span></button>';
    }).join('') + '</div></div>';
  }
  function peekHtml(kind, r) {
    var id = ('0' + r.s.id).slice(-2);
    return (r.s.photo ? '<img src="img/sellers/seller-' + id + '@2x.webp" alt="">' : '<span class="lt-peek__ph"><i class="ph ph-user"></i></span>') +
      '<div class="lt-peek__body"><span class="headline">' + r.s.name + '</span><span class="caption-1 sec">' + PEOPLE[kind].role + (r.s.left ? ' · desligado' : '') + '</span>' +
      PEOPLE[kind].peek(r) + '</div>';
  }
  function closeSheet(now) {
    document.querySelectorAll('.lt-prodsheet').forEach(function (sh) {
      var done = function () { if (sheetChart && sheetChart.__sheet === sh) { sheetChart.dispose(); sheetChart = null; } sh.remove(); };
      if (now || !sh.animate) return done();
      sh.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.98) translateY(6px)' }], { duration: 200, easing: 'ease-in', fill: 'forwards' }).onfinish = done;
    });
  }
  function openSheet(kind, stage, btn, r, idx) {
    closeSheet(true);
    var P = PEOPLE[kind], facts = P.facts(r);
    var sh = document.createElement('div');
    sh.className = 'lt-prodsheet';
    sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-label', r.s.name);
    sh.innerHTML = face(r, true) +
      '<div class="lt-prodsheet__body"><div class="lt-prodsheet__head"><div><p class="title-2">' + r.s.name + '</p><p class="caption-1 sec">' + P.role + (r.s.left ? ' · desligado' : '') + '</p></div>' +
      '<button type="button" class="lt-date-range__btn lt-glass" data-close><i class="ph ph-x"></i><span>Fechar</span></button></div>' +
      '<dl class="lt-prodsheet__facts">' + facts.map(function (f) { return '<div><dt class="caption-1 sec">' + f[0] + '</dt><dd class="lt-num num-m">' + f[1] + '</dd></div>'; }).join('') + '</dl>' +
      '<div class="lt-prodsheet__chart"><span class="caption-1 sec">' + P.chart[0] + '</span><div class="echart"></div></div></div>';
    stage.appendChild(sh);
    sh.querySelector('[data-close]').addEventListener('click', function () { closeSheet(); });
    var ph = sh.querySelector('.lt-prodsheet__ph'), from = btn.querySelector('.lt-prodrow__ph');
    if (ph.animate && from && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      var a = from.getBoundingClientRect(), b = ph.getBoundingClientRect();
      ph.animate([{ transform: 'translate(' + (a.left - b.left) + 'px,' + (a.top - b.top) + 'px) scale(' + (a.width / b.width) + ')', borderRadius: '50%' }, { transform: 'none' }],
        { duration: 560, easing: 'cubic-bezier(0.32, 0.72, 0, 1)' });
      sh.animate([{ backgroundColor: 'transparent', boxShadow: 'none' }, {}], { duration: 360, easing: 'ease-out' });
      sh.querySelector('.lt-prodsheet__body').animate([{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay: 80, easing: 'cubic-bezier(0.32, 0.72, 0, 1)', fill: 'backwards' });
    }
    if (!window.echarts) return;
    var el = sh.querySelector('.echart'), bk = K.buckets(idx), key = P.chart[1];
    var o = K.base(bk.map(function (b) { return b.label; }));
    o.grid = { left: 8, right: 12, top: 12, bottom: 4, containLabel: true };
    o.xAxis.boundaryGap = true;
    o.yAxis.minInterval = 1;
    o.yAxis.splitNumber = 2;
    o.tooltip.valueFormatter = function (x) { return F.int(x) + (x === 1 ? P.chart[2] : P.chart[3]); };
    o.series = [{ name: P.chart[0], type: 'bar', barMaxWidth: 18, color: tok(kind === 'sdr' ? '--data-2' : '--data-1'), itemStyle: { borderRadius: [5, 5, 0, 0] },
      data: bk.map(function (b) { return sum(r.s[key], b.idx); }) }];
    setTimeout(function () {
      if (!el.isConnected) return;
      sheetChart = echarts.init(el, null, { renderer: 'svg' });
      sheetChart.__sheet = sh;
      sheetChart.setOption(o);
    }, 160);
  }
  function personInteractions(kind, stage, list, idx) {
    if (!stage || !list.length) return;
    var by = {};
    list.forEach(function (r) { by[r.s.id] = r; });
    var box = stage.querySelector('.lt-prodlist__rows'), raf = 0, cur = null;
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
      var r = by[btn.getAttribute('data-id')];
      if (!r || stage.querySelector('.lt-prodsheet')) return;
      if (cur !== btn) {
        cur = btn; peek.innerHTML = peekHtml(kind, r); peek.hidden = false;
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
      if (b) { hide(); openSheet(kind, stage, b, by[b.getAttribute('data-id')], idx); }
    });
  }

  function grow(root) {
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        root.querySelectorAll('.lt-funnel__bar').forEach(function (b) { b.style.width = b.getAttribute('data-w') + '%'; });
        root.querySelectorAll('.lt-prodlist').forEach(function (l) { l.classList.add('is-grown'); });
      });
    });
  }

  // ---------------------------------------------------------------- page
  function seg(name, opts, cur) {
    return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
      return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
  }
  function render(view, d, c) {
    K.dispose();
    closeSheet(true);
    var over = { line: 'b2b', period: state.period, from: state.from, to: state.to };
    var idx = App.window(state.period, state.from, state.to), span = App.span(state.period, state.from, state.to);
    var when = App.periodLabel(state.period, state.from, state.to), step = idx.length <= K.DAILY_MAX ? 'por dia' : 'por mês';
    var rn = d.kpi.receita_nova.b2b, rev = sum(rn.actual, idx), target = sum(rn.target, idx);
    var meet = meetingsChart(c, idx), closers = PEOPLE.closer.rows(c, idx), sdrs = PEOPLE.sdr.rows(c, idx), t = totals(c.funnel, idx);
    var legend2 = '<div class="legend caption-1 sec"><span><i class="sw" style="background:var(--data-1)"></i>Receita Nova</span><span><i class="sw" style="background:var(--data-2)"></i>Receita Líquida</span></div>';
    var C = K.card;
    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">Comercial</h1>' +
        '<p class="body concl">' + when + ': <b>' + F.brl(rev) + '</b> de Receita Nova (' + F.pct(rev < target ? Math.floor(rev / target * 100) / 100 : rev / target, 0) + ' da meta), ' +
        F.int(t.wins) + ' contratos fechados de ' + F.int(t.sals) + ' reuniões agendadas.</p></div>' +
        '<div class="tools">' + seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano'], ['custom', 'Personalizado']], state.period) +
        App.dateRange(state.period === 'custom' ? App.rangeLabel(App.dayIso(span[0]), App.dayIso(span[1])) : 'Escolher datas', state.period === 'custom') + '</div></header>' +
      K.run(over, function () { return K.kpiTiles(d, idx); }) +
      rateTiles(c, idx) +
      '<section class="grid">' +
        C('span-12 chart-card', 'Reuniões agendadas', 'SAL: leads aceitos pelo comercial com reunião marcada, ' + step + ' · ' + F.int(meet.total) + ' no período', '<div class="echart" id="ch-meetings"></div>') +
        K.run(over, function () { return K.highlights(d, idx); }) +
        '<h2 class="headline section-title">Funil e closers · ' + when + '</h2>' +
        C('span-6 list-card row-2', 'Funil comercial', 'Cliques dos anúncios, leads, MQL, SAL e fechamentos · barras em escala logarítmica · o ponto de atrito é o passo mais abaixo da referência',
          '<div id="com-funnel">' + funnelHtml(c, idx) + '</div>', originPicker()) +
        C('span-6 chart-card chart-card--people', 'Conversão comercial por closer', 'Receita fechada (LTV) de cada closer · passe o mouse para ver, clique para abrir',
          '<div class="lt-chart-stage" id="closers">' + personList('closer', closers) + '</div>') +
        C('span-6 chart-card chart-card--people', 'Reuniões marcadas por SDR', 'Reuniões agendadas (SAL) de cada SDR · passe o mouse para ver, clique para abrir',
          '<div class="lt-chart-stage" id="sdrs">' + personList('sdr', sdrs) + '</div>') +
        '<h2 class="headline section-title">Ao longo do período · ' + when + '</h2>' +
        C('span-7 chart-card', 'Receita Nova e Receita Líquida', 'R$ ' + step + ' · Comercial (B2B)', '<div class="echart" id="ch-rev"></div>', legend2) +
        C('span-5 chart-card', 'Lucro Novo', 'Margem de contribuição dos contratos novos, R$ ' + step, '<div class="echart" id="ch-profit"></div>') +
        C('span-12 chart-card', 'Ticket médio B2B', 'Valor total do contrato, ' + step, '<div class="echart" id="ch-ticket-b2b"></div>') +
        '<h2 class="headline section-title">Origens e planos · ' + when + '</h2>' +
        K.run(over, function () {
          return C('span-6 list-card', 'Vendas por origem', 'Contratos assinados', '<div class="lt-bars">' + K.channelRows(d, idx, 'sales') + '</div>') +
            C('span-6 list-card', 'Receita por origem', 'Receita Nova', '<div class="lt-bars">' + K.channelRows(d, idx, 'revenue') + '</div>') +
            C('span-6 list-card', 'Clientes novos por origem', 'Lojas novas (contratos)', '<div class="lt-bars">' + K.channelRows(d, idx, 'new') + '</div>');
        }) +
        C('span-6 chart-card chart-card--fill', 'Receita por plano', 'Planos · cada cor é uma origem', '<div class="lt-chart-stage"><div class="echart" id="ch-stack"></div></div>') +
        C('span-6 chart-card chart-card--tall', 'Receita x investimento por origem', 'Só origens com investimento: mídia, feiras e a folha dos SDRs', '<div class="echart" id="ch-invest"></div>') +
        C('span-6 chart-card chart-card--tall', 'Investimento x vendas', 'Cada ponto é um canal pago em um mês', '<div class="echart" id="ch-scatter"></div>') +
        C('span-6 chart-card', 'Contratos por plano', 'Contratos assinados', '<div class="echart" id="ch-products"></div>') +
        C('span-6 chart-card', 'Aprovadas, canceladas e estornadas', 'Contratos assinados no período', '<div class="echart" id="ch-status"></div>') +
      '</section>' +
      '<p class="footnote foot">SAL é o lead aceito pelo comercial, com a reunião com um closer agendada. Cliques só existem nas origens com anúncio (Google Search B2B e LinkedIn). ' +
      'Referências do funil: ordem de grandeza do B2B. Retratos gerados por IA. Período: ' + when + '.</p>';

    App.seg(view, function (name, value) {
      if (name === 'period' && value === 'custom') { var s = App.span(state.period, state.from, state.to); state.from = App.dayIso(s[0]); state.to = App.dayIso(s[1]); }
      state[name] = value; render(view, d, c);
    });
    App.bindDateRange(view, App.dayIso(span[0]), App.dayIso(span[1]), function (from, to) {
      state.period = 'custom'; state.from = from; state.to = to; render(view, d, c);
    });
    var repaint = function () {
      var box = document.getElementById('com-funnel'), host = view.querySelector('.lt-origin');
      box.innerHTML = funnelHtml(c, idx);
      host.outerHTML = originPicker();
      bindPicker(view, c, idx, repaint);
      grow(box);
    };
    bindPicker(view, c, idx, repaint);
    K.run(over, function () { K.drawCharts(d, idx); });
    K.mount('ch-meetings', meet.option);
    personInteractions('closer', view.querySelector('#closers'), closers, idx);
    personInteractions('sdr', view.querySelector('#sdrs'), sdrs, idx);
    grow(view);
  }

  App.pages.comercial = function (view) {
    K = App.salesKit;
    Promise.all([App.load('vendas'), App.load('comercial')]).then(function (r) {
      render(view, r[0], r[1]);
      var onTheme = function () { render(view, r[0], r[1]); };
      var onKey = function (ev) { if (ev.key === 'Escape') closeSheet(); };
      window.addEventListener('resize', K.resize);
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
