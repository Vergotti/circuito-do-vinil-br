/* Circuito do Vinil BR 2027 · módulo cartográfico único (operação 2.4)
   Reaproveita o mapa atual do Circuito (mapa-lojas.html): fundo escuro do CARTO em tons de cinza, pontos
   vermelhos (lojas) e brancos (bares), círculos numerados por município, janelas, lista lateral, legenda
   e Perto de mim. Muda a origem dos dados (arquivo gerado na publicação) e a forma de entrar nas páginas
   (sem iframe).

   Regras aprovadas:
   - ponto exato só com coordenadas válidas; sem elas, o registro entra no círculo do município;
   - um círculo por município, somando as categorias selecionadas; o círculo conta só os registros sem
     localização exata; o total do município aparece na janela e na lista lateral;
   - área proporcional à quantidade (raio = k·√n), mínimo de 8 px de raio, escala fixa para todo o acervo,
     independente dos filtros;
   - sem deslocar círculos; um toque onde há círculos sobrepostos abre "Escolha o município";
   - sem agrupamento automático de pontos; unidades na mesma coordenada formam um ponto e a janela lista todas;
   - Perto de mim só com pontos exatos;
   - na homepage, zoom pela roda do mouse só depois de um clique; no celular, o mapa se move com dois dedos.
*/
(function () {
  "use strict";
  var RAIZ = document.documentElement.getAttribute("data-base") || "/";
  var CARTO_KEY = "cb1_2eut_1_04f46e391b17605870eeb92a";
  var R_MIN = 8;
  var dadosPromessa = null, leafletPromessa = null;

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function plural(n, um, varios) { return n + " " + (n === 1 ? um : varios); }
  var NOMES = { feiras: ["feira", "feiras"], lojas: ["loja física", "lojas físicas"], online: ["loja online", "lojas online"],
    bares: ["bar de escuta", "bares de escuta"], organizadores: ["organizador", "organizadores"], leiloes: ["leilão", "leilões"],
    fabricantes: ["fabricante", "fabricantes"] };

  function carregarLeaflet() {
    if (window.L) return Promise.resolve();
    if (leafletPromessa) return leafletPromessa;
    var base = RAIZ + "estatico/vendor/leaflet-1.9.4/";
    var css = document.createElement("link"); css.rel = "stylesheet"; css.href = base + "leaflet.css"; document.head.appendChild(css);
    leafletPromessa = new Promise(function (ok, erro) {
      var s = document.createElement("script"); s.src = base + "leaflet.js"; s.onload = ok; s.onerror = erro; document.head.appendChild(s);
    });
    return leafletPromessa;
  }
  function carregarDados() {
    if (!dadosPromessa) dadosPromessa = fetch(RAIZ + "dados/mapa.json").then(function (r) { if (!r.ok) throw new Error("dados"); return r.json(); });
    return dadosPromessa;
  }
  function distKm(a, b) {
    var R = 6371, dLa = (b[0] - a[0]) * Math.PI / 180, dLo = (b[1] - a[1]) * Math.PI / 180;
    var h = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a[0] * Math.PI / 180) * Math.cos(b[0] * Math.PI / 180) * Math.sin(dLo / 2) * Math.sin(dLo / 2);
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function fmtKm(d) { return (d < 10 ? d.toFixed(1).replace(".", ",") : Math.round(d)) + " km"; }

  function iniciar(el) {
    var modo = el.getAttribute("data-mapa") || "completo";      // "completo" ou "homepage"
    var cats = (el.getAttribute("data-categorias") || "lojas,bares,online,organizadores,leiloes,fabricantes,feiras").split(",");
    var ativos = {}; cats.forEach(function (c) { ativos[c] = true; });
    var areaMapa = el.querySelector(".mapa-area"), lista = el.querySelector(".mapa-lista"), aviso = el.querySelector(".mapa-aviso");
    var estado = { pontos: [], circulos: [], perto: null, sel: null, cidade: null, classe: "" };
    /* Classificação dos bares de escuta (recuperada do Circuito atual): ordem dos rótulos editoriais existentes;
       os valores e as contagens vêm da base */
    var ORDEM_CLASSES = ["Listening Bar", "Hi-Fi Bar/Café", "Vinyl Spot"];
    var subfiltros = el.querySelector("[data-subfiltros]");

    /* Página /mapa/ (operação 4.3, atributo data-endereco): a vista vem do endereço (camadas e cidade), para o
       compartilhamento com os filtros. Sem filtros no endereço, a cidade do cabeçalho entra como filtro só desta
       vista, sem mudar a cidade salva; depois de removida, não volta sozinha nesta navegação. */
    var comEndereco = el.hasAttribute("data-endereco");
    var idInicial = new URLSearchParams(location.search).get("id"), avisos = 0;
    if (comEndereco) {
      var pe = new URLSearchParams(location.search);
      if (pe.has("camadas")) {
        var bruto = pe.get("camadas"), pedidas = bruto.split(",").filter(function (c) { return cats.indexOf(c) > -1; });
        if (pedidas.length || bruto === "") cats.forEach(function (c) { ativos[c] = pedidas.indexOf(c) > -1; });
      }
      if (pe.get("classe")) estado.classe = pe.get("classe");
      if (/^\d{7}$/.test(pe.get("cidade") || "")) estado.cidade = pe.get("cidade");
      /* cidade=brasil: vista nacional pedida no endereço; a cidade salva de quem abre o link não entra */
      else if (!pe.has("camadas") && !pe.has("cidade") && !pe.has("id")) {
        var semCidade = false;
        try { semCidade = sessionStorage.getItem("circuito-mapa-sem-cidade") === "1"; } catch (x) {}
        if (!semCidade) { try { var cc = JSON.parse(localStorage.getItem("circuito-cidade") || "null"); if (cc && cc.ibge) estado.cidade = String(cc.ibge); } catch (x) {} }
      }
      el.querySelectorAll("[data-filtro]").forEach(function (b) { b.setAttribute("aria-pressed", String(!!ativos[b.getAttribute("data-filtro")])); });
    }

    var explore = modo === "explore";  /* Explore: os registros vêm da página (aba e filtros), não do mapa.json */
    Promise.all([carregarLeaflet(), explore ? Promise.resolve(el._dados) : carregarDados()]).then(function (res) {
      var dados = res[1], L = window.L, MUN = dados.municipios;
      var celular = window.matchMedia("(max-width:680px)").matches;
      var mapa = L.map(areaMapa, {
        preferCanvas: true, zoomControl: true, attributionControl: true,
        scrollWheelZoom: modo !== "homepage" && !explore, dragging: !((modo === "homepage" || explore) && L.Browser.mobile), tap: false
      }).setView([-15.78, -50.5], celular ? 3 : 4);
      L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?key=" + CARTO_KEY, {
        subdomains: "abcd", maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions" target="_blank" rel="noopener noreferrer">CARTO</a>'
      }).addTo(mapa);
      if (modo === "homepage" || explore) {
        mapa.once("click", function () { mapa.scrollWheelZoom.enable(); });
        if (L.Browser.mobile) {
          areaMapa.addEventListener("touchstart", function (ev) {
            if (ev.touches.length === 1 && aviso) { aviso.textContent = "Use dois dedos para mover o mapa."; aviso.hidden = false; clearTimeout(aviso._t); aviso._t = setTimeout(function () { aviso.hidden = true; }, 1600); }
          }, { passive: true });
        }
      }

      /* Escala fixa para todo o acervo: o maior município sem localização exata, com todas as categorias */
      var porMunTodos = {};
      dados.registros.forEach(function (r) { if (r.la == null) porMunTodos[r.m] = (porMunTodos[r.m] || 0) + 1; });
      var nmax = explore ? (el._nmax() || 1) : Math.max.apply(null, Object.keys(porMunTodos).map(function (k) { return porMunTodos[k]; }).concat([1]));
      var k = Math.min(13, (celular ? 28 : 40) / Math.sqrt(nmax));
      function diametro(n) { return Math.round(2 * Math.max(R_MIN, k * Math.sqrt(n))); }

      /* Janelas: largura limitada no celular e margens que evitam o zoom (em cima, à esquerda) e os créditos (embaixo) */
      function POP(o) {
        if (celular) { o.maxWidth = Math.min(o.maxWidth, window.innerWidth - 60); o.minWidth = Math.min(o.minWidth, window.innerWidth - 60); }
        o.autoPanPaddingTopLeft = [52, 12]; o.autoPanPaddingBottomRight = [12, 30];
        return o;
      }
      var legendaSobre = el.querySelector(".mapa-legenda-sobre");  /* Mapa do Circuito, Monitor e listagens do Conheça */
      if (legendaSobre) {
        var Ctl = L.Control.extend({ options: { position: "bottomleft" }, onAdd: function () { L.DomEvent.disableClickPropagation(legendaSobre); return legendaSobre; } });
        new Ctl().addTo(mapa);
        /* com uma janela aberta, a legenda sai da frente para não cobrir o conteúdo da janela */
        mapa.on("popupopen", function () { legendaSobre.style.visibility = "hidden"; });
        mapa.on("popupclose", function () { legendaSobre.style.visibility = ""; });
      }
      var camadaCirculos = L.layerGroup().addTo(mapa), camadaPontos = L.layerGroup().addTo(mapa), marcaVoce = null;

      if (estado.cidade && !MUN[estado.cidade]) estado.cidade = null;  /* município sem registros no mapa */
      var classes = [];
      dados.registros.forEach(function (r) { if (r.c === "bares" && r.t && classes.indexOf(r.t) < 0) classes.push(r.t); });
      classes.sort(function (a, b) { var x = ORDEM_CLASSES.indexOf(a), y = ORDEM_CLASSES.indexOf(b); return (x < 0 ? 99 : x) - (y < 0 ? 99 : y) || a.localeCompare(b, "pt-BR"); });
      if (estado.classe && classes.indexOf(estado.classe) < 0) estado.classe = "";
      function selecionados() {
        return explore ? el._fonte() : dados.registros.filter(function (r) {
          return ativos[r.c] && (!estado.cidade || String(r.m) === estado.cidade) && (r.c !== "bares" || !estado.classe || r.t === estado.classe);
        });
      }
      /* Segunda linha de filtros: só com Bares de escuta selecionado (mapa completo); contadores da vista atual */
      function subfiltrosDesenhar() {
        if (!subfiltros || explore) return;
        subfiltros.hidden = !ativos.bares;
        if (!ativos.bares) return;
        var base = dados.registros.filter(function (r) { return r.c === "bares" && (!estado.cidade || String(r.m) === estado.cidade); });
        var conta = function (t) { return base.filter(function (r) { return !t || r.t === t; }).length; };
        subfiltros.innerHTML = [""].concat(classes).map(function (t) {
          return '<button type="button" class="m-sub" data-subfiltro="' + esc(t) + '" aria-pressed="' + (estado.classe === t) + '">' + esc(t || "Todos os bares") + '<span class="n">' + conta(t) + "</span></button>";
        }).join("");
      }
      if (subfiltros && !explore) subfiltros.addEventListener("click", function (ev) {
        var b = ev.target.closest("[data-subfiltro]"); if (!b) return;
        estado.classe = b.getAttribute("data-subfiltro"); mapa.closePopup(); desenhar();
      });
      function linhaItem(r, comEndereco) {
        var tag = r.t ? '<span class="m-tag">' + esc(r.t) + "</span>" : "";
        var links = '<a class="m-ficha" href="' + RAIZ + r.u + '">Ver ficha</a>' + (r.i ? '<a href="' + esc(r.i) + '" target="_blank" rel="noopener noreferrer">INSTAGRAM<span class="sr-only"> (abre em nova aba)</span></a>' : "") + (r.s ? '<a href="' + esc(r.s) + '" target="_blank" rel="noopener noreferrer">SITE<span class="sr-only"> (abre em nova aba)</span></a>' : "");
        if (r.la != null && (r.c === "lojas" || r.c === "bares")) {
          var destino = encodeURIComponent([r.e, r.n, MUN[r.m][0], MUN[r.m][1]].filter(Boolean).join(", "));
          links += '<a href="https://www.google.com/maps/dir/?api=1&amp;destination=' + destino + '" target="_blank" rel="noopener noreferrer">Como chegar<span class="sr-only"> (abre em nova aba)</span></a>';
        }
        return '<div class="m-item">' + tag + '<div class="m-nome">' + esc(r.n) + "</div>" + (comEndereco && r.e ? '<div class="m-end">' + esc(r.e) + "</div>" : "") +
          '<div class="m-links">' + links + "</div></div>";
      }
      function totalMunicipio(cod) {
        var regs = selecionados().filter(function (r) { return String(r.m) === String(cod); });
        var exatos = regs.filter(function (r) { return r.la != null; }).length;
        return { total: regs.length, exatos: exatos, semPonto: regs.length - exatos };
      }
      function htmlMunicipio(cod) {
        var m = MUN[cod], t = totalMunicipio(cod);
        var sem = selecionados().filter(function (r) { return String(r.m) === String(cod) && r.la == null; });
        var grupos = {};
        sem.forEach(function (r) { (grupos[r.c] = grupos[r.c] || []).push(r); });
        var corpo = Object.keys(grupos).map(function (c) {
          return '<div class="m-grupo">' + esc(dados.categorias[c]) + "</div>" + grupos[c].sort(function (a, b) { return a.n.localeCompare(b.n, "pt-BR"); }).map(function (r) { return linhaItem(r, false); }).join("");
        }).join("");
        return '<div class="m-pop"><div class="m-local">' + esc(m[0]) + " · " + esc(m[1]) + "</div>" +
          '<div class="m-qtd">' + plural(t.semPonto, "registro sem endereço exato", "registros sem endereço exato") +
          (t.exatos ? " · " + plural(t.exatos, "ponto exato", "pontos exatos") : "") + " · total no município: " + t.total + "</div>" +
          '<div class="m-lista">' + corpo + '</div><div class="m-nota">Localização de referência pelo município. Não indica endereço de atendimento presencial.</div></div>';
      }
      function htmlPonto(grupo) {
        var r0 = grupo[0], m = MUN[r0.m];
        var cab = '<div class="m-local">' + esc(m[0]) + " · " + esc(m[1]) + "</div>";
        if (grupo.length > 1) cab += '<div class="m-qtd">' + grupo.length + " unidades neste endereço</div>";
        return '<div class="m-pop">' + cab + '<div class="m-lista">' + grupo.map(function (r) { return linhaItem(r, true); }).join("") + "</div></div>";
      }

      function desenhar() {
        subfiltrosDesenhar();
        camadaCirculos.clearLayers(); camadaPontos.clearLayers(); estado.pontos = []; estado.circulos = [];
        var regs = selecionados(), porCoord = {}, porMun = {};
        regs.forEach(function (r) {
          if (r.la != null) { var ch = r.la.toFixed(5) + "," + r.lo.toFixed(5); (porCoord[ch] = porCoord[ch] || []).push(r); }
          else (porMun[r.m] = porMun[r.m] || []).push(r);
        });
        Object.keys(porMun).sort(function (a, b) { return porMun[b].length - porMun[a].length; }).forEach(function (cod) {
          var n = porMun[cod].length, d = diametro(n), alvo = Math.max(d, 36), m = MUN[cod];
          var icone = L.divIcon({ className: "bolha-wrap", iconSize: [alvo, alvo], iconAnchor: [alvo / 2, alvo / 2], popupAnchor: [0, -d / 2 - 2],
            html: '<div class="bolha-alvo"><div class="bolha" style="width:' + d + "px;height:" + d + "px;font-size:" + (d < 24 ? 11 : d < 40 ? 12 : 13) + 'px">' + n + "</div></div>" });
          /* Sem o atributo title: o balão nativo do navegador não respeita os limites do mapa (no celular aparecia
             sobre a lista de municípios). A identificação vai para o rótulo acessível do próprio círculo. */
          var mk = L.marker([m[2], m[3]], { icon: icone, keyboard: true, zIndexOffset: -n });
          mk.on("add", function () { var ic = mk.getElement(); if (ic) { ic.setAttribute("aria-label", m[0] + " · " + m[1] + ": " + n); ic.setAttribute("role", "button"); } });
          mk._cod = cod; mk._raio = d / 2;
          mk.on("click", function (ev) { abrirCirculo(mk, ev); });
          camadaCirculos.addLayer(mk); estado.circulos.push(mk);
        });
        Object.keys(porCoord).forEach(function (ch) {
          var g = porCoord[ch], bar = g.every(function (r) { return r.c === "bares"; });
          var p = L.circleMarker([g[0].la, g[0].lo], { radius: bar ? 5.5 : 5, weight: bar ? 2.5 : 2, color: bar ? "#D94747" : "#F2F2EE", fillColor: bar ? "#F2F2EE" : "#D94747", fillOpacity: 1 });
          p.bindPopup(function () { return htmlPonto(g); }, POP({ maxWidth: 300, minWidth: 240 }));
          p._grupo = g; camadaPontos.addLayer(p); estado.pontos.push(p);
        });
        listar();
        if (legendaSobre) legendaVista(porCoord, porMun);
        if (comEndereco) avisar(regs, porCoord, porMun);
      }

      /* Página /mapa/: endereço da vista e contagem (registros representados e marcadores visíveis) */
      function avisar(regs, porCoord, porMun) {
        var em = 0; Object.keys(porCoord).forEach(function (ch) { em += porCoord[ch].length; });
        var ativas = cats.filter(function (c) { return ativos[c]; });
        var p = new URLSearchParams();
        if (ativas.length < cats.length) p.set("camadas", ativas.join(","));
        if (estado.cidade) p.set("cidade", estado.cidade);
        else if (salva()) p.set("cidade", "brasil");
        if (estado.classe && ativos.bares) p.set("classe", estado.classe);  /* vista nacional de quem tem cidade salva: o endereço registra o Brasil todo */
        if (idInicial && avisos === 0) p.set("id", idInicial);  /* registro em foco: só na primeira vista */
        avisos++;
        try { history.replaceState(null, "", location.pathname + (p.toString() ? "?" + p.toString() : "")); } catch (x) {}
        var munVista = {}; regs.forEach(function (r) { munVista[r.m] = 1; });
        el.dispatchEvent(new CustomEvent("circuito-mapa", { detail: {
          municipios: Object.keys(munVista).length, registros: regs.length, pontos: Object.keys(porCoord).length, emPontos: em, circulos: Object.keys(porMun).length,
          emCirculos: regs.length - em, camadas: ativas, cidade: estado.cidade ? { ibge: estado.cidade, nome: MUN[estado.cidade][0], uf: MUN[estado.cidade][1] } : null,
          perto: !!estado.perto } }));
        if (aviso && !regs.length) { aviso.textContent = ativas.length ? "Nenhum registro nesta vista. Veja o Brasil todo ou ative outra categoria." : "Nenhum registro nesta vista. Ative ao menos uma categoria nos filtros do mapa."; aviso.hidden = false; }
        else if (aviso && aviso.textContent.indexOf("Nenhum registro") === 0) aviso.hidden = true;
      }
      /* Legenda compacta dentro do mapa, no canto inferior esquerdo (revisão 4 da 4.4), com só os símbolos presentes
         na vista. Ponto que reúne loja e bar no mesmo endereço é desenhado como loja; loja ou bar sem coordenadas
         entra no círculo do município, como as demais categorias. */
      function legendaVista(porCoord, porMun) {
        var temLoja = false, temBar = false;
        Object.keys(porCoord).forEach(function (ch) { if (porCoord[ch].every(function (r) { return r.c === "bares"; })) temBar = true; else temLoja = true; });
        var temMun = Object.keys(porMun).length > 0;
        [[".lg-loja", temLoja], [".lg-bar", temBar], [".lg-mun", temMun]].forEach(function (x) { var i = legendaSobre.querySelector(x[0]); if (i) i.parentNode.hidden = !x[1]; });
        legendaSobre.hidden = !(temLoja || temBar || temMun);
      }
      function salva() { try { var cc = JSON.parse(localStorage.getItem("circuito-cidade") || "null"); return !!(cc && cc.ibge); } catch (x) { return false; } }
      function enquadrarCidade() {
        if (!estado.cidade) { mapa.setView([-15.78, -50.5], celular ? 3 : 4); return; }
        var m = MUN[estado.cidade], pts = [[m[2], m[3]]];
        selecionados().forEach(function (r) { if (r.la != null) pts.push([r.la, r.lo]); });
        if (pts.length > 1) mapa.fitBounds(L.latLngBounds(pts).pad(0.15), { maxZoom: 13 }); else mapa.setView(pts[0], 11);
      }
      if (comEndereco) {
        el._definirCidade = function (cod) {
          estado.cidade = cod && MUN[cod] ? String(cod) : null;
          if (!estado.cidade) { try { sessionStorage.setItem("circuito-mapa-sem-cidade", "1"); } catch (x) {} }
          mapa.closePopup(); desenhar(); if (!estado.perto) enquadrarCidade();
        };
      }

      function abrirCirculo(mk, ev) {
        /* Toque onde há círculos sobrepostos: lista os municípios que contêm o ponto tocado */
        var alvo = ev && ev.originalEvent && ev.originalEvent.clientX != null ? mapa.mouseEventToContainerPoint(ev.originalEvent) : mapa.latLngToContainerPoint(mk.getLatLng());
        var sob = estado.circulos.filter(function (c) { return mapa.latLngToContainerPoint(c.getLatLng()).distanceTo(alvo) <= c._raio + 2; });
        if (sob.length > 1) {
          var html = '<div class="m-pop"><div class="m-local">Escolha o município</div><div class="m-lista">' + sob.map(function (c) {
            var m = MUN[c._cod]; return '<button type="button" class="m-escolha" data-cod="' + c._cod + '">' + esc(m[0]) + " · " + esc(m[1]) + "<span>" + totalMunicipio(c._cod).semPonto + "</span></button>";
          }).join("") + "</div></div>";
          var pop = L.popup(POP({ maxWidth: 300, minWidth: 220 })).setLatLng(mk.getLatLng()).setContent(html).openOn(mapa);
          pop.getElement().querySelectorAll(".m-escolha").forEach(function (b) {
            b.addEventListener("click", function () { var c = estado.circulos.filter(function (x) { return x._cod === b.getAttribute("data-cod"); })[0]; mapa.closePopup(); popupCirculo(c); });
          });
          return;
        }
        popupCirculo(mk);
      }
      function popupCirculo(mk) { L.popup(POP({ maxWidth: 300, minWidth: 250 })).setLatLng(mk.getLatLng()).setContent(htmlMunicipio(mk._cod)).openOn(mapa); }

      function listar() {
        if (!lista) return;
        if (!explore && !cats.some(function (c) { return ativos[c]; })) {
          lista.innerHTML = '<p class="mapa-lista-vazia">Selecione uma ou mais categorias para visualizar os registros no mapa.</p>';
          return;
        }
        var itens;
        if (estado.perto) {
          itens = estado.pontos.map(function (p) { return { p: p, d: distKm(estado.perto, [p._grupo[0].la, p._grupo[0].lo]) }; })
            .sort(function (a, b) { return a.d - b.d; }).slice(0, 60);
          if (comEndereco && !itens.length) {  /* revisão 2 da 4.3: categorias sem endereço exato */
            lista.innerHTML = '<div class="mapa-lista-cab">Perto de mim</div><p class="mapa-lista-vazia">Não há registros com endereço exato nas categorias selecionadas.</p>';
            return;
          }
          lista.innerHTML = '<div class="mapa-lista-cab">Perto de mim · pontos exatos, do mais próximo ao mais distante</div>' + itens.map(function (x, i) {
            return x.p._grupo.map(function (r) { return '<button type="button" class="m-li" data-i="' + i + '"><b>' + esc(r.n) + '</b><span>' + (r.t ? esc(r.t) + " · " : "") + esc(MUN[r.m][0]) + " · " + esc(MUN[r.m][1]) + '</span><em>' + fmtKm(x.d) + "</em></button>"; }).join("");
          }).join("");
          lista.querySelectorAll(".m-li").forEach(function (b) { b.addEventListener("click", function () { var p = itens[+b.getAttribute("data-i")].p; mapa.setView(p.getLatLng(), 15); p.openPopup(); }); });
          return;
        }
        var porMun = {};
        selecionados().forEach(function (r) { porMun[r.m] = (porMun[r.m] || 0) + 1; });
        var ordem = Object.keys(porMun).sort(function (a, b) { return porMun[b] - porMun[a] || MUN[a][0].localeCompare(MUN[b][0], "pt-BR"); });
        lista.innerHTML = '<div class="mapa-lista-cab">' + plural(ordem.length, "município", "municípios") + " · total por município</div>" + ordem.map(function (cod) {
          return '<button type="button" class="m-li" data-cod="' + cod + '"><b>' + esc(MUN[cod][0]) + "</b><span>" + esc(MUN[cod][1]) + "</span><em>" + porMun[cod] + "</em></button>";
        }).join("");
        lista.querySelectorAll(".m-li").forEach(function (b) {
          b.addEventListener("click", function () {
            var cod = b.getAttribute("data-cod"), m = MUN[cod];
            var c = estado.circulos.filter(function (x) { return x._cod === cod; })[0];
            /* Operação 4.3: o mapa enquadra todos os registros do município na vista (pontos exatos e círculo), para
               que mapa e lista mostrem os mesmos registros; sem círculo, não abre janela vazia */
            var pts = [[m[2], m[3]]];
            selecionados().forEach(function (r) { if (String(r.m) === String(cod) && r.la != null) pts.push([r.la, r.lo]); });
            if (pts.length > 1) mapa.fitBounds(L.latLngBounds(pts).pad(0.15), { maxZoom: 14 }); else mapa.setView(pts[0], Math.max(mapa.getZoom(), 10));
            if (c) popupCirculo(c);
          });
        });
      }

      /* Botão TODOS (revisão 3 da 4.4): ativa todas as categorias e volta a Todos os bares; fica ativo só com todas */
      var botaoTodos = el.querySelector("[data-todos]");
      function marcarTodos() { if (botaoTodos) botaoTodos.setAttribute("aria-pressed", String(cats.every(function (c) { return ativos[c]; }))); }
      if (botaoTodos) botaoTodos.addEventListener("click", function () {
        cats.forEach(function (c) { ativos[c] = true; });
        el.querySelectorAll("[data-filtro]").forEach(function (b) { b.setAttribute("aria-pressed", "true"); });
        estado.classe = ""; marcarTodos(); mapa.closePopup(); desenhar();
      });
      marcarTodos();
      el.querySelectorAll("[data-filtro]").forEach(function (b) {
        b.addEventListener("click", function () {
          var c = b.getAttribute("data-filtro");
          ativos[c] = !ativos[c]; b.setAttribute("aria-pressed", String(!!ativos[c]));
          if (c === "bares" && !ativos.bares) estado.classe = "";  /* ao desligar os bares, a classificação volta a Todos os bares */
          marcarTodos();
          mapa.closePopup(); desenhar();
        });
      });
      var botaoPerto = el.querySelector("[data-perto]");
      if (botaoPerto) botaoPerto.addEventListener("click", function () {
        if (!navigator.geolocation) { if (aviso) { aviso.textContent = "Localização indisponível neste aparelho."; aviso.hidden = false; } return; }
        if (aviso) { aviso.textContent = "Buscando sua localização…"; aviso.hidden = false; }
        var tentativa = 0;
        function pedir() { tentativa++; navigator.geolocation.getCurrentPosition(achou, falhou, { timeout: 20000, maximumAge: 300000, enableHighAccuracy: false }); }
        function achou(pos) {
          if (aviso) aviso.hidden = true;
          estado.perto = [pos.coords.latitude, pos.coords.longitude];
          /* Perto de mim vale para o Brasil todo: a cidade sai da vista (a cidade salva não muda) */
          if (comEndereco && estado.cidade) { estado.cidade = null; try { sessionStorage.setItem("circuito-mapa-sem-cidade", "1"); } catch (x) {} desenhar(); }
          if (marcaVoce) mapa.removeLayer(marcaVoce);
          marcaVoce = L.circleMarker(estado.perto, { radius: 8, color: "#F2F2EE", fillColor: "#D94747", fillOpacity: .8, weight: 2 }).addTo(mapa).bindTooltip("Você está aqui");
          mapa.setView(estado.perto, 12); listar();
        }
        function falhou(err) {
          if (err.code !== 1 && tentativa < 2) { pedir(); return; }  /* demora ou posição indisponível: tenta mais uma vez */
          if (aviso) {
            aviso.textContent = err.code === 1 ? "A localização não foi autorizada. Libere o acesso à localização no navegador e toque de novo em Perto de mim."
              : "Não foi possível obter sua localização agora. Toque de novo em Perto de mim.";
            aviso.hidden = false;
          }
        }
        pedir();
      });

      desenhar();
      if (comEndereco && estado.cidade) enquadrarCidade();
      if (explore) {
        /* escala fixa por aba: recalculada só quando a aba muda, nunca com os filtros */
        /* Perto de mim vindo da página (Conheça): mesmo comportamento do mapa completo aprovado na 2.4, com
           centralização e aproximação no ponto de referência, marca da referência e lista lateral por distância */
        var marcaRef = null;
        el._redesenhar = function () {
          mapa.closePopup();
          var n = el._nmax() || 1; k = Math.min(13, (celular ? 28 : 40) / Math.sqrt(n));
          var pp = el._perto ? el._perto() : null;
          estado.perto = pp ? [pp.lat, pp.lng] : null;
          desenhar(); listar();
          if (marcaRef) { mapa.removeLayer(marcaRef); marcaRef = null; }
          /* alvo branco com anel vermelho: não se confunde com ponto de loja nem com círculo de município */
          if (pp) marcaRef = L.circleMarker(estado.perto, { radius: 7, color: "#D94747", fillColor: "#F2F2EE", fillOpacity: 1, weight: 4, interactive: false })
            .addTo(mapa).bindTooltip(pp.voce ? "Você está aqui" : "Referência: " + pp.rotulo, { permanent: false, direction: "top" });
          enquadrar();
        };
        /* Enquadra os municípios da seleção atual (com filtro de UF ou município); sem filtro geográfico, o Brasil */
        function enquadrar() {
          var cods = {}; selecionados().forEach(function (r) { cods[r.m] = 1; });
          var pts = Object.keys(cods).filter(function (c) { return MUN[c]; }).map(function (c) { return [MUN[c][2], MUN[c][3]]; });
          if (estado.perto) {
            /* referência e os cinco pontos mais próximos no quadro; perto, aproximação de bairro (zoom 12 a 14) */
            var prox = estado.pontos.map(function (p) { return p.getLatLng(); })
              .sort(function (x, y) { return distKm(estado.perto, [x.lat, x.lng]) - distKm(estado.perto, [y.lat, y.lng]); }).slice(0, 5);
            if (!prox.length) { mapa.setView(estado.perto, 12); return; }
            mapa.fitBounds(L.latLngBounds([estado.perto].concat(prox)).pad(0.2), { maxZoom: 14 });
            if (mapa.getZoom() > 12 && distKm(estado.perto, [prox[0].lat, prox[0].lng]) > 3) mapa.setZoom(12);
            return;
          }
          if (!el._geo || !el._geo() || !pts.length) { mapa.setView([-15.78, -50.5], celular ? 3 : 4); return; }
          mapa.fitBounds(L.latLngBounds(pts).pad(0.15), { maxZoom: 10 });
        }
        el._redesenhar();  /* primeira exibição já considera o Perto de mim ativo */
        el._ajustar = function () { mapa.invalidateSize(); };
      }
      var foco = explore ? null : (comEndereco ? idInicial : new URLSearchParams(location.search).get("id"));
      if (foco) {
        var alvo = dados.registros.filter(function (r) { return r.u.split("/")[1] === foco; })[0];
        if (alvo && alvo.la != null) { var p = estado.pontos.filter(function (x) { return x._grupo.indexOf(alvo) > -1; })[0]; mapa.setView([alvo.la, alvo.lo], 15); if (p) p.openPopup(); }
        else if (alvo) { mapa.setView([MUN[alvo.m][2], MUN[alvo.m][3]], 10); var c = estado.circulos.filter(function (x) { return String(x._cod) === String(alvo.m); })[0]; if (c) popupCirculo(c); }
      }
      el.classList.add("pronto");
    }).catch(function () {
      if (aviso) { aviso.textContent = "Não foi possível carregar o mapa agora. Tente recarregar a página."; aviso.hidden = false; }
    });
  }

  /* Mapa pequeno da ficha (operação 3.1): ponto exato com coordenadas confiáveis; sem elas, círculo na sede do
     município, identificado na nota como representação por município. Roda do mouse só depois de um clique;
     no celular, o mapa não prende a rolagem da página. */
  function iniciarFicha(el) {
    carregarLeaflet().then(function () {
      var L = window.L, celular = window.matchMedia("(max-width: 680px)").matches;
      var tipo = el.getAttribute("data-mapa-ficha"), cfg = null;
      if (tipo === "conheca") { try { cfg = JSON.parse(el.getAttribute("data-pontos")); } catch (x) { return; } }
      var lat = cfg ? cfg.centro[0] : parseFloat(el.getAttribute("data-lat")), lng = cfg ? cfg.centro[1] : parseFloat(el.getAttribute("data-lng"));
      var exato = tipo === "exato";
      var mapa = L.map(el, { center: [lat, lng], zoom: cfg ? cfg.zoom : (exato ? 15 : 10), scrollWheelZoom: false, dragging: !L.Browser.mobile, tap: false, zoomControl: true });
      L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png?key=" + CARTO_KEY, {
        subdomains: "abcd", maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions" target="_blank" rel="noopener noreferrer">CARTO</a>'
      }).addTo(mapa);
      if (cfg) {
        /* Conheça: círculo do município com os registros sem localização exata e pontos exatos da categoria;
           o registro da ficha fica em destaque */
        if (cfg.c) {
          var dc = Math.max(36, Math.round(28 + 12 * Math.sqrt(Math.max(0, cfg.c[2] - 1))));
          L.marker([cfg.c[0], cfg.c[1]], { icon: L.divIcon({ className: "", html: '<span class="muni-circle" style="width:' + dc + "px;height:" + dc + 'px">' + cfg.c[2] + "</span>",
            iconSize: [dc, dc], iconAnchor: [dc / 2, dc / 2] }), keyboard: false, interactive: false }).addTo(mapa);
        }
        cfg.p.forEach(function (p) {
          var cls = "pin-dot" + (p[2] ? " current" : " outro") + (cfg.cor === "branco" ? " branco" : "");
          var t = p[2] ? 20 : 12;
          L.marker([p[0], p[1]], { icon: L.divIcon({ className: "", html: '<span class="' + cls + '"></span>', iconSize: [t, t], iconAnchor: [t / 2, t / 2] }),
            keyboard: false, interactive: false, zIndexOffset: p[2] ? 1000 : 0 }).addTo(mapa);
        });
      } else {
        var icone = exato ? L.divIcon({ className: "", html: '<span class="pin-dot"></span>', iconSize: [20, 20], iconAnchor: [10, 10] })
                          : L.divIcon({ className: "", html: '<span class="muni-circle">1</span>', iconSize: [44, 44], iconAnchor: [22, 22] });
        L.marker([lat, lng], { icon: icone, keyboard: false, interactive: false }).addTo(mapa);
      }
      mapa.once("click", function () { mapa.scrollWheelZoom.enable(); });
    }).catch(function () { el.textContent = "Não foi possível carregar o mapa agora."; });
  }
  var fichas = document.querySelectorAll("[data-mapa-ficha]");
  if ("IntersectionObserver" in window) {
    var obsF = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) { if (en.isIntersecting) { obsF.unobserve(en.target); iniciarFicha(en.target); } });
    }, { rootMargin: "300px" });
    fichas.forEach(function (b) { obsF.observe(b); });
  } else fichas.forEach(iniciarFicha);

  /* O mapa só é baixado quando o bloco chega perto da área visível */
  window.CircuitoMapa = { iniciar: iniciar };
  var blocos = document.querySelectorAll("[data-mapa]:not([data-mapa=explore])");
  if ("IntersectionObserver" in window) {
    var obs = new IntersectionObserver(function (ents) {
      ents.forEach(function (en) { if (en.isIntersecting) { obs.unobserve(en.target); iniciar(en.target); } });
    }, { rootMargin: "300px" });
    blocos.forEach(function (b) { obs.observe(b); });
  } else blocos.forEach(iniciar);
})();
