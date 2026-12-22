/* Circuito do Vinil BR 2027 · Monitor (operação 4.4)
   Só exibe: todos os números vêm prontos da geração do site (página e dados/monitor.json).
   - Densidade de lojas: Leaflet com o plug-in de calor do Monitor atual (raio 35, desfoque 25), coordenadas reais das
     lojas físicas; o clique mostra o município de referência mais próximo e o número de lojas dele.
   - Lojas por milhão: círculos nos centroides das UFs, raio 21,3 x raiz do valor, valor escrito dentro, com piso de
     tamanho só para a leitura do número.
   - Dispersão: seleção do ponto (clique ou teclado) e posição das siglas sem sobreposição (função do Monitor atual,
     adaptada à grade do v2.2).
   Cada mapa só é criado quando chega perto da área visível. Zoom pela roda só depois de um clique; no celular, dois dedos. */
(function () {
  "use strict";
  var RAIZ = document.documentElement.getAttribute("data-base") || "/";
  var CARTO_KEY = "cb1_2eut_1_04f46e391b17605870eeb92a";
  var PISO = 15;
  var dados = null, leaflet = null, calorJs = null;
  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function fmt2(n) { return n.toFixed(2).replace(".", ","); }

  function script(src) {
    return new Promise(function (ok, erro) {
      var ja = document.querySelector('script[src="' + src + '"]');
      if (ja) { if (ja._pronto) ok(); else { ja.addEventListener("load", ok); ja.addEventListener("error", erro); } return; }
      var s = document.createElement("script"); s.src = src;
      s.onload = function () { s._pronto = true; ok(); }; s.onerror = erro; document.head.appendChild(s);
    });
  }
  function carregarLeaflet() {
    if (window.L) return Promise.resolve();
    if (leaflet) return leaflet;
    var base = RAIZ + "estatico/vendor/leaflet-1.9.4/";
    if (!document.querySelector('link[href="' + base + 'leaflet.css"]')) { var css = document.createElement("link"); css.rel = "stylesheet"; css.href = base + "leaflet.css"; document.head.appendChild(css); }
    leaflet = window.L ? Promise.resolve() : script(base + "leaflet.js");
    return leaflet;
  }
  function carregarDados() {
    if (!dados) dados = fetch(RAIZ + "dados/monitor.json").then(function (r) { if (!r.ok) throw new Error("dados"); return r.json(); });
    return dados;
  }
  function base(el) {
    var L = window.L, celular = window.matchMedia("(max-width:680px)").matches;
    var mapa = L.map(el, { zoomControl: true, scrollWheelZoom: false, dragging: !L.Browser.mobile, tap: false, attributionControl: true })
      .setView([-14.5, -52], celular ? 3 : 4);
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?key=" + CARTO_KEY, {
      subdomains: "abcd", maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions" target="_blank" rel="noopener noreferrer">CARTO</a>'
    }).addTo(mapa);
    mapa.once("click", function () { mapa.scrollWheelZoom.enable(); });
    return mapa;
  }
  function distKm(a, b) {
    var R = 6371, dLa = (b[0] - a[0]) * Math.PI / 180, dLo = (b[1] - a[1]) * Math.PI / 180;
    var h = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a[0] * Math.PI / 180) * Math.cos(b[0] * Math.PI / 180) * Math.sin(dLo / 2) * Math.sin(dLo / 2);
    return 2 * R * Math.asin(Math.sqrt(h));
  }

  function mapaCalor(el, d) {
    var info = el.parentNode.querySelector("[data-mm-info]");
    var mapa = base(el);
    window.L.heatLayer(d.calor, { radius: 35, blur: 25, maxZoom: 9, minOpacity: 0.45,
      gradient: { 0.4: "#2F6FDB", 0.55: "#2FA84F", 0.7: "#F2C230", 0.85: "#F08A24", 1.0: "#D94747" } }).addTo(mapa);
    mapa.on("click", function (ev) {
      var p = [ev.latlng.lat, ev.latlng.lng], melhor = null, menor = Infinity;
      d.municipios_lojas.forEach(function (m) { var k = distKm(p, [m[2], m[3]]); if (k < menor) { menor = k; melhor = m; } });
      if (melhor && menor <= 60) info.innerHTML = "<b>" + esc(melhor[0]) + ", " + esc(melhor[1]) + '</b>: <span class="mono">' + melhor[4] + (melhor[4] === 1 ? " loja física mapeada" : " lojas físicas mapeadas") + "</span>";
      else info.textContent = "Nenhuma loja física mapeada perto deste ponto.";
    });
  }
  function mapaProporcional(el, d) {
    var info = el.parentNode.querySelector("[data-mm-info]"), L = window.L;
    var mapa = base(el);
    /* círculos maiores por baixo, menores por cima, para tratar as sobreposições */
    d.circulos.slice().sort(function (a, b) { return b.r - a.r; }).forEach(function (c) {
      var r = Math.max(c.r, PISO), texto = fmt2(c.taxa);
      var rotulo = c.nome + ", " + c.uf + ": " + texto + " lojas por milhão de habitantes, a partir de " + c.lojas + (c.lojas === 1 ? " loja física mapeada" : " lojas físicas mapeadas");
      var ic = L.divIcon({ className: "prop-wrap", iconSize: [2 * r, 2 * r], iconAnchor: [r, r],
        html: '<span class="prop-circle" style="width:' + 2 * r + "px;height:" + 2 * r + "px;font-size:" + (r < 20 ? 10.5 : r < 32 ? 12 : 13.5) + 'px">' + texto + "</span>" });
      var mk = L.marker(c.c, { icon: ic, keyboard: true, title: "" }).addTo(mapa);
      mk.on("add", function () { var x = mk.getElement(); if (x) { x.setAttribute("aria-label", rotulo); x.setAttribute("role", "button"); } });
      mk.on("click", function () {
        info.innerHTML = "<b>" + esc(c.nome) + ", " + esc(c.uf) + '</b>: <span class="mono">' + texto + " lojas por milhão</span>, a partir de " + c.lojas + (c.lojas === 1 ? " loja física mapeada." : " lojas físicas mapeadas.");
      });
    });
  }
  function iniciarMapa(el) {
    var tipo = el.getAttribute("data-monitor-mapa");
    var precisa = [carregarLeaflet(), carregarDados()];
    Promise.all(precisa).then(function (res) {
      if (tipo === "calor") return (window.L.heatLayer ? Promise.resolve() : script(RAIZ + "estatico/vendor/leaflet.heat-0.2.0/leaflet-heat.js")).then(function () { mapaCalor(el, res[1]); });
      mapaProporcional(el, res[1]);
    }).then(function () { el.classList.add("pronto"); }).catch(function () { el.textContent = "Não foi possível carregar o mapa agora. Tente recarregar a página."; });
  }
  var mapas = document.querySelectorAll("[data-monitor-mapa]");
  if ("IntersectionObserver" in window) {
    var obs = new IntersectionObserver(function (ents) { ents.forEach(function (en) { if (en.isIntersecting) { obs.unobserve(en.target); iniciarMapa(en.target); } }); }, { rootMargin: "300px" });
    mapas.forEach(function (m) { obs.observe(m); });
  } else mapas.forEach(iniciarMapa);

  /* Barras no celular (revisão 7 da 4.4): a coluna de nomes acompanha os registros exibidos (grade CSS). Abaixo de
     360 px, se a barra ficar estreita demais, o ranking passa a duas linhas: nome em cima; barra, valor e percentual
     embaixo. */
  var LIMITE_BARRA = 40;
  function compor() {
    document.querySelectorAll(".monitor .barras").forEach(function (b) {
      b.classList.remove("duas-linhas");
      if (window.innerWidth >= 360 || !window.matchMedia("(max-width:680px)").matches) return;
      var barra = b.querySelector(".barrow:not([hidden]) .bar");
      if (barra && barra.getBoundingClientRect().width < LIMITE_BARRA) b.classList.add("duas-linhas");
    });
  }
  compor();
  document.addEventListener("click", function (ev) { if (ev.target.closest(".monitor .ver-mais")) requestAnimationFrame(compor); });
  var tc = null; window.addEventListener("resize", function () { clearTimeout(tc); tc = setTimeout(compor, 120); });

  /* Dispersão: seleção do ponto e siglas sem sobreposição */
  var plot = document.querySelector(".scatter-plot"), infoSc = document.querySelector("[data-scatter-info]");
  if (plot) {
    var dica = infoSc ? infoSc.innerHTML : "";
    plot.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-scatter]"); if (!b) return;
      var uf = b.getAttribute("data-scatter"), ja = b.getAttribute("aria-pressed") === "true";
      plot.querySelectorAll("[data-scatter]").forEach(function (x) { x.setAttribute("aria-pressed", String(!ja && x.getAttribute("data-scatter") === uf)); });
      infoSc.innerHTML = ja ? dica : '<span><b>' + esc(b.getAttribute("data-info").split(":")[0]) + "</b>:" + '<span class="mono">' + esc(b.getAttribute("data-info").split(":").slice(1).join(":")) + "</span></span>";
    });
    function rotulos() {
      var W = plot.clientWidth, H = plot.clientHeight; if (!W) return;
      var pts = [].slice.call(plot.querySelectorAll(".scatter-pt")), labs = [].slice.call(plot.querySelectorAll(".scatter-lab"));
      var r = 8, fs = 12.5, alt = 14;
      var ocupados = pts.map(function (p) { var x = parseFloat(p.style.left) / 100 * W, y = H - parseFloat(p.style.bottom) / 100 * H; return { x1: x - r, y1: y - r, x2: x + r, y2: y + r, cx: x, cy: y }; });
      function sob(a, b) { return Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1)) * Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1)); }
      /* estados mais afastados da origem escolhem posição primeiro, como no Monitor atual */
      var ordem = pts.map(function (p, i) { return i; }).sort(function (a, b) { return (ocupados[b].cx - ocupados[b].cy) - (ocupados[a].cx - ocupados[a].cy); });
      ordem.forEach(function (i) {
        var c = ocupados[i], t = labs[i], larg = t.textContent.length * fs * 0.62 + 4;
        var opcoes = [[c.cx + r + 2, c.cy - alt / 2], [c.cx - r - 2 - larg, c.cy - alt / 2], [c.cx + r, c.cy - r - alt], [c.cx + r, c.cy + r],
                      [c.cx - larg - r, c.cy - r - alt], [c.cx - larg - r, c.cy + r], [c.cx - larg / 2, c.cy - r - alt - 2], [c.cx - larg / 2, c.cy + r + 2]];
        var melhor = null, menor = Infinity;
        opcoes.forEach(function (o) {
          if (menor === 0) return;
          var cx = { x1: o[0], y1: o[1], x2: o[0] + larg, y2: o[1] + alt };
          var custo = (cx.x1 < -40 || cx.x2 > W + 10 || cx.y1 < -6 || cx.y2 > H + 6) ? 1e6 : 0;
          ocupados.forEach(function (oc, j) { if (j !== i) custo += sob(cx, oc); });
          if (custo < menor) { menor = custo; melhor = cx; }
        });
        t.style.left = melhor.x1 + "px"; t.style.bottom = (H - melhor.y2) + "px"; t.style.transform = "none";
        t.hidden = menor > 0;  /* sem posição livre: a sigla fica oculta e o ponto continua identificável */
        if (!t.hidden) ocupados.push(melhor);
      });
    }
    rotulos();
    var tm = null; window.addEventListener("resize", function () { clearTimeout(tm); tm = setTimeout(rotulos, 150); });
  }
})();
