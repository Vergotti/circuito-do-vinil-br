/* Circuito do Vinil BR 2027 · Explore (operação 3.3)
   Abas, busca, UF, município, período, Lista ou Mapa, etiquetas removíveis, contagem e "Carregar mais feiras".
   O estado fica no endereço (?aba=&q=&uf=&cidade=&periodo=&modo=), para compartilhar o link, usar o Voltar e medir no GA4.
   A aba Próximas chega pronta no HTML; Realizadas só é baixada quando aberta. */
(function () {
  "use strict";
  var sec = document.querySelector("[data-explore]");
  if (!sec) return;
  var RAIZ = document.documentElement.getAttribute("data-base") || "/";
  var LOTE = 20;
  var MESES = "jan fev mar abr mai jun jul ago set out nov dez".split(" ");
  var SEMANA = "dom seg ter qua qui sex sáb".split(" ");
  var STATUS = { proxima: ["●", "Próxima"], recorrente: ["↻", "Recorrente"], prevista: ["◷", "Prevista"], realizada: ["✓", "Realizada"], adiada: ["▸", "Adiada"], cancelada: ["✕", "Cancelada"] };
  var ROTULO_ABA = { proximas: "próximas", recorrentes: "recorrentes", previstas: "previstas", realizadas: "realizadas" };

  var el = {
    tabs: sec.querySelectorAll("[data-aba]"), nota: sec.querySelector("[data-nota-aba]"), arquivo: sec.querySelector("[data-so-aba]"),
    q: sec.querySelector("#fq"), uf: sec.querySelector("#fuf"), cidade: sec.querySelector("#fcidade"), periodo: sec.querySelector("#fperiodo"),
    modos: sec.querySelectorAll("[data-modo]"), contagem: sec.querySelector("[data-contagem]"), chips: sec.querySelector("[data-chips]"),
    lista: sec.querySelector("[data-lista]"), linhas: sec.querySelector("[data-linhas]"), vazio: sec.querySelector("[data-vazio]"),
    areaMapa: sec.querySelector("[data-area-mapa]"), perto: sec.querySelector("[data-perto-feiras]")
  };
  var blocoMapa = el.areaMapa.querySelector("[data-mapa]");
  var dados = null, realizadas = null, mostrados = LOTE, mapaIniciado = false;
  var estado = lerEndereco();

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function norm(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }

  function lerEndereco() {
    var p = new URLSearchParams(location.search);
    var aba = p.get("aba");
    var e = { aba: ROTULO_ABA[aba] ? aba : "proximas", q: p.get("q") || "", uf: p.get("uf") || "", cidade: p.get("cidade") || "",
      periodo: p.get("periodo") || "", modo: p.get("modo") === "mapa" ? "mapa" : "lista" };
    /* Cidade escolhida no cabeçalho: vale como filtro de município só quando o endereço não traz nenhum filtro
       explícito, e não volta sozinha depois que o visitante a remove (etiqueta ou "Limpar todos os filtros")
       nesta navegação. A preferência do cabeçalho não muda. */
    var semCidade = false;
    try { semCidade = sessionStorage.getItem("circuito-explore-sem-cidade") === "1"; } catch (x) {}
    if (!semCidade && !p.has("q") && !p.has("uf") && !p.has("cidade") && !p.has("periodo")) {
      try { var c = JSON.parse(localStorage.getItem("circuito-cidade") || "null"); if (c && c.ibge) e.cidade = String(c.ibge); } catch (x) {}
    }
    return e;
  }
  function gravarEndereco(substituir) {
    var p = new URLSearchParams();
    if (estado.aba !== "proximas") p.set("aba", estado.aba);
    ["q", "uf", "cidade", "periodo"].forEach(function (k) { if (estado[k]) p.set(k, estado[k]); });
    if (estado.modo === "mapa") p.set("modo", "mapa");
    var url = location.pathname + (p.toString() ? "?" + p.toString() : "") + "#acervo";
    try { history[substituir ? "replaceState" : "pushState"](null, "", url); } catch (x) {}
  }

  function semCidadeNaSessao() { try { sessionStorage.setItem("circuito-explore-sem-cidade", "1"); } catch (x) {} }
  function registrosDaAba() { return estado.aba === "realizadas" ? (realizadas || []) : (dados[estado.aba] || []); }
  function opcoesPeriodo() { return dados.meta.periodos[estado.aba]; }
  function nomeMun(cod) { var m = dados.municipios[String(cod)]; return m ? m[0] : ""; }

  function filtrados() {
    var lista = registrosDaAba(), q = norm(estado.q), per = null;
    if (estado.periodo) (opcoesPeriodo() || []).forEach(function (o) { if (o[0] === estado.periodo) per = o; });
    return lista.filter(function (f) {
      if (q && norm(f.n + " " + f.c + " " + (f.o || "")).indexOf(q) < 0) return false;
      if (estado.uf && f.uf !== estado.uf) return false;
      if (estado.cidade && String(f.m) !== estado.cidade) return false;
      if (per && !(f.d && f.d >= per[2] && f.d <= per[3])) return false;
      return true;
    });
  }

  /* Mesma marcação da linha gerada no servidor (componente linha_feira) */
  function linha(f) {
    var selo;
    if (f.d && f.s !== "recorrente") {
      var d = new Date(f.d + "T12:00:00");
      selo = '<span class="date-badge"><b>' + ("0" + d.getDate()).slice(-2) + "</b><span>" + MESES[d.getMonth()] + "</span><span>" + SEMANA[d.getDay()] + "</span></span>";
    } else selo = '<span class="date-badge"><b aria-hidden="true">◷</b><span>recorrente</span></span>';
    var quando = f.d ? f.d.slice(8, 10) + "/" + f.d.slice(5, 7) + "/" + f.d.slice(0, 4) : "Recorrente";
    var st = STATUS[f.s];
    var meta = ['<span class="mono">' + esc(f.c) + " · " + esc(f.uf) + "</span> · " + quando];
    if (f.l) meta.push(esc(f.l));
    if (f.o) meta.push("Organização: " + esc(f.o));
    return '<a class="row" href="' + RAIZ + f.u + '">' + selo + '<span class="main"><span class="tags"><span class="tag st-' + f.s + '">' + st[0] + " " + st[1] + "</span></span>" +
      '<span class="name">' + esc(f.n) + '</span><span class="meta">' + meta.join("<br>") + '</span></span><span class="go" aria-hidden="true">→</span></a>';
  }

  function preencherSelects() {
    var lista = registrosDaAba();
    var ufs = {}; lista.forEach(function (f) { ufs[f.uf] = 1; });
    el.uf.innerHTML = '<option value="">Todas</option>' + Object.keys(ufs).sort().map(function (u) { return '<option value="' + u + '"' + (estado.uf === u ? " selected" : "") + ">" + u + "</option>"; }).join("");
    var cids = {}; lista.forEach(function (f) { if (!estado.uf || f.uf === estado.uf) cids[f.m] = f; });
    if (estado.cidade && !cids[estado.cidade]) { var m = dados.municipios[estado.cidade]; if (m) cids[estado.cidade] = { c: m[0], uf: m[1], m: estado.cidade }; }
    el.cidade.innerHTML = '<option value="">Todos</option>' + Object.keys(cids).map(function (k) { return cids[k]; })
      .sort(function (a, b) { return a.c.localeCompare(b.c, "pt-BR"); })
      .map(function (f) { return '<option value="' + f.m + '"' + (estado.cidade === String(f.m) ? " selected" : "") + ">" + esc(f.c) + ", " + f.uf + "</option>"; }).join("");
    var per = opcoesPeriodo();
    if (per) {
      el.periodo.disabled = false;
      el.periodo.innerHTML = '<option value="">Todos os períodos</option>' + per.map(function (o) { return '<option value="' + o[0] + '"' + (estado.periodo === o[0] ? " selected" : "") + ">" + esc(o[1]) + "</option>"; }).join("");
    } else {
      estado.periodo = "";
      el.periodo.disabled = true;
      el.periodo.innerHTML = "<option>Não se aplica a esta aba</option>";
    }
    el.q.value = estado.q;
  }

  function etiquetas() {
    var c = [];
    if (estado.q) c.push(["q", "Busca: " + estado.q]);
    if (estado.uf) c.push(["uf", "UF: " + estado.uf]);
    if (estado.cidade) c.push(["cidade", "Município: " + nomeMun(estado.cidade)]);
    if (estado.periodo) (opcoesPeriodo() || []).forEach(function (o) { if (o[0] === estado.periodo) c.push(["periodo", o[1]]); });
    if (!c.length) { el.chips.innerHTML = ""; return; }
    el.chips.innerHTML = c.map(function (x) {
      return '<button type="button" class="chip" data-remover="' + x[0] + '" aria-label="Remover filtro ' + esc(x[1]) + '">' + esc(x[1]) + '<span class="x" aria-hidden="true">×</span></button>';
    }).join("") + '<button type="button" class="clear-all" data-limpar>Limpar todos os filtros</button>';
  }

  function render(focoNovo) {
    el.tabs.forEach(function (t) { t.setAttribute("aria-selected", String(t.getAttribute("data-aba") === estado.aba)); });
    dados.meta.abas.forEach(function (a) { if (a[0] === estado.aba) el.nota.textContent = a[2]; });
    if (el.arquivo) el.arquivo.hidden = estado.aba !== "realizadas";
    el.modos.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-modo") === estado.modo)); });
    var lista = filtrados();
    el.contagem.innerHTML = "<b>" + lista.length + "</b> " + (lista.length === 1 ? "feira" : "feiras") + " · " + ROTULO_ABA[estado.aba];
    etiquetas();
    var emMapa = estado.modo === "mapa";
    el.vazio.hidden = !!lista.length || emMapa;
    el.lista.hidden = !lista.length || emMapa;
    el.areaMapa.hidden = !emMapa;
    if (!emMapa) {
      var antes = el.linhas.children.length;
      el.linhas.innerHTML = lista.slice(0, mostrados).map(linha).join("");
      var mais = el.lista.querySelector(".load-more");
      if (mais) mais.remove();
      if (lista.length > mostrados) {
        el.lista.insertAdjacentHTML("beforeend", '<div class="load-more"><button class="btn ghost" type="button" data-carregar>Carregar mais feiras</button><span class="shown">Mostrando ' + Math.min(mostrados, lista.length) + " de " + lista.length + " registros</span></div>");
      } else if (lista.length > LOTE) {
        el.lista.insertAdjacentHTML("beforeend", '<div class="load-more"><span class="shown">Mostrando todos os ' + lista.length + " registros</span></div>");
      }
      if (focoNovo && el.linhas.children[antes]) { el.linhas.children[antes].setAttribute("tabindex", "-1"); el.linhas.children[antes].focus({ preventScroll: true }); }
    } else {
      atualizarMapa();
    }
  }

  function paraMapa(lista) {
    return lista.map(function (f) {
      return { c: "feiras", n: f.n, u: f.u, m: f.m, t: f.d ? f.d.slice(8, 10) + "/" + f.d.slice(5, 7) + "/" + f.d.slice(0, 4) : "Recorrente" };
    });
  }
  function atualizarMapa() {
    blocoMapa._fonte = function () { return paraMapa(filtrados()); };
    blocoMapa._nmax = function () { return dados.meta.escala[estado.aba]; };
    blocoMapa._geo = function () { return !!(estado.uf || estado.cidade); };
    if (!mapaIniciado) {
      mapaIniciado = true;
      blocoMapa._dados = { municipios: dados.municipios, registros: [], categorias: { feiras: "Feiras" } };
      if (window.CircuitoMapa) window.CircuitoMapa.iniciar(blocoMapa);
    } else if (blocoMapa._redesenhar) { blocoMapa._ajustar(); blocoMapa._redesenhar(); }
  }

  function garantirAba(depois) {
    if (estado.aba !== "realizadas" || realizadas) { depois(); return; }
    el.contagem.innerHTML = "Carregando o acervo de realizadas…";
    fetch(RAIZ + "dados/feiras-realizadas.json").then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
      .then(function (j) { realizadas = j.realizadas; depois(); })
      .catch(function () { el.contagem.textContent = "Não foi possível carregar as feiras realizadas agora. Tente recarregar a página."; });
  }
  function aplicar(substituir) { mostrados = LOTE; garantirAba(function () { preencherSelects(); render(false); gravarEndereco(substituir); }); }

  /* Eventos */
  el.tabs.forEach(function (t) {
    t.addEventListener("click", function (ev) {
      ev.preventDefault();
      estado.aba = t.getAttribute("data-aba"); estado.periodo = "";
      aplicar(false);
    });
  });
  var espera = null;
  el.q.addEventListener("input", function () { clearTimeout(espera); espera = setTimeout(function () { estado.q = el.q.value.trim(); mostrados = LOTE; render(false); gravarEndereco(true); }, 250); });
  el.uf.addEventListener("change", function () { estado.uf = el.uf.value; estado.cidade = ""; aplicar(false); });
  el.cidade.addEventListener("change", function () { estado.cidade = el.cidade.value; aplicar(false); });
  el.periodo.addEventListener("change", function () { estado.periodo = el.periodo.value; aplicar(false); });
  el.modos.forEach(function (b) { b.addEventListener("click", function () { estado.modo = b.getAttribute("data-modo"); render(false); gravarEndereco(false); }); });
  sec.addEventListener("click", function (ev) {
    if (ev.target.closest("[data-vazio] a.btn")) { ev.preventDefault(); estado.q = estado.uf = estado.cidade = estado.periodo = ""; semCidadeNaSessao(); aplicar(false); return; }
    var alvo = ev.target.closest("[data-remover],[data-limpar],[data-carregar]");
    if (!alvo) return;
    if (alvo.hasAttribute("data-carregar")) { mostrados += LOTE; render(true); return; }
    if (alvo.hasAttribute("data-limpar")) { estado.q = estado.uf = estado.cidade = estado.periodo = ""; semCidadeNaSessao(); }
    else { var k = alvo.getAttribute("data-remover"); estado[k] = ""; if (k === "uf") estado.cidade = ""; if (k === "cidade" || k === "uf") semCidadeNaSessao(); }
    aplicar(false);
  });
  /* Links que levam a uma aba ou período (agenda, "Ver recorrentes"): sem recarregar a página */
  document.querySelectorAll('a[href*="feiras/?aba="]').forEach(function (a) {
    if (a.hasAttribute("data-aba") || a.closest("[data-vazio]")) return;
    a.addEventListener("click", function (ev) {
      var u = new URL(a.href, location.href);
      if (u.pathname !== location.pathname) return;
      ev.preventDefault();
      estado = { aba: u.searchParams.get("aba") || "proximas", q: "", uf: "", cidade: "", periodo: u.searchParams.get("periodo") || "", modo: estado.modo };
      aplicar(false);
      sec.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
  window.addEventListener("popstate", function () { estado = lerEndereco(); aplicar(true); });

  fetch(RAIZ + "dados/feiras-agenda.json").then(function (r) { if (!r.ok) throw new Error(); return r.json(); }).then(function (j) {
    dados = j;
    if (el.perto) el.perto.hidden = !dados.meta.exatas;  /* só existe com feiras de localização exata */
    var padrao = estado.aba === "proximas" && !estado.q && !estado.uf && !estado.cidade && !estado.periodo && estado.modo === "lista";
    if (padrao) { preencherSelects(); render(false); }  /* a lista pronta no HTML já é a mesma */
    else aplicar(true);
  }).catch(function () { /* sem os dados, a lista pronta no HTML continua visível e os links das fichas funcionam */ });
})();
