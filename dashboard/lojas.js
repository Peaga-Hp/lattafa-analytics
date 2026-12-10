/* Lattafa Analytics · Physical stores tab (step 3.3). Reads data/pdv.json (counter sales, stock and refunds per store
   and day) and the product names from data/vendas.json.
   The map is the stage: MapLibre GL on OpenFreeMap tiles (free, no key), stripped to a flat, generic map (land, water
   and borders only, low maximum zoom) so it stays light. The stores are drawn by the GPU as map layers, locked to the
   map while it moves: glossy circles sized by the chosen metric, or, after a loose click on the map, cylinders that
   rise from a low camera angle. A click on a store opens its panel with a corporate-style store in Three.js, rendered
   only when something changes. The replay walks the period with the values interpolated between days, so everything
   grows continuously; each sale sends a thin ripple around its store.
   Performance rules: one animation loop that runs only while something moves; prefix sums computed once per render;
   map data pushed at most 30 times a second, text 8 times, the ranking 3 times. Every color comes from the tokens. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;

  var MAPLIBRE = 'https://cdn.jsdelivr.net/npm/maplibre-gl@4.7.1/dist/maplibre-gl';
  var THREE_URL = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
  var STYLE = 'https://tiles.openfreemap.org/styles/positron';
  var SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export';
  var COUNTRY = { US: 'Estados Unidos', ES: 'Espanha', PT: 'Portugal', FR: 'França', DE: 'Alemanha', IT: 'Itália', IE: 'Irlanda' };
  var METRIC = { receita: 'Receita', vendas: 'Vendas' };
  var SPEEDS = [[1, '1 dia/s'], [7, '1 sem/s'], [30, '1 mês/s']];
  var PAD = { top: 120, bottom: 110, left: 48, right: 420 };
  var MAX_ZOOM = 6.5, BAR_R = 0.85, BAR_SIDES = 18, BAR_MAX_M = 3200000;
  var FRAME_MS = 33, TEXT_MS = 120, RANK_MS = 330, PULSE_MS = 900;
  var state = { metric: 'receita', region: 'todas', period: 'ano', from: App.START, to: App.END, store: null,
                bars: false, playing: false, cursor: null, speed: 7 };
  var map = null, stage = null, libs = null, ctx = null;
  var anim = { raf: 0, last: 0, paintAt: 0, textAt: 0, rankAt: 0, barsFrom: 0, barsTo: 0, barsT0: 0, k: 0 };
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------------------------------------------------------------- libraries, loaded once on the first visit
  function loadLibs() {
    if (libs) return libs;
    var css = document.createElement('link');
    css.rel = 'stylesheet'; css.href = MAPLIBRE + '.css';
    document.head.appendChild(css);
    var ml = new Promise(function (ok, fail) {
      var s = document.createElement('script');
      s.src = MAPLIBRE + '.js'; s.onload = ok; s.onerror = fail;
      document.head.appendChild(s);
    });
    libs = Promise.all([ml, import(THREE_URL)]).then(function (r) { return { three: r[1] }; });
    return libs;
  }

  // ---------------------------------------------------------------- numbers: prefix sums, read at a fractional day
  // c.rev[k] is the revenue of the first k days of the window, so any window up to day k costs one lookup, and a
  // fractional k (the replay between two days) is a linear blend of two lookups.
  function prep(s, idx) {
    var c = { rev: [0], ord: [0], ref: [0], sold: [0], inn: [0], stk: [s.stock_open[idx[0]] || 0], month: [] };
    idx.forEach(function (i, k) {
      c.rev.push(c.rev[k] + (s.revenue[i] || 0));
      c.ord.push(c.ord[k] + (s.orders[i] || 0));
      c.ref.push(c.ref[k] + (s.refunded[i] || 0));
      c.sold.push(c.sold[k] + (s.units_sold[i] || 0));
      c.inn.push(c.inn[k] + (s.units_in[i] || 0));
      c.stk.push(s.stock_close[i] || 0);
      c.month.push(App.monthIndex(i));
    });
    return c;
  }
  function at(arr, k) {
    var a = Math.floor(k), f = k - a;
    if (a >= arr.length - 1) return arr[arr.length - 1];
    return arr[a] + (arr[a + 1] - arr[a]) * f;
  }
  // Sell-out = units sold / (stock at the start + units received); refund rate = refunded / (paid + refunded);
  // remaining stock = closing stock of the day reached, with its cover in weeks of the window's sales pace.
  function figures(x, k) {
    var c = x.c, rev = at(c.rev, k), ord = at(c.ord, k), ref = at(c.ref, k), sold = at(c.sold, k), inn = at(c.inn, k);
    var stock = at(c.stk, k), weekly = k > 0 ? sold / k * 7 : 0, base = c.stk[0] + inn;
    return { revenue: rev, orders: ord, ticket: ord ? rev / ord : 0, stock: stock, cover: weekly ? stock / weekly : 0,
             sellout: base ? sold / base : 0, refund: ord + ref ? ref / (ord + ref) : 0, refunded: ref, sold: sold, base: base };
  }
  // Best seller of the months the window has reached so far (the units are monthly), cached per month.
  function topProduct(x, k) {
    var last = Math.max(0, Math.ceil(k) - 1), key = x.c.month[last];
    if (x.topKey === key) return x.top;
    var months = {}, best = null, bestUnits = 0;
    for (var j = 0; j <= last; j++) months[x.c.month[j]] = true;
    Object.keys(x.s.units).forEach(function (sku) {
      var u = 0;
      Object.keys(months).forEach(function (m) { u += x.s.units[sku][m] || 0; });
      if (u > bestUnits) { bestUnits = u; best = sku; }
    });
    x.topKey = key; x.top = { sku: best, units: bestUnits };
    return x.top;
  }
  function value(f) { return state.metric === 'receita' ? f.revenue : f.orders; }
  function inRegion(s) {
    if (state.region === 'brasil') return s.country === 'BR';
    if (state.region === 'exterior') return s.country !== 'BR';
    return true;
  }
  function place(s) { return s.country === 'BR' ? s.city + ' · ' + s.state : s.city + ' · ' + COUNTRY[s.country]; }
  function kNow() { return state.cursor == null ? ctx.n : state.cursor; }
  function byId(id) { for (var j = 0; j < ctx.list.length; j++) if (ctx.list[j].s.id === id) return ctx.list[j]; return null; }
  function network() {
    var t = { revenue: 0, orders: 0, stock: 0, sold: 0, base: 0, refunded: 0 };
    ctx.list.forEach(function (x) {
      var f = x.now;
      t.revenue += f.revenue; t.orders += f.orders; t.stock += f.stock; t.sold += f.sold; t.base += f.base; t.refunded += f.refunded;
    });
    t.sellout = t.base ? t.sold / t.base : 0;
    t.refund = t.orders + t.refunded ? t.refunded / (t.orders + t.refunded) : 0;
    return t;
  }
  function recompute() {
    var k = kNow();
    ctx.list.forEach(function (x) { x.now = figures(x, k); });
  }

  // ---------------------------------------------------------------- page
  function seg(name, opts, cur) {
    return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
      return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (String(o[0]) === String(cur)) + '">' + o[1] + '</button>'; }).join('') + '</div>';
  }
  function kpi(key, label) {
    return '<div class="lt-map__kpi lt-glass"><span class="caption-1">' + label + '</span><span class="lt-num" data-net="' + key + '"></span></div>';
  }

  function render(view, d, names) {
    disposeView();
    d.stores.forEach(function (s) {   // an older pdv.json has no stock series: show zero stock instead of failing
      ['stock_open', 'stock_close', 'units_in', 'units_sold', 'refunded'].forEach(function (k) { if (!s[k]) s[k] = s.orders.map(function () { return 0; }); });
    });
    var idx = App.window(state.period, state.from, state.to), span = App.span(state.period, state.from, state.to);
    var when = App.periodLabel(state.period, state.from, state.to);
    ctx = { view: view, d: d, names: names, idx: idx, n: idx.length, when: when, pulses: {}, sign: '',
            list: d.stores.filter(inRegion).map(function (s) { return { s: s, c: prep(s, idx), ring: barRing(s) }; }) };
    ctx.list.forEach(function (x) { x.end = figures(x, ctx.n); x.now = x.end; });
    ctx.list.sort(function (a, b) { return value(b.end) - value(a.end); });
    if (!state.store || !byId(state.store)) state.store = ctx.list.length ? ctx.list[0].s.id : null;
    if (state.cursor != null) recompute();
    var tot = network(), lead = ctx.list[0];

    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">Lojas físicas</h1>' +
        '<p class="body concl">' + ctx.list.length + ' pontos de venda, ' + when + ': <b>' + F.brl(tot.revenue) + '</b> em ' + F.int(tot.orders) +
        ' vendas no balcão, ' + F.pct(tot.sellout, 0) + ' de sell-out.' + (lead ? ' A maior é <b>' + lead.s.name + '</b>.' : '') + '</p></div>' +
        '<div class="tools">' + seg('metric', [['receita', 'Receita'], ['vendas', 'Vendas']], state.metric) +
        seg('region', [['todas', 'Todas'], ['brasil', 'Brasil'], ['exterior', 'Exterior']], state.region) +
        seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano'], ['custom', 'Personalizado']], state.period) +
        App.dateRange(state.period === 'custom' ? App.rangeLabel(App.dayIso(span[0]), App.dayIso(span[1])) : 'Escolher datas', state.period === 'custom') + '</div></header>' +
      '<section class="grid">' +
        '<article class="lt-map lt-map--stage span-12" id="pdv-stage-map"><div class="lt-map__canvas" id="pdv-map"></div>' +
          '<div class="lt-map__kpis">' + kpi('revenue', 'Receita') + kpi('orders', 'Vendas') + kpi('stock', 'Estoque restante') +
            kpi('sellout', 'Sell-out') + kpi('refund', 'Estorno') + '</div>' +
          '<div class="lt-map__hint"><span class="lt-badge lt-badge--rose" id="pdv-hint"></span></div>' +
          '<article class="lt-material lt-material--thick lt-store lt-map__panel" id="pdv-store"></article>' +
          '<div class="lt-replay lt-glass"><button type="button" class="lt-replay__play" id="pdv-play" aria-label="Reproduzir"><i class="ph-fill ph-play"></i></button>' +
            seg('speed', SPEEDS, state.speed) +
            '<input type="range" class="lt-replay__track" id="pdv-track" min="0" max="' + ctx.n + '" step="1" value="' + Math.round(kNow()) + '" aria-label="Dia do replay">' +
            '<span class="lt-replay__date" id="pdv-date"></span></div>' +
          '<div class="lt-map__tip" id="pdv-tip" hidden></div></article>' +
        '<h2 class="headline section-title">Ranking das lojas · ' + when + '</h2>' +
        '<article class="lt-material card span-12 list-card"><div class="card-head"><div><h3 class="title-3" id="pdv-rank-title"></h3>' +
          '<p class="footnote sec">Toque numa loja para vê-la no mapa · no replay, as lojas trocam de posição conforme vendem</p></div></div>' +
          '<div class="lt-bars lt-bars--live" id="pdv-rank"></div></article>' +
      '</section>' +
      '<p class="footnote foot">Lugares reais, conferidos no Google Maps; os nomes são neutros e as vendas e o estoque, simulados: nenhum valor é de uma ' +
      'loja de verdade. Sell-out: unidades vendidas sobre o estoque inicial mais o recebido. Estorno: pedidos estornados sobre pagos e estornados. ' +
      'Mapa: © OpenStreetMap, OpenFreeMap. Recorte de satélite: Esri, Maxar. Período: ' + when + '.</p>';

    App.seg(view, function (name, v) {
      if (name === 'speed') { state.speed = Number(v); return; }
      if (name === 'metric') { state.metric = v; setMax(); texts(); rankLayout(true); paint(); return; }
      if (name === 'period' && v === 'custom') { var s = App.span(state.period, state.from, state.to); state.from = App.dayIso(s[0]); state.to = App.dayIso(s[1]); }
      state[name] = v; state.cursor = null; state.playing = false; render(view, d, names);
    });
    App.bindDateRange(view, App.dayIso(span[0]), App.dayIso(span[1]), function (from, to) {
      state.period = 'custom'; state.from = from; state.to = to; state.cursor = null; render(view, d, names);
    });
    var rankEl = view.querySelector('#pdv-rank');
    rankEl.addEventListener('click', function (e) { var r = e.target.closest('[data-store]'); if (r) select(r.getAttribute('data-store'), true); });
    rankEl.addEventListener('keydown', function (e) {
      var r = e.target.closest('[data-store]');
      if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); select(r.getAttribute('data-store'), true); }
    });
    view.querySelector('#pdv-play').addEventListener('click', function () { if (state.playing) pause(); else play(); });
    view.querySelector('#pdv-track').addEventListener('input', function (e) {
      pause();
      var v = Number(e.target.value);
      state.cursor = v >= ctx.n ? null : v;
      recompute(); texts(); rankLayout(false); paint(); panelNumbers(false);
    });
    rankBuild();
    setMax();
    texts();
    rankLayout(false);

    loadLibs().then(function (lib) {
      if (!document.getElementById('pdv-map')) return;   // left the tab while loading
      stage = makeStage(lib.three);
      drawMap();
      select(state.store, false);
    });
  }
  function setMax() {
    ctx.max = Math.max.apply(null, ctx.list.map(function (x) { return value(x.end); }).concat([1]));
  }

  // ---------------------------------------------------------------- text: KPIs, replay bar, hint (8 times a second at most)
  function texts() {
    var t = network(), q = function (k) { return ctx.view.querySelector('[data-net="' + k + '"]'); };
    if (!q('revenue')) return;
    q('revenue').textContent = F.brl(t.revenue);
    q('orders').textContent = F.int(t.orders);
    q('stock').textContent = F.int(t.stock) + ' un';
    q('sellout').textContent = F.pct(t.sellout, 0);
    q('refund').textContent = F.pct(t.refund, 1);
    var k = kNow(), day = ctx.idx[Math.max(0, Math.min(ctx.n - 1, Math.ceil(k) - 1))], track = document.getElementById('pdv-track');
    document.getElementById('pdv-date').textContent = App.dayLabel(day, true);
    if (document.activeElement !== track) track.value = Math.round(k);
    track.style.setProperty('--p', (100 * k / ctx.n).toFixed(2) + '%');
    var hint = document.getElementById('pdv-hint'), m = METRIC[state.metric].toLowerCase();
    hint.innerHTML = state.bars ? '<i class="ph ph-chart-bar"></i>Colunas pela ' + m + ' · clique solto no mapa para voltar às bolhas'
      : '<i class="ph ph-cursor-click"></i>Bolhas pela ' + m + ' · clique solto no mapa para ver em colunas 3D';
    document.getElementById('pdv-rank-title').textContent = 'Ranking por ' + m;
  }

  // ---------------------------------------------------------------- ranking: rows built once, they slide when the order changes
  function rankBuild() {
    var el = document.getElementById('pdv-rank');
    el.innerHTML = ctx.list.map(function (x) {
      return '<div class="lt-bar-row lt-bar-row--button" role="button" tabindex="0" data-store="' + x.s.id + '">' +
        '<span class="lt-logo-tile"><i class="ph ph-storefront"></i></span><span class="subhead lt-bar-row__name">' + x.s.name + '</span>' +
        '<span class="lt-bar-track"><span style="background:var(--data-1)"></span></span><span class="lt-num num-m"></span></div>';
    }).join('');
    ctx.rows = {};
    el.querySelectorAll('[data-store]').forEach(function (r) { ctx.rows[r.getAttribute('data-store')] = r; });
  }
  function rankLayout(animate) {
    var el = document.getElementById('pdv-rank');
    if (!el || !ctx.rows || !ctx.list.length) return;
    var sorted = ctx.list.slice().sort(function (a, b) { return value(b.now) - value(a.now); });
    var first = ctx.rows[sorted[0].s.id], h = first ? first.offsetHeight + 8 : 48, max = Math.max(1, value(sorted[0].now));
    el.style.height = (sorted.length * h) + 'px';
    sorted.forEach(function (x, pos) {
      var r = ctx.rows[x.s.id];
      if (!animate) r.style.transition = 'none';
      r.style.transform = 'translateY(' + (pos * h) + 'px)';
      r.querySelector('.lt-bar-track > span').style.width = (100 * value(x.now) / max).toFixed(1) + '%';
      r.querySelector('.lt-num').textContent = state.metric === 'receita' ? F.brl(x.now.revenue) : F.int(x.now.orders);
      if (x.s.id === state.store) r.setAttribute('aria-current', 'true'); else r.removeAttribute('aria-current');
      if (!animate) { void r.offsetWidth; r.style.transition = ''; }
    });
  }

  // ---------------------------------------------------------------- map: flat and generic, stores drawn by the GPU
  function flatten(style) {
    var land = App.css('--surface-solid'), water = App.css('--data-2'), ink = App.css('--ink-tertiary'), sep = App.css('--separator');
    style.layers = style.layers.filter(function (l) { return /^(background|water|boundary_2|boundary_3)$/.test(l.id); });
    style.layers.forEach(function (l) {
      if (l.id === 'background') l.paint = { 'background-color': land };
      if (l.id === 'water') l.paint = { 'fill-color': water, 'fill-opacity': 0.2, 'fill-antialias': true };
      if (l.id === 'boundary_2') l.paint = { 'line-color': ink, 'line-opacity': 0.55, 'line-width': 0.8 };
      if (l.id === 'boundary_3') l.paint = { 'line-color': sep, 'line-width': 0.6 };
    });
    return style;
  }
  // A cylinder footprint for each store (a polygon with BAR_SIDES sides), computed once.
  function barRing(s) {
    var ring = [], rl = BAR_R / Math.cos(s.lat * Math.PI / 180);
    for (var j = 0; j <= BAR_SIDES; j++) {
      var a = 2 * Math.PI * j / BAR_SIDES;
      ring.push([s.lon + rl * Math.cos(a), s.lat + BAR_R * Math.sin(a)]);
    }
    return [ring];
  }
  // Circle radius 5 to 17px by the square root of the metric against the store's value at the end of the period,
  // so in the replay the circles grow to their final size.
  function radius(x) { return 5 + 12 * Math.sqrt(Math.max(0, value(x.now)) / ctx.max); }
  function pointData(now) {
    var a = 1 - anim.k;
    return { type: 'FeatureCollection', features: ctx.list.map(function (x) {
      var p = ctx.pulses[x.s.id], prog = p ? Math.min(1, (now - p) / PULSE_MS) : 1;
      return { type: 'Feature', geometry: { type: 'Point', coordinates: [x.s.lon, x.s.lat] },
        properties: { id: x.s.id, name: x.s.name, on: x.s.id === state.store, r: radius(x), a: a, p: prog } };
    }) };
  }
  function barData() {
    var k = anim.k;
    return { type: 'FeatureCollection', features: ctx.list.map(function (x) {
      var v = value(x.now) / ctx.max;
      return { type: 'Feature', geometry: { type: 'Polygon', coordinates: x.ring },
        properties: { id: x.s.id, on: x.s.id === state.store, v: v, h: Math.max(0, k * (40000 + BAR_MAX_M * v)) } };
    }) };
  }
  function paint() {
    if (!map || !map.getSource('st')) return;
    var now = performance.now();
    map.getSource('st').setData(pointData(now));
    if (anim.k > 0) map.getSource('st-bars').setData(barData());
    map.setLayoutProperty('st-bars', 'visibility', anim.k > 0 ? 'visible' : 'none');
    anim.paintAt = now;
  }

  function drawMap() {
    var maplibregl = window.maplibregl;
    fetch(STYLE).then(function (r) { return r.json(); }).then(function (style) {
      if (!document.getElementById('pdv-map')) return;
      map = new maplibregl.Map({ container: 'pdv-map', style: flatten(style), center: [-30, -5], zoom: 1.6, maxZoom: MAX_ZOOM,
        minZoom: 1, maxPitch: 75, attributionControl: { compact: true }, fadeDuration: 0, renderWorldCopies: false });
      map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
      map.once('load', function () {
        var rose = App.css('--rose-500'), rose6 = App.css('--rose-600'), rose3 = App.css('--rose-300');
        var inv = App.css('--inverse'), solid = App.css('--surface-solid'), ink = App.css('--ink');
        map.addSource('st', { type: 'geojson', data: pointData(performance.now()) });
        map.addSource('st-bars', { type: 'geojson', data: barData() });
        map.addLayer({ id: 'st-bars', type: 'fill-extrusion', source: 'st-bars', layout: { visibility: 'none' }, paint: {
          'fill-extrusion-color': ['case', ['get', 'on'], inv, ['interpolate', ['linear'], ['get', 'v'], 0, rose3, 0.5, rose, 1, rose6]],
          'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-base': 0, 'fill-extrusion-opacity': 0.96,
          'fill-extrusion-vertical-gradient': true } });
        map.addLayer({ id: 'st-glow', type: 'circle', source: 'st', paint: {
          'circle-radius': ['*', ['get', 'r'], ['case', ['get', 'on'], 2.6, 2.1]], 'circle-color': rose,
          'circle-opacity': ['*', ['case', ['get', 'on'], 0.34, 0.2], ['max', ['get', 'a'], 0.35]], 'circle-blur': 1 } });
        map.addLayer({ id: 'st-pulse', type: 'circle', source: 'st', paint: {
          'circle-radius': ['+', ['get', 'r'], ['*', ['get', 'p'], 16]], 'circle-color': rose, 'circle-opacity': 0,
          'circle-stroke-width': 1.6, 'circle-stroke-color': rose,
          'circle-stroke-opacity': ['*', ['get', 'a'], 0.75, ['-', 1, ['get', 'p']]] } });
        map.addLayer({ id: 'st-body', type: 'circle', source: 'st', paint: {
          'circle-radius': ['get', 'r'], 'circle-color': ['case', ['get', 'on'], inv, rose6], 'circle-opacity': ['get', 'a'],
          'circle-stroke-width': ['case', ['get', 'on'], 2.5, 1.2], 'circle-stroke-color': ['case', ['get', 'on'], rose3, solid],
          'circle-stroke-opacity': ['*', ['get', 'a'], 0.9] } });
        map.addLayer({ id: 'st-core', type: 'circle', source: 'st', paint: {
          'circle-radius': ['*', ['get', 'r'], 0.72], 'circle-color': ['case', ['get', 'on'], inv, rose], 'circle-blur': 0.7,
          'circle-opacity': ['get', 'a'] } });
        map.addLayer({ id: 'st-shine', type: 'circle', source: 'st', paint: {
          'circle-radius': ['*', ['get', 'r'], 0.38], 'circle-color': '#ffffff', 'circle-blur': 0.9, 'circle-translate': [-1.5, -2],
          'circle-opacity': ['*', ['get', 'a'], 0.55] } });
        map.addLayer({ id: 'st-label', type: 'symbol', source: 'st', filter: ['get', 'on'], layout: {
          'text-field': ['get', 'name'], 'text-font': ['Noto Sans Regular'], 'text-size': 12, 'text-anchor': 'bottom',
          'text-offset': [0, -1.5], 'text-allow-overlap': true }, paint: {
          'text-color': ink, 'text-halo-color': solid, 'text-halo-width': 1.6, 'text-opacity': ['get', 'a'] } });
        anim.k = state.bars ? 1 : 0;
        paint();
        if (state.bars) tilt(false); else if (state.flown && byId(state.store)) flyTo(byId(state.store).s); else fitAll(false);
        map.on('click', onClick);
        map.on('mousemove', onHover);
        map.on('mouseout', hideTip);
      });
    });
  }
  function hitAt(point) {
    var layers = anim.k > 0.5 ? ['st-bars'] : ['st-body'];
    var hit = map.queryRenderedFeatures([[point.x - 6, point.y - 6], [point.x + 6, point.y + 6]], { layers: layers });
    return hit.length ? byId(hit[0].properties.id) : null;
  }
  function onClick(e) {
    var x = hitAt(e.point);
    if (x) select(x.s.id, true); else toggleBars();
  }
  function onHover(e) {
    var x = hitAt(e.point), tip = document.getElementById('pdv-tip');
    map.getCanvas().style.cursor = x ? 'pointer' : '';
    if (!x || !tip) { hideTip(); return; }
    tip.hidden = false;
    tip.style.transform = 'translate(' + (e.point.x + 14) + 'px,' + (e.point.y - 18) + 'px)';
    tip.innerHTML = x.s.name + '<span>' + F.brl(x.now.revenue) + ' · ' + F.int(x.now.orders) + ' vendas</span>';
  }
  function hideTip() { var tip = document.getElementById('pdv-tip'); if (tip) tip.hidden = true; }

  // Loose click on the map: the camera comes down into a low angle (contra-plongée) and the circles rise as columns;
  // another loose click brings the circles back, seen from above.
  function toggleBars() {
    state.bars = !state.bars;
    state.flown = false;
    if (state.bars) tilt(true); else fitAll(true);
    barsTo(state.bars ? 1 : 0);
    texts();
  }
  function barsTo(target) {
    anim.barsFrom = anim.k; anim.barsTo = target; anim.barsT0 = performance.now();
    kick();
  }
  function bounds() {
    var b = new window.maplibregl.LngLatBounds();
    ctx.list.forEach(function (x) { b.extend([x.s.lon, x.s.lat]); });
    return b;
  }
  // The low camera looks at the stores' centre of weight (by the metric), a little closer than the view from above,
  // so the tallest columns stand in the middle of the frame.
  function tilt(animate) {
    if (!map || !ctx.list.length) return;
    var w = 0, lon = 0, lat = 0;
    ctx.list.forEach(function (x) { var v = Math.max(1, value(x.end)); w += v; lon += v * x.s.lon; lat += v * x.s.lat; });
    var cam = map.cameraForBounds(bounds(), { padding: PAD });
    map.easeTo({ center: [lon / w, lat / w - 2], zoom: Math.min(cam.zoom + 0.5, 4.5), pitch: 62, bearing: -14,
      padding: { top: 40, bottom: 0, left: 0, right: PAD.right - 60 }, duration: animate ? 1400 : 0, essential: true });
  }
  function fitAll(animate) {
    if (!map || !ctx.list.length) return;
    var cam = map.cameraForBounds(bounds(), { padding: PAD, maxZoom: 5 });   // explicit padding: the tilt's one must not linger
    map.easeTo({ center: cam.center, zoom: cam.zoom, pitch: 0, bearing: 0, padding: { top: 0, bottom: 0, left: 0, right: 0 },
      duration: animate ? 1300 : 0, essential: true });
  }
  function flyTo(s) {
    if (!map) return;
    map.flyTo({ center: [s.lon, s.lat], zoom: 5.4, pitch: 40, bearing: -10, speed: 1.2, curve: 1.4, essential: true,
      padding: { top: 0, bottom: 0, left: 0, right: PAD.right - 40 } });
  }

  // ---------------------------------------------------------------- the one animation loop
  // Runs only while something moves (replay, columns growing, ripples) and stops by itself.
  function kick() {
    if (!anim.raf) { anim.last = performance.now(); anim.raf = requestAnimationFrame(loop); }
  }
  function loop(t) {
    anim.raf = 0;
    if (!ctx || !document.getElementById('pdv-map')) return;
    var dt = Math.min(0.1, Math.max(0, (t - anim.last) / 1000)), moving = false;
    anim.last = t;
    if (state.playing) {
      var before = Math.floor(state.cursor), k = Math.min(ctx.n, state.cursor + dt * state.speed);
      state.cursor = k;
      for (var day = before; day < Math.floor(k); day++) {
        var i = ctx.idx[day];
        ctx.list.forEach(function (x) {
          var p = ctx.pulses[x.s.id];
          if (x.s.orders[i] && (!p || t - p > PULSE_MS * 0.8)) ctx.pulses[x.s.id] = t;
        });
      }
      recompute();
      if (k >= ctx.n) { state.cursor = null; pause(); recompute(); }
      moving = true;
    }
    if (anim.barsT0) {
      var q = reduce ? 1 : Math.min(1, (t - anim.barsT0) / 800), e = 1 - Math.pow(1 - q, 3);
      anim.k = anim.barsFrom + (anim.barsTo - anim.barsFrom) * e;
      if (q >= 1) anim.barsT0 = 0;
      moving = true;
    }
    for (var id in ctx.pulses) { if (t - ctx.pulses[id] < PULSE_MS) moving = true; else delete ctx.pulses[id]; }
    if (t - anim.paintAt >= FRAME_MS || !moving) paint();
    if (t - anim.textAt >= TEXT_MS || !moving) { texts(); if (state.playing || !moving) panelNumbers(false); anim.textAt = t; }
    if (t - anim.rankAt >= RANK_MS || !moving) { rankLayout(true); anim.rankAt = t; }
    if (moving) anim.raf = requestAnimationFrame(loop);
  }

  // ---------------------------------------------------------------- replay
  function play() {
    if (state.cursor == null || state.cursor >= ctx.n) { state.cursor = 0; recompute(); }
    state.playing = true;
    playIcon();
    kick();
  }
  function pause() {
    state.playing = false;
    playIcon();
  }
  function playIcon() {
    var b = document.getElementById('pdv-play');
    if (!b) return;
    b.innerHTML = state.playing ? '<i class="ph-fill ph-pause"></i>' : '<i class="ph-fill ph-play"></i>';
    b.setAttribute('aria-label', state.playing ? 'Pausar' : 'Reproduzir');
  }

  // ---------------------------------------------------------------- selected store: the floating panel
  function select(id, fly) {
    var x = byId(id);
    if (!x) return;
    state.store = id;
    if (fly) {
      state.flown = true;
      if (state.bars) { state.bars = false; barsTo(0); texts(); }
      flyTo(x.s);
    }
    paint();
    rankLayout(true);
    panel(x);
  }
  function satellite(s) {
    // About 160 x 240 m around the exact point, at twice the panel's pixels so it stays sharp when zoomed.
    var dLat = 0.00072, dLon = dLat / Math.cos(s.lat * Math.PI / 180) * 3 / 2;
    return SAT + '?bbox=' + [s.lon - dLon, s.lat - dLat, s.lon + dLon, s.lat + dLat].join(',') +
      '&bboxSR=4326&imageSR=3857&size=720,480&format=jpg&f=image';
  }
  function stat(key, label, fmt, extra) {
    return '<div><span class="footnote sec">' + label + '</span><span class="lt-num" data-k="' + key + '" data-fmt="' + fmt + '"></span>' + (extra || '') + '</div>';
  }
  // One measure per mini chart (no shared axis): the cumulative revenue and the closing stock over the period.
  function spark(id, label, color) {
    return '<div class="lt-spark"><div class="lt-spark__head"><span class="caption-1 sec">' + label + '</span><span class="caption-1" data-k="' + id + '-now"></span></div>' +
      '<svg viewBox="0 0 300 40" preserveAspectRatio="none" id="' + id + '"><polyline fill="none" stroke="var(' + color + ')" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>' +
      '<line y1="0" y2="40" stroke="var(--ink-tertiary)" stroke-dasharray="2 3" vector-effect="non-scaling-stroke"/></svg></div>';
  }
  function panel(x) {
    var el = document.getElementById('pdv-store');
    if (!el) return;
    var s = x.s;
    el.innerHTML =
      '<div class="lt-store__stage" id="pdv-stage"><span class="lt-badge lt-badge--rose"><i class="ph ph-map-pin"></i>' + place(s) + '</span></div>' +
      '<div class="lt-store__head"><h3 class="title-3">' + s.name + '</h3><p class="footnote sec">' + s.address + '</p></div>' +
      '<div class="lt-store__stats">' + stat('revenue', 'Receita', 'brl') + stat('orders', 'Vendas', 'int') + stat('ticket', 'Ticket médio', 'brl') + '</div>' +
      '<div class="lt-store__stats">' +
        stat('stock', 'Estoque restante', 'un', '<span class="caption-1 sec" data-k="cover"></span>') +
        stat('sellout', 'Sell-out', 'pct0', '<div class="lt-meter"><span data-k="sellout-bar"></span></div>') +
        stat('refund', 'Estorno', 'pct1', '<span class="caption-1 sec" data-k="refunded"></span>') + '</div>' +
      spark('sp-rev', 'Receita acumulada', '--rose-500') + spark('sp-stock', 'Estoque (unidades)', '--data-2') +
      '<div class="lt-store__product" id="pdv-product"></div>' +
      '<div class="lt-store__ref"><button type="button" class="lt-store__sat" id="pdv-sat" aria-label="Ampliar a vista de satélite">' +
          '<img src="' + satellite(s) + '" alt="Vista de satélite do lugar da loja" onerror="this.style.visibility=\'hidden\'"><i class="lt-store__pin"></i>' +
          '<span class="lt-badge lt-glass"><i class="ph ph-magnifying-glass-plus"></i>Ampliar</span></button>' +
        '<div><span class="caption-1 sec">Referência do lugar · nível ' + s.level + ' · Esri, Maxar</span>' +
        '<a class="lt-date-range__btn lt-glass" href="' + s.maps_url + '" target="_blank" rel="noopener"><i class="ph ph-arrow-square-out"></i><span>Abrir no Google Maps</span></a></div></div>';
    drawSparks(x);
    el.querySelector('#pdv-sat').addEventListener('click', function () {
      var on = this.classList.toggle('is-zoom');
      this.setAttribute('aria-label', on ? 'Reduzir a vista de satélite' : 'Ampliar a vista de satélite');
      this.querySelector('.lt-badge').innerHTML = on ? '<i class="ph ph-magnifying-glass-minus"></i>Reduzir' : '<i class="ph ph-magnifying-glass-plus"></i>Ampliar';
    });
    ctx.sign = '';
    panelNumbers(true);
    if (stage) stage.mount(document.getElementById('pdv-stage'), signInfo(x));
  }
  function signInfo(x) {
    var top = topProduct(x, Math.max(1, kNow())), p = ctx.names[top.sku] || {};
    return { name: x.s.district, revenue: F.brl(x.now.revenue), photo: p.photo ? 'img/products/' + top.sku + '@2x.webp' : null };
  }
  function drawSparks(x) {
    var n = ctx.n, step = Math.max(1, Math.ceil(n / 150));
    [['sp-rev', x.c.rev], ['sp-stock', x.c.stk]].forEach(function (p) {
      var svg = document.getElementById(p[0]), arr = p[1], pts = [], max = 1, k;
      if (!svg) return;
      for (k = 0; k <= n; k++) max = Math.max(max, arr[k]);
      for (k = 0; k <= n; k += step) pts.push((300 * k / n).toFixed(1) + ',' + (38 - 36 * arr[k] / max).toFixed(1));
      pts.push('300,' + (38 - 36 * arr[n] / max).toFixed(1));
      svg.querySelector('polyline').setAttribute('points', pts.join(' '));
    });
  }
  var FMT = { brl: F.brl, int: F.int, un: function (v) { return F.int(v) + ' un'; }, pct0: function (v) { return F.pct(v, 0); }, pct1: function (v) { return F.pct(v, 1); } };
  // The panel's numbers: count up on a new store, follow the replay otherwise.
  function panelNumbers(animate) {
    var el = document.getElementById('pdv-store'), x = byId(state.store);
    if (!el || !x || !el.querySelector('[data-k]')) return;
    var f = x.now, vals = { revenue: f.revenue, orders: f.orders, ticket: f.ticket, stock: f.stock, sellout: f.sellout, refund: f.refund };
    Object.keys(vals).forEach(function (k) {
      var n = el.querySelector('[data-k="' + k + '"]');
      n.textContent = FMT[n.getAttribute('data-fmt')](vals[k]);
      n.setAttribute('data-count', vals[k]);
    });
    el.querySelector('[data-k="cover"]').textContent = f.cover ? '≈ ' + F.int(Math.round(f.cover)) + ' semanas de venda' : 'sem vendas ainda';
    el.querySelector('[data-k="refunded"]').textContent = F.int(f.refunded) + ' pedidos estornados';
    el.querySelector('[data-k="sellout-bar"]').style.width = (100 * Math.min(1, f.sellout)).toFixed(1) + '%';
    el.querySelector('[data-k="sp-rev-now"]').textContent = F.brl(f.revenue);
    el.querySelector('[data-k="sp-stock-now"]').textContent = F.int(f.stock) + ' un';
    var pos = (300 * kNow() / Math.max(1, ctx.n)).toFixed(1);
    el.querySelectorAll('.lt-spark line').forEach(function (l) { l.setAttribute('x1', pos); l.setAttribute('x2', pos); });
    var top = topProduct(x, Math.max(1, kNow())), prod = document.getElementById('pdv-product'), p = ctx.names[top.sku] || { name: top.sku || '-', photo: false };
    if (prod && prod.getAttribute('data-sku') !== String(top.sku)) {
      prod.setAttribute('data-sku', String(top.sku));
      prod.innerHTML = (p.photo ? '<img src="img/products/' + top.sku + '.webp" srcset="img/products/' + top.sku + '.webp 1x, img/products/' + top.sku + '@2x.webp 2x" alt="">'
        : '<span class="lt-store__ph"></span>') + '<div><span class="caption-1 sec">Produto mais vendido</span><span class="headline">' + p.name +
        '</span><span class="footnote sec" data-k="top-units"></span></div>';
    }
    if (prod) prod.querySelector('[data-k="top-units"]').textContent = F.int(top.units) + ' unidades até agora';
    if (animate) countUp(el);
    var sign = F.brl(f.revenue);
    if (stage && ctx.sign !== sign) {
      if (ctx.sign) stage.sign(signInfo(x));
      ctx.sign = sign;
    }
  }
  function countUp(root) {
    if (reduce) return;
    var els = root.querySelectorAll('[data-count]'), t0 = performance.now(), dur = 700;
    (function frame(t) {
      var k = Math.min(1, Math.max(0, (t - t0) / dur)), e = 1 - Math.pow(1 - k, 3);
      els.forEach(function (n) { n.textContent = FMT[n.getAttribute('data-fmt')](Number(n.getAttribute('data-count')) * e); });
      if (k < 1 && root.isConnected && !state.playing) requestAnimationFrame(frame);
    })(t0);
  }

  // ---------------------------------------------------------------- the 3D store (Three.js), corporate style
  // One store for every location, in the clean isometric look of a corporate 3D dashboard: a light plinth with a soft
  // contact shadow, a white box with a glass front, a rose fascia with the district and the revenue, a rose totem with
  // a gold cube, the best seller's photo behind the glass and two rooftop units. Orthographic camera, smooth shading.
  // It renders only when something changes (mount, sign, resize): no loop runs while it stands still.
  function makeStage(THREE) {
    var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    var scene = new THREE.Scene(), camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100);
    camera.position.set(9, 7.2, 9);
    camera.lookAt(0, 1.2, 0);
    var hemi = new THREE.HemisphereLight(0xffffff, new THREE.Color(App.css('--glow-sand')), 1.7);
    var sun = new THREE.DirectionalLight(0xffffff, 1.6);
    sun.position.set(-4, 9, 6);
    scene.add(hemi, sun);
    var shop = new THREE.Group();
    scene.add(shop);
    var host = null, textures = [], geos = [];

    function col(name) { return new THREE.Color(App.css(name)); }
    function mat(name, extra) { return new THREE.MeshStandardMaterial(Object.assign({ color: col(name), roughness: 0.55, metalness: 0 }, extra || {})); }
    function box(w, h, d, m, x, y, z) {
      var g = new THREE.BoxGeometry(w, h, d), b = new THREE.Mesh(g, m);
      geos.push(g);
      b.position.set(x || 0, y || 0, z || 0);
      shop.add(b);
      return b;
    }
    function shadowTexture() {
      var c = document.createElement('canvas');
      c.width = c.height = 128;
      var g = c.getContext('2d'), grd = g.createRadialGradient(64, 64, 8, 64, 64, 64);
      grd.addColorStop(0, 'rgba(28,23,20,0.32)'); grd.addColorStop(1, 'rgba(28,23,20,0)');
      g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
      var t = new THREE.CanvasTexture(c);
      textures.push(t);
      return t;
    }
    function signTexture(name, revenue) {
      var c = document.createElement('canvas');
      c.width = 1024; c.height = 96;
      var g = c.getContext('2d'), font = App.css('--font-text') || 'system-ui';
      g.fillStyle = App.css('--rose-500'); g.fillRect(0, 0, 1024, 96);
      g.fillStyle = '#ffffff'; g.textBaseline = 'middle';
      g.font = '600 46px ' + font; g.textAlign = 'left'; g.fillText(name, 36, 50);
      g.font = '700 50px ' + font; g.textAlign = 'right'; g.fillText(revenue, 988, 50);
      var t = new THREE.CanvasTexture(c);
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 4;
      textures.push(t);
      return t;
    }
    function build(info) {
      shop.children.slice().forEach(function (o) { shop.remove(o); });
      geos.forEach(function (g) { g.dispose(); }); geos = [];
      textures.forEach(function (t) { t.dispose(); }); textures = [];
      var white = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5 });
      var pale = new THREE.MeshStandardMaterial({ color: 0xeeeae7, roughness: 0.7 });
      var rose = mat('--rose-500'), gold = mat('--brand-gold', { metalness: 0.55, roughness: 0.3 });
      var glass = new THREE.MeshStandardMaterial({ color: col('--data-2'), roughness: 0.08, metalness: 0.3, transparent: true, opacity: 0.32 });
      var sg = new THREE.PlaneGeometry(9, 7), shadow = new THREE.Mesh(sg, new THREE.MeshBasicMaterial({ map: shadowTexture(), transparent: true, depthWrite: false }));
      geos.push(sg);
      shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.01;
      shop.add(shadow);
      box(6.4, 0.22, 5, pale, 0, 0.11, 0);                       // plinth
      box(4.6, 2.5, 3.4, white, 0, 1.47, -0.2);                  // building
      box(4.76, 0.16, 3.56, white, 0, 2.8, -0.2);                // roof parapet
      box(4.4, 0.04, 3.2, pale, 0, 2.74, -0.2);                  // roof deck
      box(0.7, 0.35, 0.55, pale, -1.1, 3.05, -0.7);              // rooftop units
      box(0.55, 0.3, 0.55, pale, 0.4, 3.03, -0.9);
      box(4.62, 0.42, 0.06, new THREE.MeshBasicMaterial({ map: signTexture(info.name, info.revenue) }), 0, 2.38, 1.53).name = 'sign';
      box(2.9, 1.55, 0.05, glass, -0.6, 1.08, 1.52);             // glass front
      [-2.05, -0.6, 0.85].forEach(function (x) { box(0.06, 1.6, 0.08, white, x, 1.08, 1.55); });   // mullions
      box(0.95, 1.8, 0.05, glass, 1.6, 1.12, 1.52);              // glass door
      box(0.06, 1.85, 0.08, white, 1.1, 1.12, 1.55);
      if (info.photo) {
        var tex = new THREE.TextureLoader().load(info.photo, function () { draw(); });
        tex.colorSpace = THREE.SRGBColorSpace;
        textures.push(tex);
        box(0.95, 0.95, 0.02, new THREE.MeshBasicMaterial({ map: tex }), -0.6, 1.1, 1.45);
      }
      box(2.7, 0.08, 0.35, pale, -0.6, 0.36, 1.3);               // display shelf
      box(0.42, 3.1, 0.42, rose, 2.75, 1.77, 1.95);              // totem
      box(0.34, 0.34, 0.34, gold, 2.75, 3.55, 1.95).rotation.y = Math.PI / 4;
      [-2.7, -2.15].forEach(function (x) {                       // planters
        box(0.42, 0.36, 0.42, white, x, 0.4, 2.05);
        var g = new THREE.SphereGeometry(0.26, 16, 12), bush = new THREE.Mesh(g, mat('--status-good', { roughness: 0.8 }));
        geos.push(g);
        bush.position.set(x, 0.78, 2.05);
        shop.add(bush);
      });
    }
    function draw() { if (host && host.isConnected) renderer.render(scene, camera); }
    function size() {
      if (!host) return;
      var w = host.clientWidth, h = host.clientHeight, half = 3.3, aspect = w / h;
      renderer.setSize(w, h, false);
      camera.left = -half * aspect; camera.right = half * aspect; camera.top = half; camera.bottom = -half;
      camera.updateProjectionMatrix();
      draw();
    }
    window.addEventListener('resize', size);
    return {
      sign: function (info) {
        var sign = shop.getObjectByName('sign');
        if (!sign) return;
        var old = sign.material.map;
        sign.material.map = signTexture(info.name, info.revenue);
        sign.material.needsUpdate = true;
        textures = textures.filter(function (t) { return t !== old; });
        if (old) old.dispose();
        draw();
      },
      mount: function (el, info) {
        host = el;
        el.appendChild(renderer.domElement);
        build(info);
        size();
        if (reduce) { draw(); return; }
        shop.scale.setScalar(0.9); shop.position.y = -0.25;
        var s0 = performance.now();
        (function grow(t) {
          var q = Math.min(1, Math.max(0, (t - s0) / 450)), e = 1 - Math.pow(1 - q, 3);
          shop.scale.setScalar(0.9 + 0.1 * e); shop.position.y = -0.25 * (1 - e);
          draw();
          if (q < 1) requestAnimationFrame(grow);
        })(s0);
      },
      dispose: function () {
        window.removeEventListener('resize', size);
        geos.forEach(function (g) { g.dispose(); });
        textures.forEach(function (t) { t.dispose(); });
        renderer.dispose();
      }
    };
  }

  // ---------------------------------------------------------------- lifecycle
  function disposeView() {
    pause();
    if (anim.raf) { cancelAnimationFrame(anim.raf); anim.raf = 0; }
    anim.barsT0 = 0;
    if (stage) { stage.dispose(); stage = null; }
    if (map) { map.remove(); map = null; }
  }

  App.pages.lojas = function (view) {
    Promise.all([App.load('pdv'), App.load('vendas')]).then(function (r) {
      var names = {};
      r[1].products.forEach(function (p) { names[p.sku] = { name: p.name, photo: p.photo }; });
      render(view, r[0], names);
      var onTheme = function () { state.flown = false; render(view, r[0], names); };
      window.addEventListener('lt-theme', onTheme);
      App.dispose = function () { disposeView(); ctx = null; window.removeEventListener('lt-theme', onTheme); };
    });
  };
})();
