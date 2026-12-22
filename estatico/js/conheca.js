/* Circuito do Vinil BR 2027 · Conheça (operação 3.4)
   Listagens: busca, UF, município, classificação dos bares, Lista ou Mapa, etiquetas, contagem, agrupamento por
   município, "Carregar mais registros" e Perto de mim (só lojas físicas e bares, só pontos exatos).
   Estado no endereço (?q=&uf=&cidade=&classe=&modo=); a localização do visitante nunca vai para o endereço.
   Capa: com uma cidade escolhida no cabeçalho, as lojas em destaque giram dentro da cidade. */
(function () {
  "use strict";
  var RAIZ = document.documentElement.getAttribute("data-base") || "/";
  var LOTE = 20;
  var ROT_CLASSE = { "Listening Bar": "Listening Bars", "Hi-Fi Bar/Café": "Hi-Fi Bars/Cafés", "Vinyl Spot": "Vinyl Spots" };
  var TAG_BAR = { "Listening Bar": "LISTENING BAR", "Hi-Fi Bar/Café": "HI-FI BAR/CAFÉ", "Vinyl Spot": "VINYL SPOT" };
  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function norm(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function distKm(a, b, c, d) { var R = 6371, p = Math.PI / 180, x = (c - a) * p, y = (d - b) * p;
    var h = Math.sin(x / 2) * Math.sin(x / 2) + Math.cos(a * p) * Math.cos(c * p) * Math.sin(y / 2) * Math.sin(y / 2); return 2 * R * Math.asin(Math.sqrt(h)); }
  function cidadeSalva() { try { var c = JSON.parse(localStorage.getItem("circuito-cidade") || "null"); return c && c.ibge ? c : null; } catch (x) { return null; } }

  /* Mesma marcação da linha gerada no servidor (componente linha_registro) */
  function linha(r) {
    var tag = r.k === "bares" && TAG_BAR[r.t] ? '<span class="bar-tag">' + TAG_BAR[r.t] + "</span>" : "";
    var seg = (r.k === "lojas" || r.k === "bares") && r.e ? '<span class="meta">' + esc(r.e) + "</span>" : '<span class="meta"><span class="mono">' + esc(r.c) + " · " + esc(r.uf) + "</span></span>";
    var lk = (r.i ? '<a class="row-link" href="' + esc(r.i) + '" target="_blank" rel="noopener noreferrer" aria-label="Instagram de ' + esc(r.n) + ' (abre em nova aba)">INSTAGRAM</a>' : "") +
      (r.s ? '<a class="row-link" href="' + esc(r.s) + '" target="_blank" rel="noopener noreferrer" aria-label="Site de ' + esc(r.n) + ' (abre em nova aba)">SITE</a>' : "");
    var links = lk ? '<span class="row-links">' + lk + "</span>" : "";
    var lado = r._d != null ? '<span class="row-side"><span class="dist">' + (r._d < 10 ? r._d.toFixed(1).replace(".", ",") : Math.round(r._d)) + " km</span></span>" : "";
    return '<div class="row"><div class="row-body' + (links ? " has-links" : "") + '"><a class="row-main" href="' + RAIZ + r.u + '">' + tag +
      '<span class="name">' + esc(r.n) + "</span>" + seg + "</a>" + links + "</div>" + lado + "</div>";
  }

  /* ---------- Capa: rodízio dentro da cidade escolhida ---------- */
  var capa = document.querySelector("[data-capa-conheca]");
  if (capa) {
    var cid = cidadeSalva();
    if (cid) {
      fetch(RAIZ + "dados/conheca/lojas.json").then(function (r) { return r.json(); }).then(function (j) {
        var sel = window.CircuitoDestaquesCidade(j.registros, cid.ibge, j.meta.hoje);
        if (!sel.length) return;
        capa.querySelector("[data-destaques]").innerHTML = sel.map(linha).join("");
        capa.querySelector("[data-escopo-destaque]").textContent = cid.nome + ", " + cid.uf;
      }).catch(function () {});
    }
    return;
  }

  /* ---------- Listagens ---------- */
  var sec = document.querySelector("[data-conheca]");
  if (!sec) return;
  var rota = sec.getAttribute("data-rota");
  var el = {
    q: sec.querySelector("#fq"), uf: sec.querySelector("#fuf"), cidade: sec.querySelector("#fcidade"), classe: sec.querySelector("#fclasse"),
    modos: sec.querySelectorAll("[data-modo]"), contagem: sec.querySelector("[data-contagem]"), chips: sec.querySelector("[data-chips]"),
    lista: sec.querySelector("[data-lista]"), linhas: sec.querySelector("[data-linhas]"), vazio: sec.querySelector("[data-vazio]"),
    areaMapa: sec.querySelector("[data-area-mapa]"), perto: sec.querySelector("[data-perto-conheca]"), painel: sec.querySelector("[data-painel-perto]"),
    ref: sec.querySelector("#fref"), fora: sec.querySelector("[data-perto-fora]"), cartoes: sec.querySelectorAll("[data-classe]")
  };
  var bloco = el.areaMapa.querySelector("[data-mapa]");
  var dados = null, mostrados = LOTE, mapaIniciado = false, perto = null;
  var CHAVE_SEM = "circuito-conheca-sem-cidade";
  var estado = lerEndereco();

  function lerEndereco() {
    var p = new URLSearchParams(location.search);
    var e = { q: p.get("q") || "", uf: p.get("uf") || "", cidade: p.get("cidade") || "", classe: p.get("classe") || "", modo: p.get("modo") === "mapa" ? "mapa" : "lista" };
    var sem = false; try { sem = sessionStorage.getItem(CHAVE_SEM) === "1"; } catch (x) {}
    if (!sem && !p.has("q") && !p.has("uf") && !p.has("cidade") && !p.has("classe")) { var c = cidadeSalva(); if (c) e.cidade = String(c.ibge); }
    return e;
  }
  function semCidade() { try { sessionStorage.setItem(CHAVE_SEM, "1"); } catch (x) {} }
  function gravarEndereco(subst) {
    var p = new URLSearchParams();
    ["q", "uf", "cidade", "classe"].forEach(function (k) { if (estado[k]) p.set(k, estado[k]); });
    if (estado.modo === "mapa") p.set("modo", "mapa");
    try { history[subst ? "replaceState" : "pushState"](null, "", location.pathname + (p.toString() ? "?" + p.toString() : "")); } catch (x) {}
  }
  function nomeMun(cod) { var m = dados.municipios[String(cod)]; return m ? m[0] + ", " + m[1] : ""; }

  function filtrados() {
    var q = norm(estado.q);
    var l = dados.registros.filter(function (r) {
      if (perto && r.la == null) return false;
      if (q && norm(r.n + " " + r.c + " " + (r.t || "")).indexOf(q) < 0) return false;
      if (estado.uf && r.uf !== estado.uf) return false;
      if (estado.cidade && String(r.m) !== estado.cidade) return false;
      if (estado.classe && r.t !== estado.classe) return false;
      return true;
    });
    l.forEach(function (r) { r._d = perto ? distKm(perto.lat, perto.lng, r.la, r.lo) : null; });
    if (perto) l.sort(function (a, b) { return a._d - b._d; });
    return l;
  }

  function agrupar(lista) {
    if (perto) return '<div class="rows">' + lista.map(linha).join("") + "</div>";
    var cont = {}; filtrados().forEach(function (r) { cont[r.m] = (cont[r.m] || 0) + 1; });
    var h = "", atual = null;
    lista.forEach(function (r) {
      if (r.m !== atual) {
        if (atual !== null) h += "</div>";
        atual = r.m;
        h += '<div class="group-head"><h3>' + esc(r.c) + ", " + esc(r.uf) + "</h3><span>" + cont[r.m] + (cont[r.m] === 1 ? " registro" : " registros") + '</span></div><div class="rows">';
      }
      h += linha(r);
    });
    return h + (atual !== null ? "</div>" : "");
  }

  function preencher() {
    var ufs = {}; dados.registros.forEach(function (r) { ufs[r.uf] = 1; });
    el.uf.innerHTML = '<option value="">Todas</option>' + Object.keys(ufs).sort().map(function (u) { return '<option value="' + u + '"' + (estado.uf === u ? " selected" : "") + ">" + u + "</option>"; }).join("");
    var cids = {}; dados.registros.forEach(function (r) { if (!estado.uf || r.uf === estado.uf) cids[r.m] = r; });
    el.cidade.innerHTML = '<option value="">Todos</option>' + Object.keys(cids).map(function (k) { return cids[k]; }).sort(function (a, b) { return a.c.localeCompare(b.c, "pt-BR"); })
      .map(function (r) { return '<option value="' + r.m + '"' + (estado.cidade === String(r.m) ? " selected" : "") + ">" + esc(r.c) + ", " + r.uf + "</option>"; }).join("");
    if (el.classe) el.classe.value = estado.classe;
    el.q.value = estado.q;
    if (el.ref && !el.ref.options.length) {
      el.ref.innerHTML = Object.keys(dados.municipios).map(function (k) { return [k, dados.municipios[k]]; })
        .sort(function (a, b) { return a[1][0].localeCompare(b[1][0], "pt-BR"); })
        .map(function (x) { return '<option value="' + x[0] + '">' + esc(x[1][0]) + ", " + x[1][1] + "</option>"; }).join("");
    }
  }

  function etiquetas() {
    var c = [];
    if (estado.q) c.push(["q", "Busca: " + estado.q]);
    if (estado.uf) c.push(["uf", "UF: " + estado.uf]);
    if (estado.cidade) c.push(["cidade", "Município: " + nomeMun(estado.cidade)]);
    if (estado.classe) c.push(["classe", "Classificação: " + (ROT_CLASSE[estado.classe] || estado.classe)]);
    if (perto) c.push(["perto", "Perto de mim: " + perto.rotulo]);
    el.chips.innerHTML = c.length ? c.map(function (x) {
      return '<button type="button" class="chip" data-remover="' + x[0] + '" aria-label="Remover filtro ' + esc(x[1]) + '">' + esc(x[1]) + '<span class="x" aria-hidden="true">×</span></button>';
    }).join("") + '<button type="button" class="clear-all" data-limpar>Limpar todos os filtros</button>' : "";
  }

  function render(focoNovo) {
    var lista = filtrados(), m = dados.meta;
    el.contagem.innerHTML = "<b>" + lista.length + "</b> " + esc(lista.length === 1 ? m.singular : m.plural) + (perto ? " · " + (lista.length === 1 ? m.ordenado : m.ordenados) + " por distância" : "");
    etiquetas();
    el.cartoes.forEach(function (b) {
      var ativo = b.getAttribute("data-classe") === estado.classe;
      b.setAttribute("aria-pressed", String(ativo));
      var n = dados.registros.filter(function (r) { return r.t === b.getAttribute("data-classe"); }).length;
      b.querySelector(".act").textContent = ativo ? "Filtro ativo, toque para limpar" : "Filtrar · " + n + (n === 1 ? " registro" : " registros");
    });
    /* Mesma classificação na linha de filtros do mapa da seção Bares de Escuta */
    var sub = sec.querySelector("[data-subfiltros]");
    if (sub && el.cartoes.length) {
      var tipos = [].map.call(el.cartoes, function (b) { return b.getAttribute("data-classe"); });
      sub.innerHTML = [""].concat(tipos).map(function (t) {
        var n = dados.registros.filter(function (r) { return !t || r.t === t; }).length;
        return '<button type="button" class="m-sub" data-subfiltro="' + esc(t) + '" aria-pressed="' + (estado.classe === t) + '">' + esc(t || "Todos os bares") + '<span class="n">' + n + "</span></button>";
      }).join("");
    }
    if (el.perto) el.perto.setAttribute("aria-pressed", String(!!perto));
    el.modos.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-modo") === estado.modo)); });
    var emMapa = estado.modo === "mapa";
    el.vazio.hidden = !!lista.length || emMapa;
    el.lista.hidden = !lista.length || emMapa;
    el.areaMapa.hidden = !emMapa;
    if (emMapa) { atualizarMapa(); return; }
    var antes = el.linhas.querySelectorAll(".row").length;
    el.linhas.innerHTML = agrupar(lista.slice(0, mostrados));
    var mais = el.lista.querySelector(".load-more"); if (mais) mais.remove();
    if (lista.length > mostrados) el.lista.insertAdjacentHTML("beforeend", '<div class="load-more"><button class="btn ghost" type="button" data-carregar>Carregar mais registros</button><span class="shown">Mostrando ' + mostrados + " de " + lista.length + " registros</span></div>");
    else if (lista.length > LOTE) el.lista.insertAdjacentHTML("beforeend", '<div class="load-more"><span class="shown">Mostrando todos os ' + lista.length + " registros</span></div>");
    if (focoNovo) { var nova = el.linhas.querySelectorAll(".row")[antes]; if (nova) { nova.setAttribute("tabindex", "-1"); nova.focus({ preventScroll: true }); } }
  }

  function atualizarMapa() {
    bloco._fonte = function () { return filtrados().map(function (r) { return { c: r.k, n: r.n, u: r.u, m: r.m, la: r.la, lo: r.lo, i: r.i, s: r.s, e: r.e, t: r.k === "bares" ? TAG_BAR[r.t] : "" }; }); };
    bloco._nmax = function () { return dados.meta.escala; };
    bloco._geo = function () { return !!(estado.uf || estado.cidade); };
    bloco._perto = function () { return perto; };
    if (!mapaIniciado) {
      mapaIniciado = true;
      var cat = {}; cat[dados.meta.chave] = dados.meta.rotulo;
      bloco._dados = { municipios: dados.municipios, registros: [], categorias: cat };
      if (window.CircuitoMapa) window.CircuitoMapa.iniciar(bloco);
    } else if (bloco._redesenhar) { bloco._ajustar(); bloco._redesenhar(); }
  }

  function aplicar(subst) { mostrados = LOTE; preencher(); render(false); gravarEndereco(subst); }

  /* Perto de mim: localização do aparelho; sem ela, município de referência (sede do IBGE) */
  function ativarPerto(lat, lng, rotulo, codRef) {
    /* Conheça v1.6: ao ativar, a página passa para o modo Lista. A localização fica só na memória da página. */
    perto = { lat: lat, lng: lng, rotulo: rotulo, voce: !codRef };
    if (estado.modo !== "lista") { estado.modo = "lista"; gravarEndereco(true); }
    el.painel.hidden = true;
    if (codRef) {
      var fora = dados.registros.filter(function (r) { return String(r.m) === String(codRef) && r.la == null; }).length;
      el.fora.hidden = !fora;
      el.fora.textContent = fora ? fora + (fora === 1 ? " registro" : " registros") + " de " + nomeMun(codRef) + " sem localização exata " + (fora === 1 ? "fica" : "ficam") + " fora da ordenação por distância." : "";
    } else el.fora.hidden = true;
    mostrados = LOTE; render(false);
  }
  if (el.perto) el.perto.addEventListener("click", function () {
    if (perto) { perto = null; el.fora.hidden = true; render(false); return; }
    if (!navigator.geolocation) { el.painel.hidden = false; return; }
    el.contagem.textContent = "Buscando sua localização…";
    navigator.geolocation.getCurrentPosition(function (pos) { ativarPerto(pos.coords.latitude, pos.coords.longitude, "sua localização", null); },
      function () { render(false); el.painel.hidden = false; }, { timeout: 20000, maximumAge: 300000 });
  });
  sec.addEventListener("click", function (ev) {
    if (ev.target.closest("[data-perto-aplicar]")) { var k = el.ref.value, m = dados.municipios[k]; if (m) ativarPerto(m[2], m[3], m[0] + ", " + m[1], k); return; }
    if (ev.target.closest("[data-perto-cancelar]")) { el.painel.hidden = true; return; }
    if (ev.target.closest("[data-vazio] a.btn")) { ev.preventDefault(); limpar(); return; }
    var subf = ev.target.closest("[data-subfiltro]");
    if (subf) { estado.classe = subf.getAttribute("data-subfiltro"); aplicar(false); return; }
    var card = ev.target.closest("[data-classe]");
    if (card) { var v = card.getAttribute("data-classe"); estado.classe = estado.classe === v ? "" : v; aplicar(false); return; }
    var alvo = ev.target.closest("[data-remover],[data-limpar],[data-carregar]");
    if (!alvo) return;
    if (alvo.hasAttribute("data-carregar")) { mostrados += LOTE; render(true); return; }
    if (alvo.hasAttribute("data-limpar")) { limpar(); return; }
    var r = alvo.getAttribute("data-remover");
    if (r === "perto") { perto = null; el.fora.hidden = true; render(false); return; }
    estado[r] = ""; if (r === "uf") estado.cidade = "";
    if (r === "uf" || r === "cidade") semCidade();
    aplicar(false);
  });
  function limpar() { estado.q = estado.uf = estado.cidade = estado.classe = ""; perto = null; el.fora.hidden = true; semCidade(); aplicar(false); }
  var espera = null;
  el.q.addEventListener("input", function () { clearTimeout(espera); espera = setTimeout(function () { estado.q = el.q.value.trim(); mostrados = LOTE; render(false); gravarEndereco(true); }, 250); });
  el.uf.addEventListener("change", function () { estado.uf = el.uf.value; estado.cidade = ""; aplicar(false); });
  el.cidade.addEventListener("change", function () { estado.cidade = el.cidade.value; aplicar(false); });
  if (el.classe) el.classe.addEventListener("change", function () { estado.classe = el.classe.value; aplicar(false); });
  el.modos.forEach(function (b) { b.addEventListener("click", function () { estado.modo = b.getAttribute("data-modo"); render(false); gravarEndereco(false); }); });
  window.addEventListener("popstate", function () { estado = lerEndereco(); mostrados = LOTE; preencher(); render(false); });

  fetch(RAIZ + "dados/conheca/" + rota + ".json").then(function (r) { if (!r.ok) throw new Error(); return r.json(); }).then(function (j) {
    dados = j;
    var padrao = !estado.q && !estado.uf && !estado.cidade && !estado.classe && estado.modo === "lista";
    preencher();
    if (padrao) render(false); else aplicar(true);
  }).catch(function () { /* sem os dados, a lista pronta no HTML continua visível */ });
})();
