/* Circuito do Vinil BR 2027 · Participe (operações 6.1 e 6.3)
   Formulários de novo registro, correção e pauta: categorias, sugestão de município, registro identificado pela ficha,
   validação, confirmação e falha na mesma página. Nada é gravado no aparelho.
   Envio (6.3): JSON em texto simples para o Apps Script, que só responde "recebido" depois de gravar. Antes do envio,
   a página pede ao script uma ficha assinada, ligada ao ID do envio, que mede o tempo mínimo no relógio do servidor.
   Sem endereço configurado: falha, nunca uma confirmação falsa. No endereço de testes, ?simular= mostra os estados sem gravar. */
(function () {
  "use strict";
  var raiz = document.documentElement.getAttribute("data-base") || "/";
  var form = document.getElementById("pt-form");
  var cfgEl = document.getElementById("pt-config");
  if (!form || !cfgEl) return;
  var cfg = JSON.parse(cfgEl.textContent);
  var tipo = form.getAttribute("data-formulario");
  var params = new URLSearchParams(window.location.search);
  var abertoEm = Date.now();
  var idEnvio = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(abertoEm) + "-" + Math.random().toString(36).slice(2, 10);
  var ultimoPayload = null;
  var $ = function (id) { return document.getElementById(id); };

  /* ---------- categorias do novo registro ---------- */
  var CODIGOS = cfg.categorias.map(function (c) { return c[0]; });
  function rotuloCategoria(cod) { for (var i = 0; i < cfg.categorias.length; i++) if (cfg.categorias[i][0] === cod) return cfg.categorias[i][1]; return ""; }
  function aplicarCategoria(cod) {
    if (CODIGOS.indexOf(cod) < 0) cod = "feira";
    $("pt-categoria").value = cod;
    form.querySelectorAll(".pt-cat[data-cat]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-cat") === cod)); });
    form.querySelectorAll("[data-cats]").forEach(function (div) {
      var vale = div.getAttribute("data-cats").split(" ").indexOf(cod) >= 0;
      div.hidden = !vale;
      div.querySelectorAll("input,select,textarea").forEach(function (c) { c.disabled = !vale; if (!vale) limparErro(c); });
    });
  }
  if (tipo === "novo-registro") {
    form.querySelectorAll(".pt-cat[data-cat]").forEach(function (b) {
      b.addEventListener("click", function () { aplicarCategoria(b.getAttribute("data-cat")); });
    });
    aplicarCategoria(params.get("categoria") || "feira");
  }

  /* ---------- sugestão de município (lista do IBGE, baixada só quando a pessoa começa a digitar) ----------
     Revisão 2 da 6.3: a lista de sugestões só recebe os municípios que combinam com o que foi digitado (a partir de
     2 letras, no máximo 12), em vez de todos os da UF de uma vez. Com centenas de opções, o iPhone travava o campo. */
  var municipios = null, pedindo = false, indice = {}, agendado = 0, MAX_SUGESTOES = 12;
  function normal(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  function preencherLista() {
    var uf = $("pt-uf") ? $("pt-uf").value : "", lista = $("pt-municipios");
    if (!lista) return;
    lista.textContent = "";
    if (!municipios || !uf || !municipios[uf]) return;
    var q = normal($("pt-municipio").value.trim());
    if (q.length < 2) return;
    var nomes = indice[uf] || (indice[uf] = municipios[uf].map(function (n) { return [normal(n), n]; }));
    var inicio = [], meio = [];
    for (var i = 0; i < nomes.length && inicio.length < MAX_SUGESTOES; i++) {
      if (nomes[i][0].indexOf(q) === 0) inicio.push(nomes[i][1]);
      else if (meio.length < MAX_SUGESTOES && nomes[i][0].indexOf(q) > 0) meio.push(nomes[i][1]);
    }
    var frag = document.createDocumentFragment();
    inicio.concat(meio).slice(0, MAX_SUGESTOES).forEach(function (n) { var o = document.createElement("option"); o.value = n; frag.appendChild(o); });
    lista.appendChild(frag);
  }
  function agendarLista() { clearTimeout(agendado); agendado = setTimeout(preencherLista, 120); }
  function carregarMunicipios() {
    if (municipios || pedindo) return;
    pedindo = true;
    fetch(raiz + "dados/municipios-uf.json").then(function (r) { return r.json(); }).then(function (d) { municipios = d; preencherLista(); })
      .catch(function () { pedindo = false; });
  }
  if ($("pt-municipio")) {
    $("pt-municipio").addEventListener("focus", carregarMunicipios);
    $("pt-municipio").addEventListener("input", function () { carregarMunicipios(); agendarLista(); });
    $("pt-uf").addEventListener("change", preencherLista);
  }

  /* ---------- correção: registro identificado pelo ?id= da ficha ---------- */
  function preencherRegistro(r, cats) {
    var dl = $("pt-id-dados"); dl.textContent = "";
    var cat = cats[r.k] || "";
    var linhas = [["Nome", r.n], ["Categoria", cat], ["Município", r.c], ["UF", r.uf], ["Endereço", r.e || r.l || ""]];
    linhas.forEach(function (l) {
      if (!l[1]) return;
      var dt = document.createElement("dt"), dd = document.createElement("dd");
      dt.textContent = l[0]; dd.textContent = l[1]; dl.appendChild(dt); dl.appendChild(dd);
    });
    $("pt-id-registro").value = r.u;
    $("pt-nome").value = r.n || "";
    if (r.uf) { $("pt-uf").value = r.uf; preencherLista(); }
    $("pt-municipio").value = r.c || "";
    var sel = $("pt-categoria_registro");
    for (var i = 0; i < sel.options.length; i++) if (sel.options[i].text === cat) sel.selectedIndex = i;
    $("pt-id-escolha").hidden = true;
  }
  if (tipo === "correcao" && params.get("id")) {
    var id = params.get("id"), catParam = params.get("categoria");
    fetch(raiz + "dados/busca.json").then(function (r) { return r.json(); }).then(function (d) {
      var nomes = {}; d.categorias.forEach(function (c) { nomes[c[0]] = c[1]; });
      var rotas = {}; cfg.categorias.forEach(function (c) { rotas[c[0]] = c[2]; });
      var achados = d.registros.filter(function (r) {
        if (r.k === "leia") return false;
        var p = r.u.split("/");
        return p[p.length - 2] === id && (!catParam || !rotas[catParam] || p[0] === rotas[catParam]);
      });
      if (!achados.length) return;  // registro removido: formulário vazio, sem erro
      // rótulos do formulário (Feira de vinil, Loja física...) a partir da rota de cada categoria
      var cats = {}; d.categorias.forEach(function (c) { cfg.categorias.forEach(function (k) { if (c[2] === k[2] + "/") cats[c[0]] = k[1]; }); });
      $("pt-identificado").hidden = false;
      if (achados.length === 1) { preencherRegistro(achados[0], cats); return; }
      var grupo = $("pt-id-escolha").querySelector(".pt-cats");
      achados.forEach(function (r) {
        var b = document.createElement("button");
        b.type = "button"; b.className = "pt-cat"; b.setAttribute("aria-pressed", "false");
        b.textContent = (cats[r.k] || nomes[r.k]) + ": " + r.n;
        b.addEventListener("click", function () { preencherRegistro(r, cats); grupo.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); }); $("pt-id-escolha").hidden = false; });
        grupo.appendChild(b);
      });
      $("pt-id-escolha").hidden = false;
    }).catch(function () {});
  }

  /* ---------- normalização ---------- */
  function siteCompleto(v) { v = v.trim(); return v && !/^https?:\/\//i.test(v) ? "https://" + v : v; }
  function perfilInstagram(v) {
    v = v.trim(); if (!v) return "";
    var m = v.match(/^(?:https?:\/\/)?(?:www\.)?instagram\.com\/([A-Za-z0-9._]+)/i);
    var p = m ? m[1] : v.replace(/^@/, "").split(/[\s/?]/)[0];
    return /^[A-Za-z0-9._]{1,30}$/.test(p) ? "https://www.instagram.com/" + p + "/" : null;
  }
  ["pt-site", "pt-fonte", "pt-link_pagina"].forEach(function (id) {
    var el = $(id); if (el) el.addEventListener("blur", function () { el.value = siteCompleto(el.value); });
  });

  /* ---------- validação ---------- */
  var URL_OK = /^https?:\/\/[^\s.\/]+\.[^\s]+$/i, EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  function rotulo(c) { var l = form.querySelector('label[for="' + c.id + '"]'); return l ? l.childNodes[0].textContent.trim() : c.name; }
  function marcarErro(c, msg) {
    c.setAttribute("aria-invalid", "true");
    var s = $(c.id + "-erro"); s.textContent = msg; s.hidden = false;
    var d = (c.getAttribute("aria-describedby") || "").split(" ").filter(Boolean);
    if (d.indexOf(s.id) < 0) { d.unshift(s.id); c.setAttribute("aria-describedby", d.join(" ")); }
  }
  function limparErro(c) {
    if (!c.id) return;
    c.removeAttribute("aria-invalid");
    var s = $(c.id + "-erro"); if (s) { s.hidden = true; s.textContent = ""; }
    var d = (c.getAttribute("aria-describedby") || "").split(" ").filter(function (x) { return x && x !== c.id + "-erro"; });
    if (d.length) c.setAttribute("aria-describedby", d.join(" ")); else c.removeAttribute("aria-describedby");
  }
  function campos() { return Array.prototype.filter.call(form.querySelectorAll(".pt-campos input,.pt-campos select,.pt-campos textarea"), function (c) { return !c.disabled; }); }
  function validar() {
    var erros = [];
    campos().forEach(function (c) {
      limparErro(c);
      var v = c.value.trim(), msg = "", lim = +c.getAttribute("data-limite");
      if (c.required && !v) msg = "Preencha este campo.";
      else if (v && lim && v.length > lim) msg = "Use no máximo " + lim.toLocaleString("pt-BR") + " caracteres.";
      else if (v && c.name === "email" && !EMAIL_OK.test(v)) msg = "Confira o e-mail: falta o arroba ou o domínio.";
      else if (v && (c.name === "site" || c.name === "fonte" || c.name === "link_pagina") && !URL_OK.test(siteCompleto(v))) msg = "Confira o endereço, por exemplo www.exemplo.com.br.";
      else if (v && c.name === "instagram" && perfilInstagram(v) === null) msg = "Use @perfil ou o link do perfil.";
      else if (v && c.name === "data_fim" && $("pt-data_inicio").value && v < $("pt-data_inicio").value) msg = "A data de término não pode ser anterior à de início.";
      else if (v && c.name === "links") {
        var ls = v.split(/\n+/).map(function (x) { return x.trim(); }).filter(Boolean);
        if (ls.length > cfg.maxLinks) msg = "Envie no máximo " + cfg.maxLinks + " links.";
        else if (ls.some(function (x) { return !URL_OK.test(siteCompleto(x)); })) msg = "Confira os links: um endereço por linha.";
      }
      if (msg) { marcarErro(c, msg); erros.push(c); }
    });
    var caixa = $("pt-resumo-erros"), ul = caixa.querySelector("ul");
    ul.textContent = "";
    if (!erros.length) { caixa.hidden = true; return true; }
    erros.forEach(function (c) {
      var li = document.createElement("li"), a = document.createElement("a");
      a.href = "#" + c.id; a.textContent = rotulo(c) + ": " + $(c.id + "-erro").textContent;
      a.addEventListener("click", function (ev) { ev.preventDefault(); c.focus(); });
      li.appendChild(a); ul.appendChild(li);
    });
    caixa.hidden = false; caixa.focus();
    return false;
  }
  form.addEventListener("input", function (ev) { if (ev.target.getAttribute("aria-invalid")) limparErro(ev.target); });

  /* ---------- envio ---------- */
  function montar() {
    var dados = {}, resumo = [];
    campos().forEach(function (c) {
      var v = c.value.trim(); if (!v) return;
      if (c.name === "site" || c.name === "fonte" || c.name === "link_pagina") v = siteCompleto(v);
      if (c.name === "instagram") v = perfilInstagram(v);
      if (c.name === "links") v = v.split(/\n+/).map(function (x) { return siteCompleto(x.trim()); }).filter(Boolean).join("\n");
      dados[c.name] = v; resumo.push([rotulo(c), v]);
    });
    // Origem (Revisão 2 da 6.3): sempre preenchida. Página do Circuito de onde a pessoa veio ("lojas (ficha)", "feiras",
    // "participe", "inicio"); "externo: endereço" quando veio de outro site; "direto" sem página anterior
    // (endereço digitado, favorito, link aberto em outro aplicativo ou nova aba).
    var origem = "", FICHAS = ["feiras", "lojas", "lojas-online", "bares-de-escuta", "organizadores", "leiloes", "fabricantes"];
    try {
      var ref = new URL(document.referrer);
      if (ref.origin === location.origin) {
        var partes = ref.pathname.slice(raiz.length).split("/").filter(Boolean);
        origem = !partes.length ? "inicio" : (FICHAS.indexOf(partes[0]) >= 0 && partes.length > 1 ? partes[0] + " (ficha)" : partes[0]);
      } else origem = "externo: " + ref.hostname.replace(/^www\./, "");
    } catch (e) {}
    origem = origem || params.get("origem") || "direto";
    var cat = tipo === "novo-registro" ? $("pt-categoria").value : (tipo === "correcao" ? ($("pt-categoria_registro").value || "") : "");
    if (tipo === "novo-registro") resumo.unshift(["Categoria", rotuloCategoria(cat)]);
    return { payload: { formulario: tipo, categoria: cat, id_envio: idEnvio, aberto_em: abertoEm, origem: origem,
      id_registro: $("pt-id-registro") ? $("pt-id-registro").value : "", campos: dados, website: $("pt-website").value }, resumo: resumo };
  }
  function estado(qual, simulado) {
    form.hidden = qual !== "form";
    $("pt-confirmacao").hidden = qual !== "ok";
    $("pt-falha").hidden = qual !== "falha";
    $("pt-simulado").hidden = !(qual === "ok" && simulado);
    $("pt-simulado-falha").hidden = !(qual === "falha" && simulado);
    var alvo = qual === "ok" ? $("pt-confirmacao") : qual === "falha" ? $("pt-falha") : null;
    if (alvo) { alvo.scrollIntoView({ block: "start" }); alvo.focus(); }
  }
  function ocupado(sim) {
    // Revisão 3: o envio inicial e a nova tentativa mostram "Enviando…" no botão usado, ficam desabilitados e são anunciados
    [$("pt-enviar"), $("pt-tentar")].forEach(function (b) {
      if (!b.getAttribute("data-texto")) b.setAttribute("data-texto", b.textContent);
      b.disabled = sim;
      b.textContent = sim ? "Enviando…" : b.getAttribute("data-texto");
      if (sim) b.setAttribute("aria-busy", "true"); else b.removeAttribute("aria-busy");
    });
    // região de anúncio visível no momento: a do formulário ou a da tela de falha (a do formulário fica oculta junto com ele)
    $("pt-status").textContent = sim && !form.hidden ? "Enviando" : "";
    $("pt-status-falha").textContent = sim && form.hidden ? "Enviando nova tentativa" : "";
  }
  function resposta(m) {
    var s = (m.payload.formulario === "novo-registro" ? "Novo registro" : m.payload.formulario === "correcao" ? "Correção" : "Sugestão de pauta");
    $("pt-resumo-tipo").textContent = s;
    var dl = $("pt-resumo-dados"); dl.textContent = "";
    m.resumo.forEach(function (l) { var dt = document.createElement("dt"), dd = document.createElement("dd"); dt.textContent = l[0]; dd.textContent = l[1]; dl.appendChild(dt); dl.appendChild(dd); });
  }
  /* Ficha do envio (6.3): pedida ao script na primeira interação com o formulário (ou no envio, se ainda não houver),
     ligada ao ID do envio e assinada pelo servidor. O script só aceita o envio 3 segundos depois de emitir a ficha;
     a página espera o que faltar, para que uma pessoa nunca seja barrada. */
  var simulando = !cfg.envio || (cfg.teste && !!params.get("simular"));
  var fichas = {}, FICHA_ESPERA = 3200, FICHA_VALIDADE = 12 * 3600 * 1000;
  function comPrazo(url, opcoes) {
    var ctl = window.AbortController ? new AbortController() : null;
    var relogio = setTimeout(function () { if (ctl) ctl.abort(); }, cfg.tempoLimite * 1000);
    if (ctl) opcoes.signal = ctl.signal;
    return fetch(url, opcoes).then(function (r) { return r.json(); })
      .then(function (d) { clearTimeout(relogio); return d; }, function (erro) { clearTimeout(relogio); throw erro; });
  }
  function pedirFicha(id) {
    var f = fichas[id];
    if (f && (f.promessa || Date.now() - f.obtidaEm < FICHA_VALIDADE)) return f.promessa || Promise.resolve(f);
    f = fichas[id] = {};
    f.promessa = comPrazo(cfg.envio + "?acao=ficha&id=" + encodeURIComponent(id), { method: "GET" }).then(function (d) {
      if (!d || typeof d.ficha !== "string") throw new Error("ficha");
      f.valor = d.ficha; f.obtidaEm = Date.now(); f.promessa = null;
      return f;
    }, function (erro) { delete fichas[id]; throw erro; });
    return f.promessa;
  }
  if (!simulando) {
    var antecipar = function () { form.removeEventListener("focusin", antecipar); pedirFicha(idEnvio).catch(function () {}); };
    form.addEventListener("focusin", antecipar);
  }
  function enviar(m) {
    ocupado(true);
    function fim(ok, simulado) {
      ocupado(false);
      if (ok) {
        resposta(m); estado("ok", simulado);
        // Operação 7.2: evento de contribuição, sem dado pessoal, só com aceite (consentimento.js decide) e só em envio real
        if (!simulado && window.circuitoMedicao) window.circuitoMedicao.evento("contribuicao_participe",
          { formulario: m.payload.formulario || "", categoria: m.payload.categoria || "" });
      } else estado("falha", simulado);
    }
    if (simulando) {
      if (!cfg.teste) { fim(false, false); return; }  // sem endereço fora do ambiente de testes: nunca confirmar
      var sim = params.get("simular");
      setTimeout(function () { fim(sim !== "erro" && sim !== "demora", true); }, sim === "demora" ? cfg.tempoLimite * 1000 : 700);
      return;
    }
    var id = m.payload.id_envio;
    pedirFicha(id).then(function (f) {
      m.payload.ficha = f.valor;
      return new Promise(function (pronto) { setTimeout(pronto, Math.max(0, FICHA_ESPERA - (Date.now() - f.obtidaEm))); });
    }).then(function () {
      return comPrazo(cfg.envio, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify(m.payload) });
    }).then(function (d) {
      if (d && d.erro === "ficha") delete fichas[id];  // ficha recusada ou vencida: a nova tentativa pede outra, com o mesmo ID
      fim(!!(d && d.recebido === true), false);
    }).catch(function () { fim(false, false); });
  }
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    if ($("pt-enviar").disabled || !validar()) return;
    var m = montar();
    if (ultimoPayload && JSON.stringify(m.payload.campos) !== JSON.stringify(ultimoPayload.payload.campos)) {
      idEnvio = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()) + "-" + Math.random().toString(36).slice(2, 10);
      m.payload.id_envio = idEnvio;  // conteúdo revisado depois de uma falha: é outro envio
    }
    ultimoPayload = m;
    enviar(ultimoPayload);
  });
  $("pt-tentar").addEventListener("click", function () { if (ultimoPayload && !$("pt-tentar").disabled) enviar(ultimoPayload); });  // mesmo ID do envio
  $("pt-revisar").addEventListener("click", function () { estado("form"); $("pt-enviar").focus(); });
})();
