/* Lattafa Analytics · Physical stores tab (step 3.3). Reads data/pdv.json (counter sales per store and day) and the
   product names from data/vendas.json. The map is MapLibre GL on OpenFreeMap tiles (free, no key), recolored with the
   design system tokens; the store is a low-poly model in Three.js, the same for every store. Every color comes from
   the tokens. */
(function () {
  'use strict';
  var App = window.LattafaApp;
  var F = App.fmt;

  var MAPLIBRE = 'https://cdn.jsdelivr.net/npm/maplibre-gl@4.7.1/dist/maplibre-gl';
  var THREE_URL = 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
  var STYLE = 'https://tiles.openfreemap.org/styles/positron';
  var SAT = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export';
  var REGION = { todas: 'Todas', brasil: 'Brasil', exterior: 'Exterior' };
  var COUNTRY = { US: 'Estados Unidos', ES: 'Espanha', PT: 'Portugal', FR: 'França', DE: 'Alemanha', IT: 'Itália', IE: 'Irlanda' };
  var state = { region: 'todas', period: 'ano', from: App.START, to: App.END, store: null };
  var map = null, markers = {}, stage = null, libs = null;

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

  // ---------------------------------------------------------------- numbers for the period
  function idxNow() { return App.window(state.period, state.from, state.to); }
  function monthsOf(idx) {
    var seen = {};
    idx.forEach(function (i) { seen[App.monthIndex(i)] = true; });
    return Object.keys(seen).map(Number);
  }
  function figures(s, idx, months) {
    var rev = App.sum(s.revenue, idx), orders = App.sum(s.orders, idx), best = null, bestUnits = 0;
    Object.keys(s.units).forEach(function (sku) {
      var u = 0;
      months.forEach(function (m) { u += s.units[sku][m] || 0; });
      if (u > bestUnits) { bestUnits = u; best = sku; }
    });
    return { revenue: rev, orders: orders, ticket: orders ? rev / orders : 0, top: best, topUnits: bestUnits };
  }
  function inRegion(s) {
    if (state.region === 'brasil') return s.country === 'BR';
    if (state.region === 'exterior') return s.country !== 'BR';
    return true;
  }
  function place(s) { return s.country === 'BR' ? s.city + ' · ' + s.state : s.city + ' · ' + COUNTRY[s.country]; }

  // ---------------------------------------------------------------- page
  function card(cls, title, sub, body, extra) {
    return '<article class="lt-material card ' + cls + '"><div class="card-head"><div><h3 class="title-3">' + title + '</h3>' +
      '<p class="footnote sec">' + sub + '</p></div>' + (extra || '') + '</div>' + body + '</article>';
  }
  function seg(name, opts, cur) {
    return '<div class="lt-seg lt-seg--glass" data-seg="' + name + '"><span class="lt-seg__thumb"></span>' + opts.map(function (o) {
      return '<button type="button" data-value="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
  }

  function render(view, d, names) {
    disposeView();
    var idx = idxNow(), months = monthsOf(idx), when = App.periodLabel(state.period, state.from, state.to);
    var list = d.stores.filter(inRegion).map(function (s) { return { s: s, f: figures(s, idx, months) }; })
      .sort(function (a, b) { return b.f.revenue - a.f.revenue; });
    if (!state.store || !list.some(function (x) { return x.s.id === state.store; })) state.store = list.length ? list[0].s.id : null;
    var total = list.reduce(function (t, x) { return t + x.f.revenue; }, 0);
    var orders = list.reduce(function (t, x) { return t + x.f.orders; }, 0);
    var lead = list[0];
    var span = App.span(state.period, state.from, state.to);

    view.innerHTML =
      '<header class="head"><div><p class="footnote eyebrow">' + App.FICTION + '</p><h1 class="large-title">Lojas físicas</h1>' +
        '<p class="body concl">' + list.length + ' pontos de venda, ' + when + ': <b>' + F.brl(total) + '</b> em ' + F.int(orders) +
        ' vendas no balcão.' + (lead ? ' A maior é <b>' + lead.s.name + '</b>, com ' + F.pct(lead.f.revenue / total, 0) + ' da receita.' : '') + '</p></div>' +
        '<div class="tools">' + seg('region', [['todas', 'Todas'], ['brasil', 'Brasil'], ['exterior', 'Exterior']], state.region) +
        seg('period', [['mes', 'Mês'], ['trimestre', 'Trimestre'], ['ano', 'Ano'], ['custom', 'Personalizado']], state.period) +
        App.dateRange(state.period === 'custom' ? App.rangeLabel(App.dayIso(span[0]), App.dayIso(span[1])) : 'Escolher datas', state.period === 'custom') + '</div></header>' +
      '<section class="grid">' +
        '<article class="lt-map span-8 map-card"><div class="lt-map__canvas" id="pdv-map"></div>' +
          '<div class="lt-map__overlay lt-map__overlay--tl"><span class="lt-map__legend lt-glass"><span><i style="width:8px;height:8px"></i>menor receita</span>' +
          '<span><i style="width:16px;height:16px"></i>maior receita</span></span></div>' +
          '<div class="lt-map__overlay lt-map__overlay--bl"><button type="button" class="lt-date-range__btn lt-glass" id="pdv-all">' +
          '<i class="ph ph-globe-hemisphere-west"></i><span>Ver todas</span></button></div></article>' +
        '<article class="lt-material lt-store span-4" id="pdv-store"></article>' +
        '<h2 class="headline section-title">Ranking das lojas · ' + when + '</h2>' +
        card('span-12 list-card', 'Receita por loja', 'Receita líquida das vendas no balcão · toque numa loja para vê-la no mapa',
          '<div class="lt-bars" id="pdv-rank">' + rankRows(list) + '</div>') +
      '</section>' +
      '<p class="footnote foot">Lugares reais, conferidos no Google Maps; os nomes são neutros e as vendas, simuladas: nenhum valor é de uma ' +
      'loja de verdade. Mapa: © OpenStreetMap, OpenFreeMap. Recorte de satélite: Esri, Maxar. Período: ' + when + '.</p>';

    App.seg(view, function (name, value) {
      if (name === 'period' && value === 'custom') { var s = App.span(state.period, state.from, state.to); state.from = App.dayIso(s[0]); state.to = App.dayIso(s[1]); }
      state[name] = value; render(view, d, names);
    });
    App.bindDateRange(view, App.dayIso(span[0]), App.dayIso(span[1]), function (from, to) {
      state.period = 'custom'; state.from = from; state.to = to; render(view, d, names);
    });
    view.querySelector('#pdv-rank').addEventListener('click', function (e) {
      var row = e.target.closest('[data-store]');
      if (row) select(row.getAttribute('data-store'), list, names, true);
    });
    view.querySelector('#pdv-all').addEventListener('click', function () { fitAll(list, true); });

    loadLibs().then(function (lib) {
      if (!document.getElementById('pdv-map')) return;   // left the tab while loading
      drawMap(list, names);
      stage = makeStage(lib.three);
      select(state.store, list, names, false);
    });
  }

  function rankRows(list) {
    var max = list.length ? list[0].f.revenue : 1;
    return list.map(function (x) {
      return '<div class="lt-bar-row lt-bar-row--button" role="button" tabindex="0" data-store="' + x.s.id + '"' + (x.s.id === state.store ? ' aria-current="true"' : '') + '>' +
        '<span class="lt-logo-tile"><i class="ph ph-storefront"></i></span><span class="subhead lt-bar-row__name">' + x.s.name + '</span>' +
        '<span class="lt-bar-track"><span style="width:' + (100 * x.f.revenue / max).toFixed(1) + '%;background:var(--data-1)"></span></span>' +
        '<span class="lt-num num-m">' + F.brl(x.f.revenue) + '</span></div>';
    }).join('');
  }

  // ---------------------------------------------------------------- map
  // The OpenFreeMap style recolored with the tokens: land surface-solid, parks surface-sunken, roads glow-sand, water data-2,
  // labels ink-tertiary, and 3D buildings that rise when the map tilts.
  function tint(style) {
    var land = App.css('--surface-sunken'), road = App.css('--glow-sand'), ink = App.css('--ink-tertiary');
    var water = App.css('--data-2'), canvas = App.css('--surface-solid'), sep = App.css('--separator');
    style.layers.forEach(function (l) {
      var id = l.id, p = l.paint = l.paint || {};
      if (l.type === 'background') p['background-color'] = canvas;
      else if (l.type === 'fill') {
        if (/water|ocean|lake|river/.test(id)) { p['fill-color'] = water; p['fill-opacity'] = 0.22; }
        else if (/building/.test(id)) { p['fill-color'] = land; p['fill-opacity'] = 0.9; }
        else { p['fill-color'] = land; p['fill-opacity'] = /park|wood|grass|landcover|landuse/.test(id) ? 0.55 : 1; }
        delete p['fill-pattern'];
        delete p['fill-outline-color'];
      } else if (l.type === 'line') {
        if (/water|river|stream|canal/.test(id)) { p['line-color'] = water; p['line-opacity'] = 0.25; }
        else if (/boundary|admin/.test(id)) { p['line-color'] = ink; p['line-opacity'] = 0.45; }
        else if (/casing/.test(id)) p['line-color'] = sep;
        else p['line-color'] = road;
      } else if (l.type === 'symbol') {
        p['text-color'] = ink;
        p['text-halo-color'] = canvas;
        p['text-halo-width'] = 1.2;
        p['icon-opacity'] = 0;
      }
    });
    var label = style.layers.findIndex(function (l) { return l.type === 'symbol'; });
    style.layers.splice(label < 0 ? style.layers.length : label, 0, {
      id: 'lt-buildings-3d', type: 'fill-extrusion', source: 'openmaptiles', 'source-layer': 'building', minzoom: 14,
      paint: {
        'fill-extrusion-color': App.css('--glow-sand'),
        'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 8],
        'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0],
        'fill-extrusion-opacity': ['interpolate', ['linear'], ['zoom'], 14, 0, 15.5, 0.85]
      }
    });
    return style;
  }

  function drawMap(list, names) {
    var maplibregl = window.maplibregl;
    fetch(STYLE).then(function (r) { return r.json(); }).then(function (style) {
      if (!document.getElementById('pdv-map')) return;
      map = new maplibregl.Map({ container: 'pdv-map', style: tint(style), center: [-30, -5], zoom: 1.6,
        attributionControl: { compact: true }, maxPitch: 70, dragRotate: true });
      map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
      var max = Math.max.apply(null, list.map(function (x) { return x.f.revenue; }).concat([1]));
      markers = {};
      list.forEach(function (x) {
        var size = Math.round(10 + 16 * Math.sqrt(x.f.revenue / max));
        var el = document.createElement('button');
        el.type = 'button';
        el.className = 'lt-map-pin';
        el.style.width = el.style.height = size + 'px';
        el.setAttribute('aria-label', x.s.name + ', ' + F.brl(x.f.revenue));
        el.innerHTML = '<span class="lt-map-pin__label">' + x.s.name + '</span>';
        el.addEventListener('click', function (e) { e.stopPropagation(); select(x.s.id, list, names, true); });
        markers[x.s.id] = new maplibregl.Marker({ element: el }).setLngLat([x.s.lon, x.s.lat]).addTo(map);
      });
      map.once('load', function () {
        var on = list.filter(function (x) { return x.s.id === state.store; })[0];
        if (on && state.flown) flyTo(on.s); else fitAll(list, false);
        markOn();
      });
    });
  }
  function fitAll(list, animate) {
    if (!map || !list.length) return;
    var b = new window.maplibregl.LngLatBounds();
    list.forEach(function (x) { b.extend([x.s.lon, x.s.lat]); });
    map.fitBounds(b, { padding: { top: 80, bottom: 70, left: 60, right: 70 }, pitch: 0, bearing: 0, maxZoom: 5, duration: animate ? 1600 : 0 });
  }
  function flyTo(s) {
    if (!map) return;
    map.flyTo({ center: [s.lon, s.lat], zoom: 16.6, pitch: 62, bearing: -28, speed: 1.1, curve: 1.6, essential: true });
  }
  function markOn() {
    Object.keys(markers).forEach(function (id) { markers[id].getElement().classList.toggle('is-on', id === state.store); });
  }

  // ---------------------------------------------------------------- selected store
  function select(id, list, names, fly) {
    var x = list.filter(function (y) { return y.s.id === id; })[0];
    if (!x) return;
    state.store = id;
    if (fly) { state.flown = true; flyTo(x.s); }
    markOn();
    document.querySelectorAll('#pdv-rank [data-store]').forEach(function (r) {
      if (r.getAttribute('data-store') === id) r.setAttribute('aria-current', 'true'); else r.removeAttribute('aria-current');
    });
    storeCard(x, names);
  }

  function satellite(s) {
    var dLat = 0.0011, dLon = dLat / Math.cos(s.lat * Math.PI / 180) * 4 / 3;
    return SAT + '?bbox=' + [s.lon - dLon, s.lat - dLat, s.lon + dLon, s.lat + dLat].join(',') +
      '&bboxSR=4326&imageSR=3857&size=384,288&format=jpg&f=image';
  }

  function storeCard(x, names) {
    var el = document.getElementById('pdv-store');
    if (!el) return;
    var s = x.s, f = x.f, p = names[f.top] || { name: f.top || '-', photo: false };
    var img = p.photo ? '<img src="img/products/' + f.top + '.webp" srcset="img/products/' + f.top + '.webp 1x, img/products/' + f.top + '@2x.webp 2x" alt="">'
      : '<span class="lt-store__ph"></span>';
    el.innerHTML =
      '<div class="lt-store__stage" id="pdv-stage"><span class="lt-badge lt-badge--rose"><i class="ph ph-map-pin"></i>' + place(s) + '</span></div>' +
      '<div class="lt-store__head"><h3 class="title-3">' + s.name + '</h3><p class="footnote sec">' + s.address + '</p></div>' +
      '<div class="lt-store__stats">' +
        '<div><span class="footnote sec">Receita</span><span class="lt-num" data-count="' + f.revenue + '" data-fmt="brl">' + F.brl(f.revenue) + '</span></div>' +
        '<div><span class="footnote sec">Vendas</span><span class="lt-num" data-count="' + f.orders + '" data-fmt="int">' + F.int(f.orders) + '</span></div>' +
        '<div><span class="footnote sec">Ticket médio</span><span class="lt-num" data-count="' + f.ticket + '" data-fmt="brl">' + F.brl(f.ticket) + '</span></div>' +
      '</div>' +
      '<div class="lt-store__product">' + img + '<div><span class="caption-1 sec">Produto mais vendido</span>' +
        '<span class="headline">' + p.name + '</span><span class="footnote sec">' + F.int(f.topUnits) + ' unidades no período</span></div></div>' +
      '<div class="lt-store__ref"><img src="' + satellite(s) + '" alt="Vista de satélite do lugar" loading="lazy" onerror="this.style.visibility=\'hidden\'">' +
        '<div><span class="caption-1 sec">Referência do lugar · nível ' + s.level + '</span>' +
        '<a class="lt-date-range__btn lt-glass" href="' + s.maps_url + '" target="_blank" rel="noopener"><i class="ph ph-arrow-square-out"></i><span>Abrir no Google Maps</span></a></div></div>';
    countUp(el);
    if (stage) stage.mount(document.getElementById('pdv-stage'), { name: s.district, revenue: F.brl(f.revenue), photo: p.photo ? 'img/products/' + f.top + '@2x.webp' : null });
  }

  // The figures climb from zero when a store is picked (the first step towards the live follow-up of part 2).
  function countUp(root) {
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) return;
    var els = root.querySelectorAll('[data-count]'), t0 = performance.now(), dur = 900;
    function frame(t) {
      var k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      els.forEach(function (n) { n.textContent = F[n.getAttribute('data-fmt')](Number(n.getAttribute('data-count')) * e); });
      if (k < 1 && root.isConnected) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // ---------------------------------------------------------------- the 3D store (Three.js)
  // One low-poly perfumery for every store: a light plinth, the facade in surface-solid, a striped rose awning, a glass
  // shop window with bottles and the best seller's photo, and a sign with the district and the period's revenue. It
  // turns slowly; the colors are read from the tokens, so it follows the theme.
  function makeStage(THREE) {
    var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    var scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
    camera.position.set(0, 3.4, 14.5);
    camera.lookAt(0, 1.9, 0);
    var hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1.6), sun = new THREE.DirectionalLight(0xffffff, 1.8);
    sun.position.set(4, 8, 6);
    scene.add(hemi, sun);
    var shop = new THREE.Group();
    scene.add(shop);
    var host = null, raf = 0, t0 = performance.now(), textures = [];
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function col(name) { return new THREE.Color(App.css(name)); }
    function mat(name, extra) { return new THREE.MeshStandardMaterial(Object.assign({ color: col(name), roughness: 0.72, flatShading: true }, extra || {})); }
    function box(w, h, d, m, x, y, z) {
      var b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
      b.position.set(x || 0, y || 0, z || 0);
      shop.add(b);
      return b;
    }
    function bottle(x, z, color, h) {
      var g = new THREE.Group(), glass = new THREE.MeshStandardMaterial({ color: color, roughness: 0.2, metalness: 0.1, flatShading: true });
      var body = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, h, 8), glass);
      var cap = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.14, 8), mat('--brand-gold', { metalness: 0.6, roughness: 0.3 }));
      body.position.y = h / 2; cap.position.y = h + 0.07;
      g.add(body, cap);
      g.position.set(x, 0.72, z);
      shop.add(g);
    }
    function signTexture(name, revenue) {
      var c = document.createElement('canvas');
      c.width = 1024; c.height = 256;
      var g = c.getContext('2d'), font = App.css('--font-display') || 'system-ui';
      g.fillStyle = App.css('--inverse'); g.fillRect(0, 0, 1024, 256);
      g.fillStyle = App.css('--on-inverse'); g.textAlign = 'center';
      g.font = '600 64px ' + font; g.fillText(name, 512, 104);
      g.fillStyle = App.css('--rose-500'); g.font = '700 84px ' + font; g.fillText(revenue, 512, 208);
      var t = new THREE.CanvasTexture(c);
      t.colorSpace = THREE.SRGBColorSpace;
      textures.push(t);
      return t;
    }

    function build(info) {
      shop.children.slice().forEach(function (o) { shop.remove(o); });
      textures.forEach(function (t) { t.dispose(); }); textures = [];
      // the store is an icon: it keeps light walls in both themes (on-chrome), a muted plinth and the rose accents
      var wall = mat('--on-chrome'), base = mat('--data-muted'), rose = mat('--rose-500'), roseDark = mat('--rose-600');
      var ink = mat('--brand-gold', { metalness: 0.5, roughness: 0.35 }), white = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.8, flatShading: true });
      box(6.4, 0.3, 4.2, base, 0, 0.15, 0);                    // plinth
      box(5.2, 3.0, 2.8, wall, 0, 1.8, -0.3);                  // building
      box(5.5, 0.22, 3.1, roseDark, 0, 3.41, -0.3);            // roof slab
      box(5.2, 0.4, 0.1, roseDark, 0, 0.5, 1.12);              // kick plate
      // striped awning, tilted forwards
      for (var i = 0; i < 8; i++) {
        var a = box(0.65, 0.06, 1.1, i % 2 ? white : rose, -2.275 + i * 0.65, 2.72, 1.55);
        a.rotation.x = 0.42;
      }
      box(5.25, 0.18, 0.08, roseDark, 0, 2.48, 2.06);          // awning edge
      // shop window: glass, sill, bottles, the best seller's photo
      box(2.9, 1.5, 0.06, new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 0.9, roughness: 0.05, transparent: true, opacity: 0.35 }), -0.9, 1.45, 1.16);
      box(3.1, 0.12, 0.5, ink, -0.9, 0.66, 1.0);
      var dataCols = ['--data-1', '--data-2', '--data-3', '--data-4', '--data-6'];
      dataCols.forEach(function (n, k) { bottle(-2.05 + k * 0.36 + (k > 1 ? 1.15 : 0), 0.95, col(n), 0.42 + (k % 2) * 0.16); });
      if (info.photo) {
        var tex = new THREE.TextureLoader().load(info.photo);
        tex.colorSpace = THREE.SRGBColorSpace;
        textures.push(tex);
        var frame = box(0.9, 0.9, 0.04, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.6 }), -0.9, 1.32, 1.02);
        frame.material.needsUpdate = true;
      }
      // door with a gold handle
      box(1.15, 2.0, 0.06, roseDark, 1.6, 1.3, 1.16);
      box(0.06, 0.4, 0.08, ink, 1.2, 1.35, 1.22);
      // sign above the awning
      box(4.2, 0.82, 0.12, new THREE.MeshBasicMaterial({ map: signTexture(info.name, info.revenue) }), 0, 3.95, 0.4);
      // two small planters
      [-2.85, 2.85].forEach(function (x) {
        box(0.5, 0.45, 0.5, roseDark, x, 0.52, 1.5);
        var bush = new THREE.Mesh(new THREE.IcosahedronGeometry(0.36, 0), mat('--status-good'));
        bush.position.set(x, 0.98, 1.5);
        shop.add(bush);
      });
    }

    function size() {
      if (!host) return;
      var w = host.clientWidth, h = host.clientHeight;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    function loop(t) {
      var k = (t - t0) / 1000;
      shop.rotation.y = reduce ? -0.35 : -0.35 + Math.sin(k * 0.45) * 0.42;
      shop.position.y = reduce ? 0 : Math.sin(k * 1.2) * 0.04;
      renderer.render(scene, camera);
      raf = host && host.isConnected ? requestAnimationFrame(loop) : 0;
    }
    window.addEventListener('resize', size);
    return {
      mount: function (el, info) {
        host = el;
        el.appendChild(renderer.domElement);
        build(info);
        size();
        if (!raf) raf = requestAnimationFrame(loop);
        // the store pops in
        if (!reduce) { shop.scale.setScalar(0.85); var s0 = performance.now();
          (function grow(t) { var q = Math.min(1, (t - s0) / 500); shop.scale.setScalar(0.85 + 0.15 * (1 - Math.pow(1 - q, 3))); if (q < 1) requestAnimationFrame(grow); })(s0); }
      },
      dispose: function () {
        cancelAnimationFrame(raf); raf = 0;
        window.removeEventListener('resize', size);
        textures.forEach(function (t) { t.dispose(); });
        renderer.dispose();
      }
    };
  }

  // ---------------------------------------------------------------- lifecycle
  function disposeView() {
    if (stage) { stage.dispose(); stage = null; }
    if (map) { map.remove(); map = null; }
    markers = {};
  }

  App.pages.lojas = function (view) {
    Promise.all([App.load('pdv'), App.load('vendas')]).then(function (r) {
      var names = {};
      r[1].products.forEach(function (p) { names[p.sku] = { name: p.name, photo: p.photo }; });
      render(view, r[0], names);
      var onTheme = function () { state.flown = false; render(view, r[0], names); };
      window.addEventListener('lt-theme', onTheme);
      App.dispose = function () { disposeView(); window.removeEventListener('lt-theme', onTheme); };
    });
  };
})();
